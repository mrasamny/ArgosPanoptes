"""Administrator TOTP (AC-02.4) and the global local sign-in switch (AC-02.7).
Synthetic accounts only."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pyotp
import pytest
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from argos.api import create_app
from argos.audit import service as audit
from argos.config import Settings
from argos.identity import totp
from argos.identity.clock import utcnow
from tests.api.conftest import FIELD_KEYS, csrf, enrol_totp, grant, login, next_code

HTTPS = "https://localhost"
pytestmark = pytest.mark.db


def _admin(app_engine: Engine, make_user: Any) -> tuple[int, str]:
    uid, username = make_user()
    grant(app_engine, uid, "administrator")
    return uid, username


def test_ac_02_4_admin_without_totp_must_enrol_before_any_access(
    client: FlaskClient, app_engine: Engine, make_user: Any
) -> None:
    uid, username = _admin(app_engine, make_user)
    body = login(client, username).get_json()
    assert body["totp_required"] == "enrol"
    assert body["mfa_satisfied"] is False
    headers = {"X-CSRF-Token": body["csrf_token"]}
    # No Administrator access, nor anything else, until TOTP is enrolled and verified.
    assert client.get("/api/v1/users", base_url=HTTPS).status_code == 403
    assert client.get("/api/v1/terms", base_url=HTTPS).status_code == 403

    enrolment = client.post("/api/v1/auth/totp/enrolment", headers=headers, base_url=HTTPS)
    assert enrolment.status_code == 200
    secret = enrolment.get_json()["secret"]
    assert enrolment.get_json()["otpauth_uri"].startswith("otpauth://totp/")
    with app_engine.connect() as conn:
        stored = conn.execute(
            text("SELECT secret_ciphertext FROM totp_credential WHERE user_id = :u"), {"u": uid}
        ).scalar_one()
    assert secret.encode() not in stored  # encrypted at the application level (ADR-012)

    wrong = client.post(
        "/api/v1/auth/totp", json={"code": "000000"}, headers=headers, base_url=HTTPS
    )
    assert wrong.status_code == 401
    assert client.get("/api/v1/users", base_url=HTTPS).status_code == 403

    ok = client.post(
        "/api/v1/auth/totp",
        json={"code": pyotp.TOTP(secret).now()},
        headers=headers,
        base_url=HTTPS,
    )
    assert ok.status_code == 200
    assert ok.get_json()["mfa_satisfied"] is True
    assert ok.get_json()["totp_required"] is None
    assert "admin" in ok.get_json()["navigation"]
    assert client.get("/api/v1/users", base_url=HTTPS).status_code == 200
    with app_engine.connect() as conn:
        actions = [e.action for e in audit.events_for(conn, "user_account", uid)]
    assert "totp_enrolled" in actions and "totp_failed" in actions


def test_ac_02_4_enrolled_admin_verifies_and_the_session_is_replaced(
    client: FlaskClient, app_engine: Engine, make_user: Any, settings: Settings
) -> None:
    uid, username = _admin(app_engine, make_user)
    secret = enrol_totp(app_engine, uid, username)
    body = login(client, username).get_json()
    assert body["totp_required"] == "verify"
    first_cookie = client.get_cookie(settings.session_cookie_name, domain="localhost")
    assert first_cookie is not None
    headers = {"X-CSRF-Token": body["csrf_token"]}
    # A verified enrolment cannot be replaced by the user.
    again = client.post("/api/v1/auth/totp/enrolment", headers=headers, base_url=HTTPS)
    assert again.status_code == 409
    code = next_code(secret)
    r = client.post("/api/v1/auth/totp", json={"code": code}, headers=headers, base_url=HTTPS)
    assert r.status_code == 200
    second_cookie = client.get_cookie(settings.session_cookie_name, domain="localhost")
    assert second_cookie is not None and second_cookie.value != first_cookie.value


def test_a_totp_code_cannot_be_replayed(app_engine: Engine, make_user: Any) -> None:
    uid, username = _admin(app_engine, make_user)
    secret = enrol_totp(app_engine, uid, username)
    code = next_code(secret)
    with app_engine.begin() as conn:
        assert totp.verify(conn, uid, code, FIELD_KEYS, utcnow())
        assert not totp.verify(conn, uid, code, FIELD_KEYS, utcnow())


def test_totp_guessing_is_throttled(
    client: FlaskClient, app_engine: Engine, make_user: Any, settings: Settings
) -> None:
    uid, username = _admin(app_engine, make_user)
    secret = enrol_totp(app_engine, uid, username)
    headers = {"X-CSRF-Token": login(client, username).get_json()["csrf_token"]}
    for _ in range(settings.throttle_max_failures):
        r = client.post(
            "/api/v1/auth/totp", json={"code": "123456"}, headers=headers, base_url=HTTPS
        )
        assert r.status_code == 401
    # Locked: even the right code is refused for the lockout period.
    r = client.post(
        "/api/v1/auth/totp", json={"code": next_code(secret)}, headers=headers, base_url=HTTPS
    )
    assert r.status_code == 401


def test_a_director_signs_in_locally_without_totp(
    client: FlaskClient, app_engine: Engine, make_user: Any
) -> None:
    uid, username = make_user()
    grant(app_engine, uid, "director", scope_type="institution")
    body = login(client, username).get_json()
    assert body["totp_required"] is None
    assert client.get("/api/v1/terms", base_url=HTTPS).status_code == 200
    assert client.get("/api/v1/users", base_url=HTTPS).status_code == 403


def test_granting_administrator_to_a_signed_in_user_requires_totp_next(
    client: FlaskClient, app_engine: Engine, make_user: Any
) -> None:
    uid, username = make_user()
    login(client, username)
    assert client.get("/api/v1/terms", base_url=HTTPS).status_code == 200
    grant(app_engine, uid, "administrator")
    # Roles are read at access time: the very next request needs TOTP first.
    assert client.get("/api/v1/terms", base_url=HTTPS).status_code == 403
    assert client.get("/api/v1/auth/session", base_url=HTTPS).get_json()["totp_required"] == (
        "enrol"
    )


# --- AC-02.7: local sign-in disabled globally ------------------------------------------------


def test_ac_02_7_global_disablement_leaves_only_break_glass(
    app_engine: Engine, make_user: Any, settings: Settings
) -> None:
    app = create_app(replace(settings, local_login_enabled=False), engine=app_engine)
    _, ordinary = make_user()
    with app_engine.begin() as conn:
        conn.execute(text("UPDATE user_account SET is_break_glass = FALSE WHERE is_break_glass"))
    bg_id, break_glass = make_user()
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE user_account SET is_break_glass = TRUE WHERE id = :u"), {"u": bg_id}
        )
    try:
        with app.test_client() as client:
            client.environ_base["REMOTE_ADDR"] = "10.9.9.9"
            assert login(client, ordinary).status_code == 401
            assert login(client, break_glass).status_code == 200
            methods = client.get("/api/v1/auth/methods", base_url=HTTPS).get_json()
            assert methods == {"local": False, "oidc": False}
    finally:
        with app_engine.begin() as conn:
            conn.execute(
                text("UPDATE user_account SET is_break_glass = FALSE WHERE id = :u"), {"u": bg_id}
            )


def test_csrf_is_required_for_totp(client: FlaskClient, app_engine: Engine, make_user: Any) -> None:
    _, username = _admin(app_engine, make_user)
    login(client, username)
    r = client.post("/api/v1/auth/totp", json={"code": "123456"}, base_url=HTTPS)
    assert r.status_code == 403
    assert csrf(client)  # the session still works
