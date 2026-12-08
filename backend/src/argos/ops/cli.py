"""`argos-ops`: the purge protocol on production (architecture §9.1, §17.4). Run inside the
application image, with the application's environment.

    argos-ops run            the ops container's loop: receipts and reconciliation each minute
    argos-ops tick           one pass of that loop
    argos-ops status         system status as JSON (the Administrators' page, for operators)
    argos-ops replay         replay the ledger now and report the gate; exit 1 if closed
    argos-ops check-ledger   check the chain and authenticate every payload
    argos-ops restore-begin  set the restore marker (the restore script's first step)
    argos-ops new-ledger-key print a new ledger key (64 hex digits) for the recovery kit
"""

from __future__ import annotations

import json
import secrets
import sys
from datetime import timedelta
from typing import Any

from argos.config import load_settings
from argos.db import make_engine
from argos.ledger import records as rec
from argos.ops import protocol as ops_protocol
from argos.ops import scheduler, startup, status


def _print(value: Any) -> None:
    sys.stdout.write(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    command = args[0] if args else "help"
    if command == "new-ledger-key":
        sys.stdout.write(secrets.token_hex(32) + "\n")
        return 0
    if command not in {"run", "tick", "status", "replay", "check-ledger", "restore-begin"}:
        sys.stdout.write(__doc__ or "")
        return 0 if command == "help" else 2
    settings = load_settings()
    protocol = ops_protocol.from_settings(settings.ops)
    if protocol is None:
        sys.stderr.write("the purge ledger is not configured (ARGOS_LEDGER_DIR)\n")
        return 2
    if command == "restore-begin":
        _print({"restore_marker": ops_protocol.iso(protocol.set_restore_marker())})
        return 0
    if command == "check-ledger":
        records = protocol.ledger.assembled()
        rec.verify_chain(records, protocol.ledger.authoritative_head())
        rec.decrypt_all(records, protocol.ledger.key)
        head = rec.Head.of(records)
        _print({"records": len(records), "head": head.seq if head else 0, "ok": True})
        return 0
    engine = make_engine(settings.database_url)
    if command == "run":
        scheduler.run(engine, protocol)
        return 0
    if command == "tick":
        _print(scheduler.tick(engine, protocol))
        return 0
    if command == "status":
        with engine.connect() as conn:
            _print(status.system(conn, protocol))
        return 0
    gate = startup.run(engine, timedelta(minutes=30), protocol)
    _print(gate.summary())
    return 0 if gate.open else 1


if __name__ == "__main__":
    raise SystemExit(main())
