"""Local sign-in, sign-out and password change (AC-02.1 – AC-02.3, AC-02.8)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import Connection, text

from argos.audit import service as audit
from argos.identity import passwords, sessions, throttle
from argos.identity.passwords import PasswordRejected

# One message for every failure, so a response never reveals whether an account exists,
# is locked or has local sign-in disabled (AC-02.3).
SIGN_IN_FAILED = "Sign-in failed. Check your username and password, or try again later."


@dataclass(frozen=True)
class User:
    id: int
    username: str
    display_name: str
    status: str
    local_login_enabled: bool
    is_break_glass: bool


@dataclass(frozen=True)
class SignInResult:
    ok: bool
    user: User | None = None
    session: sessions.NewSession | None = None
    must_change_password: bool = False


def get_user(conn: Connection, user_id: int) -> User | None:
    row = conn.execute(
        text(
            "SELECT id, username, display_name, status, local_login_enabled, is_break_glass"
            " FROM user_account WHERE id = :id"
        ),
        {"id": user_id},
    ).one_or_none()
    return None if row is None else User(*row)


def must_change_password(conn: Connection, user_id: int) -> bool:
    return bool(
        conn.execute(
            text("SELECT must_change_password FROM local_credential WHERE user_id = :u"),
            {"u": user_id},
        ).scalar()
    )


def sign_in_local(
    conn: Connection,
    *,
    username: str,
    password: str,
    address: str,
    policy: throttle.ThrottlePolicy,
    absolute_timeout: timedelta,
    idle_timeout: timedelta,
    now: datetime,
    request_id: str,
    secret: bytes,
    local_login_globally_enabled: bool = True,
) -> SignInResult:
    """Local sign-in. Refused, with the one generic message, when the account is
    deactivated, its local sign-in is disabled (AC-02.9), or local sign-in is disabled
    globally and the account is not the break-glass Administrator (AC-02.7)."""
    keys = throttle.keys_for(policy, username, address)
    row = conn.execute(
        text(
            "SELECT u.id, u.username, u.display_name, u.status, u.local_login_enabled,"
            " u.is_break_glass, c.password_hash, c.must_change_password"
            " FROM user_account u LEFT JOIN local_credential c ON c.user_id = u.id"
            " WHERE u.username = :u"
        ),
        {"u": username.strip()},
    ).one_or_none()

    if throttle.is_locked(conn, keys, now):
        # Still verify, so a locked attempt costs the same time as any other.
        passwords.verify_password(passwords.DUMMY_HASH, password)
        audit.write(
            conn,
            actor=audit.ANONYMOUS,
            action="sign_in_throttled",
            entity_type="user_account",
            entity_id=row.id if row is not None else "unknown",
            request_id=request_id,
        )
        return SignInResult(ok=False)

    encoded = row.password_hash if row is not None and row.password_hash else None
    valid = passwords.verify_password(encoded or passwords.DUMMY_HASH, password)
    allowed = (
        valid
        and encoded is not None
        and row is not None
        and row.status == "active"
        and bool(row.local_login_enabled)
        and (local_login_globally_enabled or bool(row.is_break_glass))
    )
    if not allowed:
        throttle.record_failure(conn, policy, keys, now)
        if row is not None and encoded is not None:
            conn.execute(
                text(
                    "UPDATE local_credential SET failed_attempts = failed_attempts + 1,"
                    " locked_until = IF(failed_attempts + 1 >= :max, :until, locked_until)"
                    " WHERE user_id = :u"
                ),
                {"u": row.id, "max": policy.max_failures, "until": now + policy.lockout},
            )
        audit.write(
            conn,
            actor=audit.ANONYMOUS,
            action="sign_in_failed",
            entity_type="user_account",
            entity_id=row.id if row is not None else "unknown",
            request_id=request_id,
        )
        return SignInResult(ok=False)

    assert row is not None and encoded is not None
    throttle.clear(conn, keys)
    conn.execute(
        text(
            "UPDATE local_credential SET failed_attempts = 0, locked_until = NULL"
            " WHERE user_id = :u"
        ),
        {"u": row.id},
    )
    if passwords.needs_rehash(encoded):
        conn.execute(
            text("UPDATE local_credential SET password_hash = :h WHERE user_id = :u"),
            {"h": passwords.hash_password(password), "u": row.id},
        )
    sessions.delete_expired(conn, now, idle_timeout)
    # Local sign-in never satisfies MFA by itself: an Administrator proves TOTP next, and
    # the session is replaced when they do (AC-02.4; identity.totp).
    new = sessions.create(conn, row.id, "local", False, now, absolute_timeout, secret)
    audit.write(
        conn,
        actor=audit.Actor("user", row.id, "local"),
        action="sign_in",
        entity_type="user_account",
        entity_id=row.id,
        request_id=request_id,
    )
    user = User(
        row.id,
        row.username,
        row.display_name,
        row.status,
        bool(row.local_login_enabled),
        bool(row.is_break_glass),
    )
    return SignInResult(
        ok=True, user=user, session=new, must_change_password=bool(row.must_change_password)
    )


def sign_out(conn: Connection, session: sessions.ActiveSession, request_id: str) -> None:
    sessions.end(conn, session.id)
    audit.write(
        conn,
        actor=audit.Actor("user", session.user_id, session.auth_method),
        action="sign_out",
        entity_type="user_account",
        entity_id=session.user_id,
        request_id=request_id,
    )


def change_password(
    conn: Connection,
    *,
    session: sessions.ActiveSession,
    current_password: str,
    new_password: str,
    now: datetime,
    absolute_timeout: timedelta,
    request_id: str,
    secret: bytes,
) -> sessions.NewSession:
    """Changes the user's own local password. Every session of the user ends, including
    this one, and a fresh session is issued to the caller (AC-02.8)."""
    encoded = conn.execute(
        text("SELECT password_hash FROM local_credential WHERE user_id = :u FOR UPDATE"),
        {"u": session.user_id},
    ).scalar()
    if encoded is None or not passwords.verify_password(encoded, current_password):
        raise PasswordRejected("The current password is not correct.")
    if new_password == current_password:
        raise PasswordRejected("Choose a password different from the current one.")
    passwords.check_policy(new_password)
    conn.execute(
        text(
            "UPDATE local_credential SET password_hash = :h, must_change_password = FALSE,"
            " password_changed_at = :now WHERE user_id = :u"
        ),
        {"h": passwords.hash_password(new_password), "now": now, "u": session.user_id},
    )
    sessions.end_all_for_user(conn, session.user_id)
    actor = audit.Actor("user", session.user_id, session.auth_method)
    audit.write(
        conn,
        actor=actor,
        action="password_change",
        entity_type="user_account",
        entity_id=session.user_id,
        request_id=request_id,
        previous={"password": audit.FREE_TEXT_CHANGED},
    )
    return sessions.create(
        conn,
        session.user_id,
        session.auth_method,
        session.mfa_satisfied,
        now,
        absolute_timeout,
        secret,
    )


def create_local_user(
    conn: Connection,
    *,
    username: str,
    display_name: str,
    password: str,
    now: datetime,
    email: str | None = None,
    is_break_glass: bool = False,
    must_change: bool = False,
) -> int:
    """Creates a staff account with a local password (the break-glass tool, Administrator
    user management and tests). No student is ever a user (AC-04.3)."""
    passwords.check_policy(password)
    result = conn.execute(
        text(
            "INSERT INTO user_account (username, display_name, email, is_break_glass,"
            " created_at, updated_at) VALUES (:u, :d, :e, :bg, :now, :now)"
        ),
        {"u": username.strip(), "d": display_name, "e": email, "bg": is_break_glass, "now": now},
    )
    user_id = int(result.lastrowid)
    conn.execute(
        text(
            "INSERT INTO local_credential (user_id, password_hash, must_change_password,"
            " password_changed_at) VALUES (:u, :h, :m, :now)"
        ),
        {"u": user_id, "h": passwords.hash_password(password), "m": must_change, "now": now},
    )
    return user_id
