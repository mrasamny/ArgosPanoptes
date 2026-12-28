"""The BR-R08 correction and purge (architecture §9.1 write sequence; database design §7.2;
UI design §6.9, §7.5; ADR-009).

1. `request`: the user confirms; the `intent` is written to the ledger volume and the mirror
   (fsynced, read back); the unit is held, excluded from every result.
2. Pull mode: a receipt from staging covering the intent (`Protocol.covered`). Local-only
   mode: the intent verified in both local locations.
3. `apply`: one guarded transaction deletes the evidence, clears and flags free text, adds
   the withheld record, reissues snapshots and records the purge ID.
4. The `committed` record and `head`, locally.

`reconcile` drives steps 2 – 4 for every intent not yet applied. It runs after a request,
after each receipt, every minute in the ops container, and at startup (replay).

**Correction states** (UI design §7.5), reported by the server, never inferred by the
screen: `awaiting_local_write` (the intent is not yet verified in both local locations, or
the purge could not yet run in local-only mode), `awaiting_receipt` (pull mode, waiting for
staging), `recorded` (the purge is applied).
"""

from __future__ import annotations

import logging
import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import IntegrityError

from argos.audit import service as audit
from argos.errors import Conflict, Invalid, ServiceError
from argos.evidence import payload as pl
from argos.evidence import purge as evidence_purge
from argos.evidence import service as evidence
from argos.findings import service as findings
from argos.ledger import records as rec
from argos.ledger.store import WriteError
from argos.ops.protocol import Protocol, iso, now
from argos.workflow import service as workflow
from argos.workflow import snapshots

log = logging.getLogger("argos.ops.purge")

AWAITING_LOCAL_WRITE = "awaiting_local_write"
AWAITING_RECEIPT = "awaiting_receipt"
RECORDED = "recorded"

ALERT_AFTER = timedelta(hours=1)
"""Administrators are alerted when a correction is not recorded within an hour (§9.1)."""


class Unavailable(ServiceError):
    """The ledger cannot be written, so a correction cannot be accepted (503)."""

    status = 503


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


# --- Step 1 --------------------------------------------------------------------------------


def request(
    engine: Engine,
    protocol: Protocol | None,
    ctx: Context,
    unit_id: int,
    instrument_names: Sequence[str],
    confirmation: str,
) -> dict[str, Any]:
    """Accept a confirmed correction showing fewer than 5 eligible students on a unit with
    retained evidence (BR-R08; UI design §6.9). The caller has checked the user may import
    evidence for the unit. Returns the correction's state."""
    if protocol is None:
        raise Unavailable(
            "Corrections that remove evidence are not available: the purge ledger is not"
            " configured on this server."
        )
    if ctx.actor.user_id is None:
        raise Invalid("A correction is requested by a user.")
    names = pl.names(instrument_names)
    with engine.begin() as conn:
        status = evidence.unit_status(conn, unit_id, lock=True)
        evidence.require_writable(status)
        evidence_purge.require_not_held(conn, unit_id)
        unit = evidence.get_unit(conn, unit_id)
        if confirmation.strip() != unit["label"]:
            raise Invalid(f"Type {unit['label']} exactly to confirm.")
        if not evidence_purge.retained(conn, unit_id):
            raise Conflict(
                "This section has no saved evidence, so there is nothing to remove. Record the"
                " evidence as withheld instead."
            )
        purge_id = secrets.token_hex(16)
        requested_at = now()
        payload = {
            "unit_id": unit_id,
            "unit": evidence_purge.identity(conn, unit_id),
            **evidence_purge.contents(conn, unit_id),
            "instrument_names": names,
            "requested_by": ctx.actor.user_id,
            "requested_at": iso(requested_at),
        }
        try:
            stored = protocol.ledger.append("intent", purge_id, payload)
        except (WriteError, rec.LedgerError, OSError) as err:
            log.error("ledger write failed; correction not accepted: %s", err)
            raise Unavailable(
                "The correction could not be recorded on this server, so nothing was changed."
                " Try again later; an Administrator can see the cause on the system status page."
            ) from err
        evidence_purge.place_hold(
            conn,
            unit_id,
            purge_id,
            stored.record.seq,
            ctx.actor.user_id,
            requested_at.replace(tzinfo=None),
        )
        audit.write(
            conn,
            actor=ctx.actor,
            action="purge_requested",
            entity_type="reporting_unit",
            entity_id=unit_id,
            request_id=ctx.request_id,
            reporting_unit_id=unit_id,
            new={"purge_id": purge_id, "ledger_sequence": stored.record.seq},
        )
    try:
        reconcile(engine, protocol)
    except (rec.LedgerError, ServiceError) as err:
        # The correction is held and will be completed by the next reconciliation.
        log.error("reconciliation after a correction failed: %s", err)
    with engine.connect() as conn:
        return correction(conn, protocol, unit_id)


# --- Step 3 --------------------------------------------------------------------------------


def apply(engine: Engine, purge_id: str, seq: int, payload: dict[str, Any]) -> bool:
    """The purge transaction (database design §7.2), on a dedicated connection that is
    discarded afterwards, never returned to the pool with the guard (REV-022 DB-003-01).
    Idempotent: returns False if the purge was already applied."""
    unit_id = int(payload["unit_id"])
    requested_by = int(payload["requested_by"])
    connection = engine.connect()
    try:
        transaction = connection.begin()
        try:
            applied = _transaction(connection, purge_id, seq, unit_id, requested_by, payload)
            if applied:
                transaction.commit()
            else:
                transaction.rollback()
            return applied
        except IntegrityError:
            # Another process (the ops loop, or a replay) applied this purge concurrently:
            # `purges_applied` is keyed by the purge ID, so only one commit can succeed.
            transaction.rollback()
            with engine.connect() as conn:
                if purge_id in evidence_purge.applied(conn):
                    return False
            raise
        except BaseException:
            transaction.rollback()
            raise
    finally:
        connection.invalidate()
        connection.close()


def _transaction(
    conn: Connection,
    purge_id: str,
    seq: int,
    unit_id: int,
    requested_by: int,
    payload: dict[str, Any],
) -> bool:
    conn.execute(
        text(
            "INSERT INTO purge_guard (connection_id, purge_id) VALUES (CONNECTION_ID(), UNHEX(:p))"
        ),
        {"p": purge_id},
    )
    if purge_id in evidence_purge.applied(conn):
        return False
    scope = evidence_purge.unit_scope(conn, unit_id)
    terms = [int(scope.term_id)] + (
        [int(scope.parent_term_id)] if scope.parent_term_id is not None else []
    )
    # The hold is in place for the whole transaction, so no result includes the unit.
    evidence_purge.place_hold(
        conn, unit_id, purge_id, seq, requested_by, datetime.now(UTC).replace(tzinfo=None)
    )
    counts = findings.purge_unit(conn, unit_id, int(scope.course_id), terms)
    workflow.clear_unit_text(conn, unit_id)
    names = sorted(
        set(evidence_purge.instrument_names(conn, unit_id))
        | set(payload.get("instrument_names") or [])
    )
    evidence_purge.delete_evidence(conn, unit_id)
    withheld_id = evidence_purge.record_withheld(conn, unit_id, names, requested_by, purge_id)
    reissued = []
    for old in snapshots.containing(conn, unit_id):
        new = snapshots.reissue(conn, old, unit_id, int(scope.course_id))
        relinked = findings.relink_snapshot(conn, old, new)
        snapshots.delete_reissued(conn, old)
        reissued.append(new)
        audit.write(
            conn,
            actor=audit.SYSTEM,
            action="snapshot_reissued",
            entity_type="program_report_snapshot",
            entity_id=new,
            reporting_unit_id=unit_id,
            previous={"snapshot_id": old},
            new={
                "snapshot_id": new,
                "reissue_note": snapshots.REISSUE_NOTE,
                "purge_id": purge_id,
                "findings_flagged": relinked,
            },
        )
    evidence_purge.mark_applied(conn, purge_id, unit_id, seq)
    evidence_purge.release_hold(conn, unit_id)
    audit.write(
        conn,
        actor=audit.SYSTEM,
        action="evidence_purged",
        entity_type="withheld_record",
        entity_id=withheld_id,
        reporting_unit_id=unit_id,
        new={
            "purge_id": purge_id,
            "ledger_sequence": seq,
            "requested_by": requested_by,
            "snapshots_reissued": reissued,
            **counts,
        },
    )
    removed = conn.execute(
        text("DELETE FROM purge_guard WHERE connection_id = CONNECTION_ID()")
    ).rowcount
    if removed != 1:
        raise RuntimeError("the purge guard was not in place")
    return True


# --- Steps 2 – 4 ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Reconciled:
    applied: list[str]
    waiting: list[str]
    committed: list[str]


def _confirmed(protocol: Protocol, record: rec.Record, offsite: bool) -> bool:
    """Step 2: the intent is verified in both local locations and, in pull mode, covered by
    staging's receipt (or delivered by staging in a restore)."""
    if not protocol.ledger.stored(record).both:
        return False
    return offsite or not protocol.pull or protocol.covered(record.seq)


def reconcile(engine: Engine, protocol: Protocol, *, offsite: bool = False) -> Reconciled:
    """Complete every unapplied intent whose step 2 is met; hold the unit of every other one;
    write the `committed` record of every applied purge that lacks one. Idempotent. Raises
    ChainError or PayloadError if the ledger fails its checks (fail closed)."""
    with protocol.ledger.locked():
        records = protocol.ledger.repair()
    payloads = rec.decrypt_all(records, protocol.ledger.key)
    intents = {r.envelope.purge_id: r for r in records.values() if r.envelope.type == "intent"}
    committed = {r.envelope.purge_id for r in records.values() if r.envelope.type == "committed"}
    with engine.connect() as conn:
        done = evidence_purge.applied(conn)
        matching = evidence_purge.matching_intents(
            conn, {purge_id: payloads[r.seq] for purge_id, r in intents.items()}
        )
    applied, waiting = [], []
    for purge_id, record in sorted(intents.items(), key=lambda kv: kv[1].seq):
        if purge_id in done:
            continue
        payload = payloads[record.seq]
        if purge_id not in matching:
            # No unit in the database is the one this intent names (same IDs and the same
            # creation time): a database restored from before the unit existed holds none of
            # its evidence, so there is nothing to purge. A section created later can take
            # the unit's IDs but never its creation time, so it is never touched, even when
            # a later intent of its own names the same IDs (REV-045 and REV-046 I10-001).
            log.warning("purge %s: no unit in the database matches it; nothing to purge", purge_id)
            continue
        if not _confirmed(protocol, record, offsite):
            with engine.begin() as conn:
                evidence_purge.place_hold(
                    conn,
                    int(payload["unit_id"]),
                    purge_id,
                    record.seq,
                    int(payload["requested_by"]),
                    datetime.now(UTC).replace(tzinfo=None),
                )
            waiting.append(purge_id)
            continue
        if apply(engine, purge_id, record.seq, payload):
            applied.append(purge_id)
        done[purge_id] = record.seq
    written = []
    for purge_id in sorted(done):
        if purge_id in intents and purge_id not in committed:
            protocol.ledger.append("committed", purge_id, {"applied": True})
            written.append(purge_id)
    if applied:
        log.info("purges applied: %s", ", ".join(applied))
    return Reconciled(applied, waiting, written)


# --- States (UI design §7.5) ---------------------------------------------------------------


def _state(protocol: Protocol, hold: Any) -> str:
    record = protocol.ledger.find(str(hold.purge_id).lower(), "intent")
    if record is None or not protocol.ledger.stored(record).both:
        return AWAITING_LOCAL_WRITE
    if protocol.pull:
        return AWAITING_RECEIPT
    return AWAITING_LOCAL_WRITE


def correction(conn: Connection, protocol: Protocol | None, unit_id: int) -> dict[str, Any]:
    """The unit's correction state, if it has one: held (awaiting), or recorded."""
    hold = evidence_purge.hold_of(conn, unit_id)
    if hold is not None and protocol is not None:
        return {
            "state": _state(protocol, hold),
            "requested_at": hold.requested_at,
            "recorded_at": None,
        }
    last = evidence_purge.last_purge(conn, unit_id)
    if last is not None:
        return {"state": RECORDED, "requested_at": None, "recorded_at": last.applied_at}
    return {"state": None, "requested_at": None, "recorded_at": None}


def pending(conn: Connection, protocol: Protocol | None) -> list[dict[str, Any]]:
    """Every correction not yet recorded, with its unit, requester, state and whether it is
    overdue (an hour in pull mode; at once when the local write failed)."""
    if protocol is None:
        return []
    out = []
    current = datetime.now(UTC).replace(tzinfo=None)
    for hold in evidence_purge.holds(conn):
        state = _state(protocol, hold)
        unit = evidence.get_unit(conn, int(hold.reporting_unit_id))
        out.append(
            {
                "unit_id": int(hold.reporting_unit_id),
                "label": unit["label"],
                "term_name": unit["term_name"],
                "requested_by": int(hold.requested_by),
                "requested_at": hold.requested_at,
                "state": state,
                "alert": state == AWAITING_LOCAL_WRITE
                or current - hold.requested_at >= ALERT_AFTER,
            }
        )
    return out
