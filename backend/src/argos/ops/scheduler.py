"""The ops container's loop (architecture §9.1, §17.1): about every minute, take staging's
receipts from the inbox, then complete every correction whose step 2 is met. The
application's own requests also reconcile after each correction, so this loop matters for
receipts and for anything a request could not finish."""

from __future__ import annotations

import logging
import time
from typing import Any

from sqlalchemy import Engine

from argos.errors import ServiceError
from argos.ledger import records as rec
from argos.ops import purge
from argos.ops.protocol import Protocol

log = logging.getLogger("argos.ops.scheduler")

INTERVAL_SECONDS = 60


def tick(engine: Engine, protocol: Protocol) -> dict[str, Any]:
    received = protocol.take_inbox()
    for name, outcome in received:
        (log.info if outcome == "accepted" else log.error)("receipt %s: %s", name, outcome)
    result = purge.reconcile(engine, protocol)
    return {
        "receipts": received,
        "applied": result.applied,
        "waiting": result.waiting,
        "committed": result.committed,
    }


def run(engine: Engine, protocol: Protocol, interval: int = INTERVAL_SECONDS) -> None:
    """Forever. A failing tick is logged and retried at the next interval; nothing is
    acknowledged by a failure, and the system status shows it."""
    while True:
        try:
            tick(engine, protocol)
        except (rec.LedgerError, ServiceError, OSError) as err:
            log.error("ops tick failed: %s", err)
        except Exception:  # the loop must survive anything; the status page shows the cause
            log.exception("ops tick failed unexpectedly")
        time.sleep(interval)
