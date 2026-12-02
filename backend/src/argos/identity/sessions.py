"""Server-side sessions (architecture §12.1; AC-02.8).

- The cookie holds a random token; the database stores only its SHA-256 (`user_session.id`),
  so a database copy cannot be replayed as a cookie.
- Each session records its authentication method, for per-method termination (AC-02.9,
  AC-02.10), and the hash of its own CSRF token.
- Idle timeout 30 minutes and absolute timeout 12 hours (D-093). Expired rows are deleted at
  sign-in and at startup (no job system).
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import Connection, text

AuthMethod = Literal["local", "oidc"]

# Last-activity writes are coalesced to at most one per minute per session.
_TOUCH_INTERVAL = timedelta(minutes=1)


def _digest(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


@dataclass(frozen=True)
class NewSession:
    token: str
    csrf_token: str
    created_at: datetime
    absolute_expiry_at: datetime


@dataclass(frozen=True)
class ActiveSession:
    id: bytes
    user_id: int
    auth_method: AuthMethod
    mfa_satisfied: bool
    csrf_token_hash: bytes
    last_activity_at: datetime
    absolute_expiry_at: datetime
    idle_expiry_at: datetime

    def csrf_matches(self, presented: str | None) -> bool:
        if not presented:
            return False
        return hmac.compare_digest(_digest(presented), self.csrf_token_hash)


def csrf_token_for(secret: bytes, session_id: bytes) -> str:
    """The session's CSRF token: an HMAC of the session id under the application secret.
    It can be returned again after a page reload without storing it, and cannot be
    computed from the cookie or the database alone."""
    return hmac.new(secret, b"csrf:" + session_id, hashlib.sha256).hexdigest()


def create(
    conn: Connection,
    user_id: int,
    method: AuthMethod,
    mfa_satisfied: bool,
    now: datetime,
    absolute_timeout: timedelta,
    secret: bytes,
) -> NewSession:
    token = secrets.token_urlsafe(32)
    csrf = csrf_token_for(secret, _digest(token))
    expiry = now + absolute_timeout
    conn.execute(
        text(
            "INSERT INTO user_session (id, user_id, auth_method, mfa_satisfied, csrf_token_hash,"
            " created_at, last_activity_at, absolute_expiry_at)"
            " VALUES (:id, :uid, :m, :mfa, :csrf, :now, :now, :exp)"
        ),
        {
            "id": _digest(token),
            "uid": user_id,
            "m": method,
            "mfa": mfa_satisfied,
            "csrf": _digest(csrf),
            "now": now,
            "exp": expiry,
        },
    )
    return NewSession(token, csrf, now, expiry)


def load(
    conn: Connection, token: str | None, now: datetime, idle_timeout: timedelta
) -> ActiveSession | None:
    """The valid session for a cookie token, or None. Expired sessions are deleted."""
    if not token or len(token) > 100:
        return None
    sid = _digest(token)
    row = conn.execute(
        text(
            "SELECT s.id, s.user_id, s.auth_method, s.mfa_satisfied, s.csrf_token_hash,"
            " s.last_activity_at, s.absolute_expiry_at, u.status"
            " FROM user_session s JOIN user_account u ON u.id = s.user_id WHERE s.id = :id"
        ),
        {"id": sid},
    ).one_or_none()
    if row is None:
        return None
    idle_expiry = row.last_activity_at + idle_timeout
    if now >= row.absolute_expiry_at or now >= idle_expiry or row.status != "active":
        conn.execute(text("DELETE FROM user_session WHERE id = :id"), {"id": sid})
        return None
    if now - row.last_activity_at >= _TOUCH_INTERVAL:
        conn.execute(
            text("UPDATE user_session SET last_activity_at = :now WHERE id = :id"),
            {"now": now, "id": sid},
        )
        idle_expiry = now + idle_timeout
    return ActiveSession(
        id=row.id,
        user_id=row.user_id,
        auth_method=row.auth_method,
        mfa_satisfied=bool(row.mfa_satisfied),
        csrf_token_hash=row.csrf_token_hash,
        last_activity_at=row.last_activity_at,
        absolute_expiry_at=row.absolute_expiry_at,
        idle_expiry_at=min(idle_expiry, row.absolute_expiry_at),
    )


def end(conn: Connection, session_id: bytes) -> None:
    conn.execute(text("DELETE FROM user_session WHERE id = :id"), {"id": session_id})


def end_all_for_user(conn: Connection, user_id: int, method: AuthMethod | None = None) -> int:
    """Ends a user's sessions, or only those of one method (AC-01.4, AC-02.8 – AC-02.10)."""
    if method is None:
        result = conn.execute(text("DELETE FROM user_session WHERE user_id = :u"), {"u": user_id})
    else:
        result = conn.execute(
            text("DELETE FROM user_session WHERE user_id = :u AND auth_method = :m"),
            {"u": user_id, "m": method},
        )
    return int(result.rowcount)


def delete_expired(conn: Connection, now: datetime, idle_timeout: timedelta) -> int:
    result = conn.execute(
        text(
            "DELETE FROM user_session WHERE absolute_expiry_at <= :now"
            " OR last_activity_at <= :idle_cutoff"
        ),
        {"now": now, "idle_cutoff": now - idle_timeout},
    )
    return int(result.rowcount)
