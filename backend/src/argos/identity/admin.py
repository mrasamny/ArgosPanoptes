"""Administrator user management (US-01; AC-01.1, AC-01.4 – AC-01.6, AC-02.6, AC-02.9 –
AC-02.11; UI design §10.2).

Every change is audited in the same transaction with its previous and new values
(AC-01.6, AC-34.1). Sessions affected by a change end at once: deactivation ends all of a
user's sessions (AC-01.4); disabling one sign-in method ends only that method's sessions
(AC-02.9, AC-02.10); a password reset ends every session.

Guards that keep the institution from locking itself out:
- an Administrator cannot deactivate themselves;
- the break-glass account cannot be deactivated or lose local sign-in, because it is the
  documented way in when everything else fails (AC-02.7; database design §13).
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, bindparam, text
from sqlalchemy.exc import IntegrityError

from argos.audit import service as audit
from argos.db.rows import changed, lock_version
from argos.errors import Duplicate, Invalid, NotFound
from argos.identity import passwords, sessions, totp
from argos.identity.service import create_local_user


def one_time_password() -> str:
    """A random one-time password, shown once and changed at first sign-in (AC-02.6)."""
    while True:
        candidate = secrets.token_urlsafe(15)  # 20 characters
        try:
            passwords.check_policy(candidate)
        except passwords.PasswordRejected:
            continue
        return candidate


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str
    now: datetime


def _audit(
    ctx: Context,
    conn: Connection,
    action: str,
    user_id: int,
    previous: dict[str, Any] | None = None,
    new: dict[str, Any] | None = None,
) -> None:
    audit.write(
        conn,
        actor=ctx.actor,
        action=action,
        entity_type="user_account",
        entity_id=user_id,
        request_id=ctx.request_id,
        previous=previous,
        new=new,
    )


def _normalize_email(email: str | None) -> str | None:
    if email is None or not email.strip():
        return None
    email = email.strip()
    if "@" not in email or len(email) > 254:
        raise Invalid("Enter a valid email address.")
    return email


def create_user(
    conn: Connection, ctx: Context, *, username: str, display_name: str, email: str | None
) -> tuple[int, str]:
    """Create a staff account with a one-time password. Returns (user id, password)."""
    username = username.strip()
    if not username or not display_name.strip():
        raise Invalid("Username and display name are required.")
    password = one_time_password()
    try:
        user_id = create_local_user(
            conn,
            username=username,
            display_name=display_name.strip(),
            email=_normalize_email(email),
            password=password,
            now=ctx.now,
            must_change=True,
        )
    except IntegrityError as err:
        raise Duplicate(f"The username {username!r} is already in use.") from err
    _audit(
        ctx,
        conn,
        "user_created",
        user_id,
        new={
            "username": username,
            "display_name": display_name.strip(),
            "email": _normalize_email(email),
            "password": audit.FREE_TEXT_CHANGED,
        },
    )
    return user_id, password


def update_user(
    conn: Connection, ctx: Context, user_id: int, expected_version: int, values: dict[str, Any]
) -> None:
    """Change username, display name or email (AC-01.6)."""
    row = lock_version(conn, "user_account", user_id, expected_version)
    clean: dict[str, Any] = {}
    if "username" in values:
        clean["username"] = str(values["username"]).strip()
        if not clean["username"]:
            raise Invalid("The username cannot be empty.")
    if "display_name" in values:
        clean["display_name"] = str(values["display_name"]).strip()
        if not clean["display_name"]:
            raise Invalid("The display name cannot be empty.")
    if "email" in values:
        clean["email"] = _normalize_email(values["email"])
    previous, new = changed(row, clean)
    if not new:
        return
    assignments = ", ".join(f"{k} = :{k}" for k in new)
    try:
        conn.execute(
            text(
                f"UPDATE user_account SET {assignments}, updated_at = :now,"  # noqa: S608
                " row_version = row_version + 1 WHERE id = :id"
            ),
            {**new, "now": ctx.now, "id": user_id},
        )
    except IntegrityError as err:
        raise Duplicate("That username is already in use.") from err
    _audit(ctx, conn, "user_updated", user_id, previous, new)


def _bump(conn: Connection, user_id: int, now: datetime, assignments: str, **params: Any) -> None:
    conn.execute(
        text(
            f"UPDATE user_account SET {assignments}, updated_at = :now,"  # noqa: S608
            " row_version = row_version + 1 WHERE id = :id"
        ),
        {**params, "now": now, "id": user_id},
    )


def set_status(
    conn: Connection, ctx: Context, user_id: int, expected_version: int, active: bool
) -> int:
    """Deactivate (ending every session; both methods refused, AC-01.4) or reactivate.
    Returns the number of sessions ended."""
    row = lock_version(conn, "user_account", user_id, expected_version)
    status = "active" if active else "deactivated"
    if row.status == status:
        return 0
    if not active and ctx.actor.user_id == user_id:
        raise Invalid("You cannot deactivate your own account.")
    if not active and row.is_break_glass:
        raise Invalid("The break-glass Administrator cannot be deactivated (AC-02.7).")
    _bump(conn, user_id, ctx.now, "status = :s", s=status)
    ended = 0 if active else sessions.end_all_for_user(conn, user_id)
    _audit(
        ctx,
        conn,
        "user_reactivated" if active else "user_deactivated",
        user_id,
        {"status": row.status},
        {"status": status, "sessions_ended": ended},
    )
    return ended


def set_sign_in_method(
    conn: Connection,
    ctx: Context,
    user_id: int,
    expected_version: int,
    method: sessions.AuthMethod,
    enabled: bool,
) -> int:
    """Enable or disable one sign-in method for one user. Disabling ends only that
    method's sessions (AC-02.9, AC-02.10). Returns the number of sessions ended."""
    row = lock_version(conn, "user_account", user_id, expected_version)
    column = "local_login_enabled" if method == "local" else "oidc_login_enabled"
    if bool(getattr(row, column)) == enabled:
        return 0
    if method == "local" and not enabled and row.is_break_glass:
        raise Invalid("The break-glass Administrator must keep local sign-in (AC-02.7).")
    _bump(conn, user_id, ctx.now, f"{column} = :v", v=enabled)
    ended = 0 if enabled else sessions.end_all_for_user(conn, user_id, method)
    _audit(
        ctx,
        conn,
        f"{method}_login_{'enabled' if enabled else 'disabled'}",
        user_id,
        {column: bool(getattr(row, column))},
        {column: enabled, "sessions_ended": ended},
    )
    return ended


def reset_password(conn: Connection, ctx: Context, user_id: int) -> str:
    """Issue a one-time password the user must change at next sign-in; every session of
    the user ends (AC-02.6). Returns the password, shown once."""
    lock_version(conn, "user_account", user_id, None)
    password = one_time_password()
    hashed = passwords.hash_password(password)
    conn.execute(
        text(
            "INSERT INTO local_credential (user_id, password_hash, must_change_password,"
            " password_changed_at) VALUES (:u, :h, TRUE, :now)"
            " ON DUPLICATE KEY UPDATE password_hash = :h, must_change_password = TRUE,"
            " password_changed_at = :now, failed_attempts = 0, locked_until = NULL"
        ),
        {"u": user_id, "h": hashed, "now": ctx.now},
    )
    ended = sessions.end_all_for_user(conn, user_id)
    _audit(
        ctx,
        conn,
        "password_reset",
        user_id,
        {"password": audit.FREE_TEXT_CHANGED},
        {"must_change_password": True, "sessions_ended": ended},
    )
    return password


def reset_totp(conn: Connection, ctx: Context, user_id: int) -> None:
    """Remove a user's TOTP, so they enrol again at next sign-in; their sessions end."""
    lock_version(conn, "user_account", user_id, None)
    if not totp.reset(conn, user_id):
        raise Invalid("This user has no TOTP to reset.")
    ended = sessions.end_all_for_user(conn, user_id)
    _audit(ctx, conn, "totp_reset", user_id, {"totp": "enrolled"}, {"sessions_ended": ended})


def link_identity(conn: Connection, ctx: Context, user_id: int, issuer: str, subject: str) -> int:
    """Link an external identity to a provisioned user (AC-02.11)."""
    lock_version(conn, "user_account", user_id, None)
    issuer, subject = issuer.strip(), subject.strip()
    if not issuer or not subject:
        raise Invalid("Issuer and subject are required.")
    try:
        result = conn.execute(
            text(
                "INSERT INTO oidc_identity (user_id, issuer, subject, link_method, linked_at,"
                " linked_by) VALUES (:u, :i, :s, 'administrator', :now, :by)"
            ),
            {"u": user_id, "i": issuer, "s": subject, "now": ctx.now, "by": ctx.actor.user_id},
        )
    except IntegrityError as err:
        raise Duplicate("This identity is already linked to a user.") from err
    _audit(
        ctx,
        conn,
        "oidc_identity_linked",
        user_id,
        None,
        {"issuer": issuer, "subject": subject, "method": "administrator"},
    )
    return int(result.lastrowid)


def unlink_identity(conn: Connection, ctx: Context, user_id: int, identity_id: int) -> None:
    """Unlink an identity; it is denied afterwards (AC-02.11). The user's OIDC sessions end,
    since a session does not record which identity opened it."""
    row = conn.execute(
        text(
            "SELECT issuer, subject FROM oidc_identity WHERE id = :id AND user_id = :u FOR UPDATE"
        ),
        {"id": identity_id, "u": user_id},
    ).one_or_none()
    if row is None:
        raise NotFound("That identity is not linked to this user.")
    conn.execute(text("DELETE FROM oidc_identity WHERE id = :id"), {"id": identity_id})
    ended = sessions.end_all_for_user(conn, user_id, "oidc")
    _audit(
        ctx,
        conn,
        "oidc_identity_unlinked",
        user_id,
        {"issuer": row.issuer, "subject": row.subject},
        {"sessions_ended": ended},
    )


# --- Reading --------------------------------------------------------------------------


@dataclass(frozen=True)
class UserRow:
    id: int
    username: str
    display_name: str
    email: str | None
    status: str
    local_login_enabled: bool
    oidc_login_enabled: bool
    is_break_glass: bool
    row_version: int
    section_count: int


_USER_COLUMNS = (
    "u.id, u.username, u.display_name, u.email, u.status, u.local_login_enabled,"
    " u.oidc_login_enabled, u.is_break_glass, u.row_version,"
    " (SELECT COUNT(*) FROM section_instructor si WHERE si.user_id = u.id) AS section_count"
)


def _user_row(r: Any) -> UserRow:
    return UserRow(
        r.id,
        r.username,
        r.display_name,
        r.email,
        r.status,
        bool(r.local_login_enabled),
        bool(r.oidc_login_enabled),
        bool(r.is_break_glass),
        r.row_version,
        r.section_count,
    )


def list_users(
    conn: Connection, *, search: str | None, status: str | None, limit: int, offset: int
) -> tuple[list[UserRow], int]:
    where: list[str] = ["1 = 1"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if search:
        where.append("(u.username LIKE :q OR u.display_name LIKE :q OR u.email LIKE :q)")
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params["q"] = f"%{escaped}%"
    if status:
        where.append("u.status = :status")
        params["status"] = status
    clause = " AND ".join(where)
    # `clause` joins constant fragments only; every value is a bound parameter.
    count_sql = f"SELECT COUNT(*) FROM user_account u WHERE {clause}"  # noqa: S608
    total = conn.execute(text(count_sql), params).scalar_one()
    rows = conn.execute(
        text(
            f"SELECT {_USER_COLUMNS} FROM user_account u WHERE {clause}"  # noqa: S608
            " ORDER BY u.display_name, u.id LIMIT :limit OFFSET :offset"
        ),
        params,
    ).all()
    return [_user_row(r) for r in rows], int(total)


def get_user(conn: Connection, user_id: int) -> UserRow:
    row = conn.execute(
        text(f"SELECT {_USER_COLUMNS} FROM user_account u WHERE u.id = :id"),  # noqa: S608
        {"id": user_id},
    ).one_or_none()
    if row is None:
        raise NotFound(f"user {user_id} does not exist")
    return _user_row(row)


def identities(conn: Connection, user_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            "SELECT id, issuer, subject, link_method, linked_at FROM oidc_identity"
            " WHERE user_id = :u ORDER BY id"
        ),
        {"u": user_id},
    ).all()
    return [dict(r._mapping) for r in rows]


def credentials(conn: Connection, user_id: int) -> dict[str, Any]:
    local = conn.execute(
        text("SELECT must_change_password FROM local_credential WHERE user_id = :u"),
        {"u": user_id},
    ).one_or_none()
    state = totp.state(conn, user_id)
    return {
        "has_local_password": local is not None,
        "must_change_password": bool(local.must_change_password) if local else False,
        "totp_enrolled": state.verified,
    }


def display_names(conn: Connection, user_ids: set[int]) -> dict[int, str]:
    if not user_ids:
        return {}
    rows = conn.execute(
        text("SELECT id, display_name FROM user_account WHERE id IN :ids").bindparams(
            bindparam("ids", expanding=True)
        ),
        {"ids": sorted(user_ids)},
    ).all()
    return {r.id: r.display_name for r in rows}
