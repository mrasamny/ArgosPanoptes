"""Per-request authentication, CSRF, authorization declarations and response headers.

Every API operation declares an action with `@requires(action)`, or is marked `@public`.
`check_declarations()` runs at startup and in CI: an operation with neither fails it, so
nothing is reachable by default (AC-03.4; architecture §13).
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

from flask import Flask, Response, current_app, g, request
from werkzeug.wrappers import Response as BaseResponse

from argos.access.model import Principal
from argos.access.policy import authorize, known_actions
from argos.access.service import grants_for
from argos.api.errors import ApiError
from argos.identity import service as identity
from argos.identity import sessions
from argos.identity.clock import utcnow

F = TypeVar("F", bound=Callable[..., Any])
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSRF_HEADER = "X-CSRF-Token"


def public[G: Callable[..., Any]](fn: G) -> G:
    fn._argos_public = True  # type: ignore[attr-defined]
    return fn


def requires(action: str, load: Callable[..., Any] | None = None) -> Callable[[F], F]:
    """Declare the operation's action; the decision is made before the view runs.
    `load(**view_args)` resolves the resource's position; a missing resource is refused
    exactly like a forbidden one (403), so existence is never disclosed. The decision is
    made in the request hook, before the body or query is parsed."""

    def decorate(fn: F) -> F:
        @wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            # The request hook decided before the body was parsed (`install`); this is a
            # second line of defence should the hook ever be bypassed.
            if g.get("authorized_action") != action:
                _decide(action, load, kwargs)
            return fn(*args, **kwargs)

        wrapper._argos_action = action  # type: ignore[attr-defined]
        wrapper._argos_load = load  # type: ignore[attr-defined]
        return wrapper  # type: ignore[return-value]

    return decorate


def _decide(action: str, load: Callable[..., Any] | None, view_args: dict[str, Any]) -> None:
    principal: Principal | None = g.get("principal")
    if principal is None:
        raise ApiError(401, "Sign in to continue.")
    resource = load(**view_args) if load is not None else None
    if not authorize(principal, action, resource):
        raise ApiError(403, "You do not have permission for this action.")
    g.authorized_action = action


def check_declarations(app: Flask) -> None:
    missing, unknown = [], []
    actions = known_actions()
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api/"):
            continue
        view = app.view_functions[rule.endpoint]
        if getattr(view, "_argos_public", False):
            continue
        action = getattr(view, "_argos_action", None)
        if action is None:
            missing.append(rule.rule)
        elif action not in actions:
            unknown.append(f"{rule.rule} -> {action}")
    if missing or unknown:
        raise RuntimeError(
            f"API operations without a declared action: {missing}; unknown actions: {unknown}"
        )


def install(app: Flask) -> None:
    @app.before_request
    def _authenticate() -> None:
        g.request_id = str(uuid.uuid4())
        g.started = time.monotonic()
        g.principal = None
        g.session = None
        g.clear_cookie = False
        if not request.path.startswith("/api/"):
            return
        settings = current_app.config["ARGOS_SETTINGS"]
        engine = current_app.config["ARGOS_ENGINE"]
        token = request.cookies.get(settings.session_cookie_name)
        if token:
            with engine.begin() as conn:
                active = sessions.load(conn, token, utcnow(), settings.idle_timeout)
                if active is None:
                    g.clear_cookie = True
                else:
                    g.session = active
                    g.principal = Principal(
                        user_id=active.user_id,
                        auth_method=active.auth_method,
                        mfa_satisfied=active.mfa_satisfied,
                        must_change_password=active.auth_method == "local"
                        and identity.must_change_password(conn, active.user_id),
                        grants=grants_for(conn, active.user_id),
                    )
        view = current_app.view_functions.get(request.endpoint or "")
        if view is None:
            return  # 404 or 405 follows
        if request.method not in SAFE_METHODS:
            if getattr(view, "_argos_public", False):
                # Public writes (sign-in) accept JSON only: a cross-site form cannot send it
                # without a CORS preflight, which the same-origin API never answers.
                if not request.is_json:
                    raise ApiError(415, "Send the request as application/json.")
            elif g.session is None or not g.session.csrf_matches(request.headers.get(CSRF_HEADER)):
                if g.session is None:
                    raise ApiError(401, "Sign in to continue.")
                raise ApiError(403, "The request is missing a valid CSRF token. Reload the page.")
        # Decide before the request body or query is parsed, so a refused caller learns
        # nothing from validation errors (AC-03.4). A resource's position is resolved from
        # the path; a missing resource is refused like a forbidden one.
        action = getattr(view, "_argos_action", None)
        if action is not None:
            _decide(action, getattr(view, "_argos_load", None), dict(request.view_args or {}))

    @app.after_request
    def _headers(response: Response) -> Response:
        h = response.headers
        h["X-Request-ID"] = g.get("request_id", "")
        h["X-Content-Type-Options"] = "nosniff"
        h["Referrer-Policy"] = "no-referrer"
        h["X-Frame-Options"] = "DENY"
        h["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:;"
            " connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self';"
            " frame-ancestors 'none'"
        )
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        settings = current_app.config["ARGOS_SETTINGS"]
        if not settings.is_development:
            h["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        if request.path.startswith("/api/"):
            h["Cache-Control"] = "no-store"
        if g.get("clear_cookie"):
            clear_session_cookie(response)
        return response


def set_session_cookie(response: BaseResponse, token: str, expires: Any) -> None:
    settings = current_app.config["ARGOS_SETTINGS"]
    response.set_cookie(
        settings.session_cookie_name,
        token,
        expires=expires,
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="Lax",
    )


def clear_session_cookie(response: BaseResponse) -> None:
    settings = current_app.config["ARGOS_SETTINGS"]
    response.delete_cookie(
        settings.session_cookie_name,
        path="/",
        secure=settings.secure_cookies,
        httponly=True,
        samesite="Lax",
    )
