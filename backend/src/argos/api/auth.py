"""Sign-in, session and password endpoints (architecture §16: Session)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from flask import current_app, g, jsonify, make_response, request
from flask.typing import ResponseReturnValue
from flask_smorest import Blueprint
from sqlalchemy import Engine, text

from argos.access.model import Principal
from argos.access.service import grants_for
from argos.api.errors import ApiError
from argos.api.schemas import LoginRequest, PasswordChangeRequest, SessionResponse
from argos.api.security import clear_session_cookie, public, requires, set_session_cookie
from argos.config import Settings
from argos.identity import service as identity
from argos.identity import sessions
from argos.identity.clock import utcnow
from argos.identity.passwords import PasswordRejected
from argos.identity.throttle import ThrottlePolicy

blp = Blueprint("auth", __name__, url_prefix="/api/v1/auth", description="Sign-in and session")


def _settings() -> Settings:
    return current_app.config["ARGOS_SETTINGS"]  # type: ignore[no-any-return]


def _engine() -> Engine:
    return current_app.config["ARGOS_ENGINE"]  # type: ignore[no-any-return]


def _navigation(principal: Principal, is_instructor: bool) -> list[str]:
    """Header items appear only for permissions they lead to (UI design §4.1). Areas are
    added as their increments deliver them; Admin needs an MFA-satisfied session."""
    items = ["home"]
    if is_instructor or principal.has_role("director"):
        items.append("assessments")
    if principal.grants or is_instructor:
        items.append("reports")
    if principal.has_role("director") or principal.is_administrator:
        items += ["curriculum", "sections"]
    if principal.is_administrator:
        items.append("admin")
    return items


def _idle_expiry(session: sessions.ActiveSession | sessions.NewSession) -> datetime:
    """When the session ends unless used again, as the server will enforce it. The client
    shows this deadline rather than predicting one (REV-028 I0-002)."""
    if isinstance(session, sessions.ActiveSession):
        return session.idle_expiry_at
    return min(session.created_at + _settings().idle_timeout, session.absolute_expiry_at)


def session_body(
    user_id: int,
    session: sessions.ActiveSession | sessions.NewSession,
    csrf_token: str,
    principal: Principal,
) -> dict[str, Any]:
    with _engine().connect() as conn:
        user = identity.get_user(conn, user_id)
        is_instructor = bool(
            conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM section_instructor WHERE user_id = :u)"),
                {"u": user_id},
            ).scalar()
        )
    assert user is not None
    return {
        "user": {"id": user.id, "username": user.username, "display_name": user.display_name},
        "auth_method": principal.auth_method,
        "mfa_satisfied": principal.mfa_satisfied,
        "must_change_password": principal.must_change_password,
        "roles": [g_.__dict__ for g_ in principal.grants],
        "is_instructor": is_instructor,
        "navigation": _navigation(principal, is_instructor),
        "csrf_token": csrf_token,
        "idle_timeout_seconds": int(_settings().idle_timeout.total_seconds()),
        # Stored as naive UTC; sent with an explicit offset so browsers do not read local time.
        "absolute_expires_at": session.absolute_expiry_at.replace(tzinfo=UTC),
        "idle_expires_at": _idle_expiry(session).replace(tzinfo=UTC),
    }


@blp.route("/login", methods=["POST"])
@blp.arguments(LoginRequest)
@blp.response(200, SessionResponse)
@blp.alt_response(401, description="Sign-in failed (the same response for every cause)")
@public
def login(body: dict[str, str]) -> ResponseReturnValue:
    """Sign in with a local account (AC-02.1 – AC-02.3)."""
    settings = _settings()
    policy = ThrottlePolicy(
        settings.throttle_key,
        settings.throttle_max_failures,
        settings.throttle_window,
        settings.throttle_lockout,
    )
    with _engine().begin() as conn:
        result = identity.sign_in_local(
            conn,
            username=body["username"],
            password=body["password"],
            address=request.remote_addr or "unknown",
            policy=policy,
            absolute_timeout=settings.absolute_timeout,
            idle_timeout=settings.idle_timeout,
            now=utcnow(),
            request_id=g.request_id,
            secret=settings.secret_key,
        )
    if not result.ok:
        raise ApiError(401, identity.SIGN_IN_FAILED)
    assert result.user is not None and result.session is not None
    with _engine().connect() as conn:
        grants = grants_for(conn, result.user.id)
    principal = Principal(result.user.id, "local", False, result.must_change_password, grants)
    body_out = SessionResponse().dump(
        session_body(result.user.id, result.session, result.session.csrf_token, principal)
    )
    response = make_response(jsonify(body_out), 200)
    set_session_cookie(response, result.session.token, result.session.absolute_expiry_at)
    return response


@blp.route("/session", methods=["GET"])
@blp.response(200, SessionResponse)
@requires("session.read")
def current_session() -> dict[str, Any]:
    """The signed-in user, their roles, the CSRF token and the session's limits."""
    active: sessions.ActiveSession = g.session
    csrf = sessions.csrf_token_for(_settings().secret_key, active.id)
    return session_body(active.user_id, active, csrf, g.principal)


@blp.route("/logout", methods=["POST"])
@blp.response(204)
@requires("session.sign_out")
def logout() -> ResponseReturnValue:
    """End this session."""
    with _engine().begin() as conn:
        identity.sign_out(conn, g.session, g.request_id)
    response = make_response("", 204)
    clear_session_cookie(response)
    return response


@blp.route("/password", methods=["POST"])
@blp.arguments(PasswordChangeRequest)
@blp.response(200, SessionResponse)
@blp.alt_response(422, description="The new password does not meet the policy")
@requires("session.change_password")
def change_password(body: dict[str, str]) -> ResponseReturnValue:
    """Change your own local password. Every session ends; this one is replaced (AC-02.8)."""
    settings = _settings()
    try:
        with _engine().begin() as conn:
            new = identity.change_password(
                conn,
                session=g.session,
                current_password=body["current_password"],
                new_password=body["new_password"],
                now=utcnow(),
                absolute_timeout=settings.absolute_timeout,
                request_id=g.request_id,
                secret=settings.secret_key,
            )
    except PasswordRejected as err:
        raise ApiError(422, str(err)) from err
    principal = Principal(
        g.principal.user_id,
        g.principal.auth_method,
        g.principal.mfa_satisfied,
        False,
        g.principal.grants,
    )
    body_out = SessionResponse().dump(
        session_body(principal.user_id, new, new.csrf_token, principal)
    )
    response = make_response(jsonify(body_out), 200)
    set_session_cookie(response, new.token, new.absolute_expiry_at)
    return response
