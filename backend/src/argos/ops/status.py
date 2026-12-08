"""System status for Administrators (UI design §10.8, §5.3; architecture §9.1, §17.4): the
backup mode, staging's last receipt, the ledger and its mirror, corrections not yet recorded,
the last startup's replay and the local backups. Read-only.

**Alerts** (the Administrator's "Attention" items; there is no email, AC-27.7):

- pull mode and no receipt for an hour (expected about every 15 minutes);
- a receipt refused in the last day;
- the mirror missing a record the ledger volume holds, or the reverse;
- a correction not recorded within an hour, or at once when it could not be written locally;
- no local backup in the last 26 hours, when the backup directory is visible.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Connection

from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ops import purge
from argos.ops.protocol import (
    RECEIPT_EXPECTED_MINUTES,
    RECEIPT_OVERDUE_MINUTES,
    RECEIPT_REJECTED,
    STARTUP,
    Protocol,
    now,
    parse_iso,
)

BACKUP_SUFFIXES = (".age",)
BACKUP_OVERDUE = timedelta(hours=26)


def _ago(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    if minutes < 90:
        return f"{minutes} min"
    hours = minutes // 60
    return f"{hours} h" if hours < 48 else f"{hours // 24} days"


def _backups(protocol: Protocol) -> dict[str, Any] | None:
    if protocol.backup_dir is None or not protocol.backup_dir.is_dir():
        return None
    files = sorted(
        (p for p in protocol.backup_dir.iterdir() if p.is_file() and p.suffix in BACKUP_SUFFIXES),
        key=lambda p: p.stat().st_mtime,
    )
    if not files:
        return {"count": 0, "latest": None, "latest_at": None}
    latest = files[-1]
    return {
        "count": len(files),
        "latest": latest.name,
        "latest_at": datetime.fromtimestamp(latest.stat().st_mtime, UTC),
    }


def _ledger(protocol: Protocol) -> dict[str, Any]:
    try:
        primary = protocol.ledger.primary.records()
        mirror = protocol.ledger.mirror.records()
        records = rec.assemble(primary, mirror)
        rec.verify_chain(records, protocol.ledger.authoritative_head())
        error = None
    except (rec.LedgerError, OSError) as err:
        primary, mirror, records, error = {}, {}, {}, str(err)
    head = rec.Head.of(records)
    return {
        "records": len(records),
        "head": head.seq if head else 0,
        "mirror_complete": error is None and set(primary) == set(mirror) == set(records),
        "error": error,
    }


def system(conn: Connection, protocol: Protocol | None) -> dict[str, Any]:
    if protocol is None:
        return {
            "configured": False,
            "mode": None,
            "receipt": None,
            "receipt_rejected": None,
            "ledger": None,
            "corrections": [],
            "startup": None,
            "backups": None,
            "alerts": [
                "The purge ledger is not configured on this server, so corrections that remove"
                " evidence are unavailable."
            ],
        }
    current = now()
    alerts: list[str] = []
    receipt: dict[str, Any] | None = None
    try:
        found = protocol.receipt()
    except st.StatementError as err:
        found = None
        alerts.append(f"The stored staging receipt does not verify: {err}")
    accepted_at = protocol.receipt_accepted_at()
    if found is not None:
        receipt = {
            "seq": found.seq,
            "signed_at": found.signed_at,
            "accepted_at": accepted_at,
            "last_backup": found.last_backup,
        }
    if protocol.pull:
        if accepted_at is None:
            alerts.append(
                "Backups: no staging receipt has been received"
                f" (expected every {RECEIPT_EXPECTED_MINUTES} min)"
            )
        elif current - accepted_at > timedelta(minutes=RECEIPT_OVERDUE_MINUTES):
            alerts.append(
                f"Backups: staging receipt last received {_ago(current - accepted_at)} ago"
                f" (expected every {RECEIPT_EXPECTED_MINUTES} min)"
            )
    rejected = protocol.read_json(RECEIPT_REJECTED)
    if rejected is not None and current - parse_iso(rejected["at"]) < timedelta(days=1):
        alerts.append(f"Backups: a staging receipt was refused: {rejected['reason']}")
    ledger = _ledger(protocol)
    if ledger["error"]:
        alerts.append(f"The purge ledger fails its check: {ledger['error']}")
    elif not ledger["mirror_complete"]:
        alerts.append("The ledger mirror and the ledger volume do not hold the same records.")
    corrections = purge.pending(conn, protocol)
    late = [c for c in corrections if c["alert"]]
    if late:
        local = sum(1 for c in late if c["state"] == purge.AWAITING_LOCAL_WRITE)
        if local:
            alerts.append(
                f"{local} {'correction' if local == 1 else 'corrections'} could not be recorded"
                " on this server yet"
            )
        if len(late) - local:
            n = len(late) - local
            alerts.append(
                f"{n} {'correction' if n == 1 else 'corrections'} not recorded after 1 hour"
                " (awaiting off-server receipt)"
            )
    backups = _backups(protocol)
    if backups is not None and (
        backups["latest_at"] is None or current - backups["latest_at"] > BACKUP_OVERDUE
    ):
        alerts.append("Backups: no local backup in the last day.")
    startup = protocol.read_json(STARTUP)
    if startup is not None and not startup.get("open"):
        alerts.append(f"Users were not admitted at the last startup: {startup.get('reason')}")
    return {
        "configured": True,
        "mode": protocol.mode,
        "receipt": receipt,
        "receipt_rejected": rejected,
        "ledger": ledger,
        "corrections": corrections,
        "startup": startup,
        "backups": backups,
        "alerts": alerts,
    }
