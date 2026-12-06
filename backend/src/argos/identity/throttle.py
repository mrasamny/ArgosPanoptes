"""Throttling and temporary lockout of local sign-in (AC-02.3).

Failures are counted per username and per client address, under HMAC keys: the table
never stores an attempted username, which may be a mistyped password (database design
§5.1). Both keys apply to unknown usernames too, so behaviour never reveals whether an
account exists. The table is shared by every gunicorn worker.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import Connection, bindparam, text


@dataclass(frozen=True)
class ThrottlePolicy:
    key: bytes
    max_failures: int
    window: timedelta
    lockout: timedelta


def key(policy: ThrottlePolicy, kind: str, value: str) -> bytes:
    """An HMAC key for one throttled subject: a username, an address, a user's TOTP."""
    return hmac.new(policy.key, f"{kind}:{value}".encode(), hashlib.sha256).digest()


_key = key


def keys_for(policy: ThrottlePolicy, username: str, address: str) -> list[bytes]:
    return [
        _key(policy, "user", username.strip().casefold()),
        _key(policy, "addr", address),
    ]


def is_locked(conn: Connection, keys: list[bytes], now: datetime) -> bool:
    locked = conn.execute(
        text(
            "SELECT COUNT(*) FROM auth_throttle WHERE key_hash IN :keys "
            "AND locked_until IS NOT NULL AND locked_until > :now"
        ).bindparams(bindparam("keys", expanding=True)),
        {"keys": list(keys), "now": now},
    ).scalar_one()
    return bool(locked)


def record_failure(
    conn: Connection, policy: ThrottlePolicy, keys: list[bytes], now: datetime
) -> None:
    window_start = now - policy.window
    for key in keys:
        conn.execute(
            text(
                "INSERT INTO auth_throttle (key_hash, failures, window_started_at, locked_until)"
                " VALUES (:k, 1, :now, NULL)"
                " ON DUPLICATE KEY UPDATE"
                "   failures = IF(window_started_at < :ws, 1, failures + 1),"
                "   window_started_at = IF(window_started_at < :ws, :now, window_started_at)"
            ),
            {"k": key, "now": now, "ws": window_start},
        )
        conn.execute(
            text(
                "UPDATE auth_throttle SET locked_until = :until"
                " WHERE key_hash = :k AND failures >= :max"
            ),
            {"k": key, "until": now + policy.lockout, "max": policy.max_failures},
        )


def clear(conn: Connection, keys: list[bytes]) -> None:
    """A successful sign-in clears the username key only; the address key keeps counting
    so one valid account cannot be used to reset guessing from an address."""
    conn.execute(text("DELETE FROM auth_throttle WHERE key_hash = :k"), {"k": keys[0]})
