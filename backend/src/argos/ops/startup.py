"""Startup tasks, run before the application accepts users.

- Remove any purge guard row a defect might have committed (database design §6.2).
- Delete expired sessions (no job system; architecture §12.1).
Ledger replay and the restore gate join these in I-10.
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import Engine, text

from argos.identity.clock import utcnow
from argos.identity.sessions import delete_expired


def run(engine: Engine, idle_timeout: timedelta) -> None:
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM purge_guard"))
        delete_expired(conn, utcnow(), idle_timeout)


def health(engine: Engine) -> dict[str, str]:
    """Database reachable, and no purge guard outside a purge (database design §6.2)."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
        guards = conn.execute(text("SELECT COUNT(*) FROM purge_guard")).scalar_one()
    return {"database": "ok", "purge_guard": "ok" if guards == 0 else "alert"}
