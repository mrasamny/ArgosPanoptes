"""The purge protocol's runtime state on the host (architecture §9.1; D-100): the ledger, the
backup mode, staging's receipts, the restore marker and the last startup's replay.

State files live in the state directory (`ARGOS_STATE_DIR`), outside the database and its
backups:

| File | Contents |
|---|---|
| `receipt` | The latest accepted receipt, exactly as staging signed it |
| `receipt.json` | When it was accepted |
| `receipt-rejected.json` | The last receipt refused, when and why (system status) |
| `pull-seen` | Present once any receipt has been accepted: pull mode has held copies |
| `restore-marker` | Set by the restore script, with its start time |
| `startup.json` | The last startup's replay and gate decision |
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from argos.config import OpsSettings
from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.store import Ledger, write_atomic

RECEIPT = "receipt"
RECEIPT_META = "receipt.json"
RECEIPT_REJECTED = "receipt-rejected.json"
PULL_SEEN = "pull-seen"
RESTORE_MARKER = "restore-marker"
STARTUP = "startup.json"

RECEIPT_EXPECTED_MINUTES = 15
RECEIPT_OVERDUE_MINUTES = 60
"""Administrators are alerted when no receipt has arrived for an hour (architecture §9.1)."""


def now() -> datetime:
    return datetime.now(UTC)


def iso(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse_iso(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=UTC)


@dataclass(frozen=True)
class Protocol:
    ledger: Ledger
    mode: str
    state: Path
    staging_key: Ed25519PublicKey | None
    receipt_inbox: Path | None
    restore_inbox: Path | None
    backup_dir: Path | None

    @property
    def pull(self) -> bool:
        return self.mode == "pull"

    # --- State files ----------------------------------------------------------------------

    def _read(self, name: str) -> bytes | None:
        try:
            return (self.state / name).read_bytes()
        except FileNotFoundError:
            return None

    def read_json(self, name: str) -> dict[str, Any] | None:
        raw = self._read(name)
        return None if raw is None else json.loads(raw)

    def write_json(self, name: str, value: dict[str, Any]) -> None:
        self.state.mkdir(parents=True, exist_ok=True)
        write_atomic(self.state / name, json.dumps(value, sort_keys=True).encode() + b"\n")

    def remove(self, name: str) -> None:
        try:
            (self.state / name).unlink()
        except FileNotFoundError:
            return

    # --- Receipts (step 2) ---------------------------------------------------------------

    def receipt(self) -> st.Statement | None:
        """The latest accepted receipt, verified again from its signed bytes."""
        raw = self._read(RECEIPT)
        if raw is None or self.staging_key is None:
            return None
        return st.verify(raw, self.staging_key, "receipt")

    def receipt_accepted_at(self) -> datetime | None:
        meta = self.read_json(RECEIPT_META)
        return None if meta is None else parse_iso(meta["accepted_at"])

    def covered(self, seq: int) -> bool:
        """Whether staging's receipt covers the record (it covers every record up to its
        sequence number, because each record's hash is chained into the next)."""
        found = self.receipt()
        return found is not None and found.seq >= seq

    def accept_receipt(self, raw: bytes) -> st.Statement:
        """Accept a receipt only if its signature is staging's and it matches this ledger's
        own chain: the record at its sequence number has its hash (D-100). A receipt older
        than the one held is refused. Raises StatementError or ChainError."""
        if self.staging_key is None:
            raise st.StatementError("no staging key is configured")
        found = st.verify(raw, self.staging_key, "receipt")
        records = self.ledger.assembled()
        mine = records.get(found.seq)
        if found.seq == 0:
            # Staging holds an empty ledger: the pull works, and the receipt covers nothing.
            if found.sha256 != rec.ZERO_HASH:
                raise rec.ChainError("a receipt for an empty ledger must name no record")
        elif mine is None or mine.sha256 != found.sha256:
            raise rec.ChainError(
                f"the receipt names record {found.seq}, which this ledger does not hold as signed"
            )
        held = self.receipt()
        if held is not None and (found.seq < held.seq or found.signed_at <= held.signed_at):
            raise st.StatementError("the receipt is older than the one already accepted")
        self.state.mkdir(parents=True, exist_ok=True)
        write_atomic(self.state / RECEIPT, raw)
        self.write_json(RECEIPT_META, {"accepted_at": iso(now()), "seq": found.seq})
        if not (self.state / PULL_SEEN).exists():
            write_atomic(self.state / PULL_SEEN, b"staging has held copies of this ledger\n")
        return found

    def reject_receipt(self, reason: str) -> None:
        self.write_json(RECEIPT_REJECTED, {"at": iso(now()), "reason": reason})

    def take_inbox(self) -> list[tuple[str, str]]:
        """Process every receipt in the inbox, oldest first: accept or reject each, then
        remove it. Returns (file, outcome) pairs."""
        out: list[tuple[str, str]] = []
        if self.receipt_inbox is None or not self.receipt_inbox.is_dir():
            return out
        entries = sorted(
            (p for p in self.receipt_inbox.iterdir() if p.is_file() and not p.name.startswith(".")),
            key=lambda p: (p.stat().st_mtime, p.name),
        )
        for path in entries:
            try:
                raw = path.read_bytes()
                self.accept_receipt(raw)
                out.append((path.name, "accepted"))
            except (st.StatementError, rec.LedgerError, OSError, ValueError) as err:
                self.reject_receipt(f"{path.name}: {err}")
                out.append((path.name, f"rejected: {err}"))
            finally:
                path.unlink(missing_ok=True)
        return out

    # --- Restore marker ---------------------------------------------------------------------

    def restore_marker(self) -> datetime | None:
        found = self.read_json(RESTORE_MARKER)
        return None if found is None else parse_iso(found["started_at"])

    def set_restore_marker(self) -> datetime:
        started = now()
        self.write_json(RESTORE_MARKER, {"started_at": iso(started)})
        return started


def from_settings(settings: OpsSettings | None) -> Protocol | None:
    if settings is None:
        return None
    return Protocol(
        ledger=Ledger(settings.ledger_dir, settings.mirror_dir, settings.ledger_key),
        mode=settings.mode,
        state=settings.state_dir,
        staging_key=(
            st.load_public(settings.staging_public_key)
            if settings.staging_public_key is not None
            else None
        ),
        receipt_inbox=settings.receipt_inbox,
        restore_inbox=settings.restore_inbox,
        backup_dir=settings.backup_dir,
    )
