"""Startup tasks, run before the application accepts users (architecture §9.1, §12.1; AC-35.2).

- Remove any purge guard row a defect might have committed (database design §6.2).
- Delete expired sessions (no job system; architecture §12.1).
- **Replay the purge ledger and decide whether users are admitted** (the restore gate):

1. *Assemble* the records of every location: the ledger volume, the mirror and, after a
   restore in pull mode, the ledger staging delivered to the restore inbox.
2. *Check* that the set is complete: contiguous from 1, each `prev_hash` matching, every
   payload authenticating, and the highest record matching the authoritative `head`. After a
   restore in pull mode that is the head **signed by staging after the restore marker**;
   otherwise the local heads. Every purge the database records as applied must be in the
   ledger with its sequence number: a ledger older than the database is refused.
3. *Decide*: any failure keeps users out (fail closed). Local-only mode is refused once
   staging has held copies (a backup there could lack later intents).
4. *Complete* every unapplied purge (`ops.purge.reconcile`). After a restore every intent
   counts as off-server, since staging delivered it (or, in local-only mode, the local
   copies are all there is).
"""

from __future__ import annotations

import fcntl
import logging
import os
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from sqlalchemy import Engine, text

from argos.errors import ServiceError
from argos.evidence import purge as evidence_purge
from argos.identity.clock import utcnow
from argos.identity.sessions import delete_expired
from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.store import read_head, read_records
from argos.ops import purge
from argos.ops.protocol import PULL_SEEN, RESTORE_MARKER, STARTUP, Protocol, iso, now

log = logging.getLogger("argos.ops.startup")

RESTORE_LEDGER = "ledger"
RESTORE_HEAD = "restore-head"

CLOSED_MESSAGE = (
    "Argos is not accepting users until its purge ledger has been checked. An Administrator"
    " can see the cause in the operations status."
)


class GateClosed(Exception):
    """Users are not admitted (fail closed)."""


@dataclass(frozen=True)
class Gate:
    open: bool
    reason: str | None = None
    restore: bool = False
    applied: list[str] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        return {
            "at": iso(now()),
            "open": self.open,
            "reason": self.reason,
            "restore": self.restore,
            "purges_completed": len(self.applied),
            "purges_waiting": len(self.waiting),
        }


def run(engine: Engine, idle_timeout: timedelta, protocol: Protocol | None = None) -> Gate:
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM purge_guard"))
        delete_expired(conn, utcnow(), idle_timeout)
    if protocol is None:
        return Gate(True)
    # One replay at a time on the host (the application and `argos-ops replay`); a second one
    # waits and then finds the work done.
    protocol.state.mkdir(parents=True, exist_ok=True)
    fd = os.open(protocol.state / ".startup.lock", os.O_RDWR | os.O_CREAT, 0o640)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        gate = replay(engine, protocol)
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    try:
        protocol.write_json(STARTUP, gate.summary())
    except OSError as err:
        log.error("could not record the startup replay: %s", err)
    if not gate.open:
        log.error("users are not admitted: %s", gate.reason)
    return gate


def _restore_records(protocol: Protocol, marker: Any) -> tuple[dict[int, rec.Record], rec.Head]:
    """The ledger staging delivered for a restore, and its signed head, which must have been
    signed after the restore began (ARCH-004-02)."""
    if protocol.restore_inbox is None or protocol.staging_key is None:
        raise GateClosed("a restore in pull mode needs staging's delivery in the restore inbox")
    try:
        raw = (protocol.restore_inbox / RESTORE_HEAD).read_bytes()
    except FileNotFoundError:
        raise GateClosed("staging has not delivered a signed head for this restore") from None
    statement = st.verify(raw, protocol.staging_key, "restore_head")
    if statement.signed_at <= marker:
        raise GateClosed("staging's head was signed before this restore began")
    return read_records(protocol.restore_inbox / RESTORE_LEDGER), statement.head


def check(engine: Engine, protocol: Protocol) -> tuple[dict[int, rec.Record], bool]:
    """Stages 1 – 3. Returns the complete ledger and whether this is a restore; raises
    GateClosed, a LedgerError or a StatementError when users must stay out."""
    marker = protocol.restore_marker()
    if protocol.mode == "local_only" and (protocol.state / PULL_SEEN).exists():
        raise GateClosed(
            "local-only mode is configured, but staging has held copies of this ledger; restore"
            " the staging pull (a backup held there could lack a later correction)"
        )
    if marker is not None and protocol.pull:
        delivered, head = _restore_records(protocol, marker)
        records = rec.assemble(
            protocol.ledger.primary.records(), protocol.ledger.mirror.records(), delivered
        )
        rec.verify_chain(records, head)
    elif marker is not None:
        # Local-only restore: the ledger volume or, if it is lost, the mirror.
        records = rec.assemble(protocol.ledger.primary.records(), protocol.ledger.mirror.records())
        rec.verify_chain(records, protocol.ledger.authoritative_head())
    else:
        with protocol.ledger.locked():
            records = protocol.ledger.repair()
    rec.decrypt_all(records, protocol.ledger.key)
    with engine.connect() as conn:
        applied = evidence_purge.applied(conn)
    for purge_id, seq in sorted(applied.items(), key=lambda kv: kv[1]):
        found = records.get(seq)
        if found is None or found.envelope.purge_id != purge_id or found.envelope.type != "intent":
            raise GateClosed(
                f"the database records purge {seq} as applied, but the ledger does not hold"
                " that intent: the ledger is older than the database"
            )
    return records, marker is not None


def _install(protocol: Protocol, records: dict[int, rec.Record]) -> None:
    """After a restore: the complete ledger into both local locations."""
    head = rec.Head.of(records)
    for location in (protocol.ledger.primary, protocol.ledger.mirror):
        location.path.mkdir(parents=True, exist_ok=True)
        for seq in sorted(records):
            if not location.holds(records[seq]):
                location.put(records[seq])
        current = read_head(location.path)
        if head is not None and current != head:
            location.set_head(head)


def replay(engine: Engine, protocol: Protocol) -> Gate:
    try:
        records, restore = check(engine, protocol)
        if restore:
            _install(protocol, records)
        result = purge.reconcile(engine, protocol, offsite=restore)
    except (GateClosed, rec.LedgerError, st.StatementError, ServiceError, OSError) as err:
        return Gate(False, str(err), restore=protocol.restore_marker() is not None)
    if restore:
        protocol.remove(RESTORE_MARKER)
    return Gate(True, None, restore, result.applied, result.waiting)


def health(engine: Engine) -> dict[str, str]:
    """Database reachable, and no purge guard outside a purge (database design §6.2)."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        guards = conn.execute(text("SELECT COUNT(*) FROM purge_guard")).scalar_one()
    return {"database": "ok", "purge_guard": "ok" if guards == 0 else "alert"}
