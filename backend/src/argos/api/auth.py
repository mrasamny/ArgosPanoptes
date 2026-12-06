"""Sign-in, session and password endpoints (architecture §16: Session)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from flask import current_app, g, jsonify, make_response, redirect, request
from flask.typing import ResponseReturnValue
from flask_smorest import Blueprint
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import Engine, text
from werkzeug.wrappers import Response as BaseResponse

from argos.access.model import Principal
from argos.access.service import grants_for
from argos.api.errors import ApiError
from argos.api.schemas import (
    LoginRequest,
    PasswordChangeRequest,
    SessionResponse,
    SignInMethods,
    TotpEnrolment,
    TotpRequest,
)
from argos.api.security import clear_session_cookie, public, requires, set_session_cookie
from argos.audit import service as audit
from argos.config import Settings
from argos.identity import oidc, sessions, throttle, totp
from argos.identity import service as identity
from argos.identity.clock import utcnow
from argos.identity.passwords import PasswordRejected
from argos.identity.throttle import ThrottlePolicy
from argos.identity.throttle import key as throttle_key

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
        totp_state = totp.state(conn, user_id)
    assert user is not None
    # AC-02.4: a local Administrator session proves TOTP before anything else.
    totp_step = None
    if principal.mfa_pending:
        totp_step = "verify" if totp_state.verified else "enrol"
    return {
        "user": {"id": user.id, "username": user.username, "display_name": user.display_name},
        "auth_method": principal.auth_method,
        "mfa_satisfied": principal.mfa_satisfied,
        "must_change_password": principal.must_change_password,
        "totp_required": totp_step,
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
            local_login_globally_enabled=settings.local_login_enabled,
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


def _session_response(user_id: int, new: sessions.NewSession, principal: Principal) -> BaseResponse:
    body_out = SessionResponse().dump(session_body(user_id, new, new.csrf_token, principal))
    response = make_response(jsonify(body_out), 200)
    set_session_cookie(response, new.token, new.absolute_expiry_at)
    return response


# --- Sign-in methods -----------------------------------------------------------------------


@blp.route("/methods", methods=["GET"])
@blp.response(200, SignInMethods)
@public
def methods() -> dict[str, bool]:
    """Which sign-in methods the sign-in page offers. With local sign-in disabled globally,
    only the break-glass Administrator can use it (AC-02.7)."""
    settings = _settings()
    return {"local": settings.local_login_enabled, "oidc": settings.oidc is not None}


# --- Administrator TOTP (AC-02.4) ------------------------------------------------------------


@blp.route("/totp/enrolment", methods=["POST"])
@blp.response(200, TotpEnrolment)
@blp.alt_response(409, description="TOTP is already enrolled")
@requires("session.totp")
def totp_enrol() -> dict[str, str]:
    """Start (or restart) TOTP enrolment: a new secret, shown once. Enrolment completes
    with the first correct code."""
    with _engine().begin() as conn:
        user = identity.get_user(conn, g.principal.user_id)
        assert user is not None
        try:
            enrolment = totp.start_enrolment(conn, user.id, user.username, _settings().field_keys)
        except totp.TotpError as err:
            raise ApiError(409, str(err)) from err
        audit.write(
            conn,
            actor=audit.Actor("user", user.id, "local"),
            action="totp_enrolment_started",
            entity_type="user_account",
            entity_id=user.id,
            request_id=g.request_id,
        )
    return {"secret": enrolment.secret, "otpauth_uri": enrolment.uri}


TOTP_FAILED = "The code is not correct. Check the time on your device and try again."


@blp.route("/totp", methods=["POST"])
@blp.arguments(TotpRequest)
@blp.response(200, SessionResponse)
@blp.alt_response(401, description="The code is not correct, or too many attempts")
@requires("session.totp")
def totp_verify(body: dict[str, str]) -> ResponseReturnValue:
    """Prove a TOTP code. The session is replaced by one that satisfies MFA."""
    settings = _settings()
    policy = ThrottlePolicy(
        settings.throttle_key,
        settings.throttle_max_failures,
        settings.throttle_window,
        settings.throttle_lockout,
    )
    principal: Principal = g.principal
    keys = [throttle_key(policy, "totp", str(principal.user_id))]
    now = utcnow()
    actor = audit.Actor("user", principal.user_id, "local")
    with _engine().begin() as conn:
        if throttle.is_locked(conn, keys, now):
            audit.write(
                conn,
                actor=actor,
                action="totp_throttled",
                entity_type="user_account",
                entity_id=principal.user_id,
                request_id=g.request_id,
            )
            ok = False
        else:
            was_verified = totp.state(conn, principal.user_id).verified
            ok = totp.verify(conn, principal.user_id, body["code"], settings.field_keys, now)
            if ok:
                throttle.clear(conn, keys)
                sessions.end(conn, g.session.id)
                new = sessions.create(
                    conn,
                    principal.user_id,
                    "local",
                    True,
                    now,
                    settings.absolute_timeout,
                    settings.secret_key,
                )
                audit.write(
                    conn,
                    actor=actor,
                    action="totp_verified" if was_verified else "totp_enrolled",
                    entity_type="user_account",
                    entity_id=principal.user_id,
                    request_id=g.request_id,
                )
            else:
                throttle.record_failure(conn, policy, keys, now)
                audit.write(
                    conn,
                    actor=actor,
                    action="totp_failed",
                    entity_type="user_account",
                    entity_id=principal.user_id,
                    request_id=g.request_id,
                )
    if not ok:
        raise ApiError(401, TOTP_FAILED)
    upgraded = Principal(principal.user_id, "local", True, False, principal.grants)
    return _session_response(principal.user_id, new, upgraded)


# --- OIDC (architecture §12.2) -------------------------------------------------------------


def _oidc_cookie_name() -> str:
    return "__Host-argos_oidc" if _settings().secure_cookies else "argos_oidc"


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(_settings().secret_key, salt="argos-oidc-transaction")


def _transport() -> oidc.Transport:
    return current_app.config.get("ARGOS_OIDC_TRANSPORT") or oidc.UrllibTransport()


def _oidc_failed() -> BaseResponse:
    response = redirect("/sign-in?oidc=failed", code=302)
    response.delete_cookie(
        _oidc_cookie_name(),
        path="/",
        secure=_settings().secure_cookies,
        httponly=True,
        samesite="Lax",
    )
    return response


@blp.route("/oidc/start", methods=["GET"])
@blp.response(302)
@public
def oidc_start() -> ResponseReturnValue:
    """Begin OIDC sign-in: redirect to the provider (code flow, PKCE, state, nonce)."""
    settings = _settings()
    if settings.oidc is None:
        raise ApiError(404, "OIDC sign-in is not configured.")
    try:
        url, txn = oidc.begin(settings.oidc, _transport())
    except (oidc.OidcError, OSError) as err:
        current_app.logger.warning("oidc start failed: %s", type(err).__name__)
        return _oidc_failed()
    response = redirect(url, code=302)
    response.set_cookie(
        _oidc_cookie_name(),
        _serializer().dumps([txn.state, txn.nonce, txn.code_verifier]),
        max_age=600,
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="Lax",
    )
    return response


@blp.route("/oidc/callback", methods=["GET"])
@blp.response(302)
@public
def oidc_callback() -> ResponseReturnValue:
    """Finish OIDC sign-in. Any failure returns to the sign-in page with one generic
    message; the reason is audited, never shown (AC-02.5, AC-02.12)."""
    settings = _settings()
    if settings.oidc is None:
        raise ApiError(404, "OIDC sign-in is not configured.")
    raw = request.cookies.get(_oidc_cookie_name(), "")
    try:
        state, nonce, verifier = _serializer().loads(raw, max_age=600)
        txn = oidc.Transaction(state, nonce, verifier)
        claims = oidc.complete(
            settings.oidc,
            _transport(),
            txn,
            code=request.args.get("code", ""),
            state=request.args.get("state", ""),
        )
    except (BadSignature, ValueError, oidc.OidcError, OSError) as err:
        with _engine().begin() as conn:
            audit.write(
                conn,
                actor=audit.ANONYMOUS,
                action="oidc_sign_in_refused",
                entity_type="user_account",
                entity_id="unknown",
                request_id=g.request_id,
                new={"reason": type(err).__name__},
            )
        return _oidc_failed()
    with _engine().begin() as conn:
        result = oidc.sign_in(
            conn,
            claims,
            settings.oidc,
            now=utcnow(),
            absolute_timeout=settings.absolute_timeout,
            idle_timeout=settings.idle_timeout,
            request_id=g.request_id,
            secret=settings.secret_key,
        )
    if not result.ok or result.session is None:
        return _oidc_failed()
    response = redirect("/", code=302)
    response.delete_cookie(
        _oidc_cookie_name(), path="/", secure=settings.secure_cookies, httponly=True, samesite="Lax"
    )
    set_session_cookie(response, result.session.token, result.session.absolute_expiry_at)
    return response
