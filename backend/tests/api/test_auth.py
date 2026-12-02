"""Local sign-in, sessions and CSRF (AC-02.1 – AC-02.3, AC-02.8; architecture §12.1)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from argos.identity import passwords
from argos.identity.passwords import PasswordRejected
from tests.api.conftest import PASSWORD, login

pytestmark = pytest.mark.db
HTTPS = "https://localhost"


def csrf(client: FlaskClient) -> str:
    return client.get("/api/v1/auth/session", base_url=HTTPS).get_json()["csrf_token"]


# --- AC-02.1, AC-02.2: password policy -------------------------------------------------------


def test_eleven_characters_rejected_twelve_accepted_no_composition_rule() -> None:
    with pytest.raises(PasswordRejected):
        passwords.check_policy("abcdefghijk")  # 11 characters
    passwords.check_policy(
        "abcdefghijkl" if not passwords.is_common("abcdefghijkl") else "zqxjvkwpmrtb"
    )  # 12 lower-case letters: no composition rule


@pytest.mark.parametrize(
    "common", ["password1234", "123456789012", "passwordpassword", "PASSWORD1234"]
)
def test_common_or_breached_password_rejected(common: str) -> None:
    with pytest.raises(PasswordRejected, match="common or breached"):
        passwords.check_policy(common)


def test_password_change_enforces_policy(client: FlaskClient, make_user: Any) -> None:
    _, username = make_user()
    login(client, username)
    token = csrf(client)
    for bad in ("short-pass1", "password1234"):
        r = client.post(
            "/api/v1/auth/password",
            base_url=HTTPS,
            headers={"X-CSRF-Token": token},
            json={"current_password": PASSWORD, "new_password": bad},
        )
        assert r.status_code == 422
        assert r.mimetype == "application/problem+json"
        assert bad not in r.get_data(as_text=True)


# --- AC-02.8: hashing, cookies, timeouts, invalidation -----------------------------------------


def test_password_stored_as_argon2id(app_engine: Engine, make_user: Any) -> None:
    uid, _ = make_user()
    with app_engine.connect() as conn:
        encoded = conn.execute(
            text("SELECT password_hash FROM local_credential WHERE user_id = :u"), {"u": uid}
        ).scalar_one()
    assert encoded.startswith("$argon2id$")
    assert PASSWORD not in encoded


def test_sign_in_sets_secure_httponly_cookie(client: FlaskClient, make_user: Any) -> None:
    _, username = make_user()
    r = login(client, username)
    assert r.status_code == 200
    cookie = r.headers["Set-Cookie"]
    assert cookie.startswith("__Host-argos_session=")
    for attribute in ("Secure", "HttpOnly", "SameSite=Lax", "Path=/"):
        assert attribute in cookie
    assert "Domain" not in cookie
    body = r.get_json()
    assert body["user"]["username"] == username
    assert body["idle_timeout_seconds"] == 1800
    assert "password" not in r.get_data(as_text=True).lower().replace("must_change_password", "")


def test_session_token_not_stored(app_engine: Engine, client: FlaskClient, make_user: Any) -> None:
    uid, username = make_user()
    r = login(client, username)
    token = r.headers["Set-Cookie"].split(";")[0].split("=", 1)[1]
    with app_engine.connect() as conn:
        ids = (
            conn.execute(text("SELECT id FROM user_session WHERE user_id = :u"), {"u": uid})
            .scalars()
            .all()
        )
    assert len(ids) == 1 and token.encode() not in ids[0]


def _age_session(app_engine: Engine, uid: int, **delta: Any) -> None:
    with app_engine.begin() as conn:
        if "idle" in delta:
            conn.execute(
                text(
                    "UPDATE user_session SET last_activity_at = last_activity_at - "
                    "INTERVAL :m MINUTE WHERE user_id = :u"
                ),
                {"m": delta["idle"], "u": uid},
            )
        if "absolute" in delta:
            conn.execute(
                text(
                    "UPDATE user_session SET absolute_expiry_at = UTC_TIMESTAMP(6) - "
                    "INTERVAL 1 SECOND WHERE user_id = :u"
                ),
                {"u": uid},
            )


def test_idle_timeout(app_engine: Engine, client: FlaskClient, make_user: Any) -> None:
    uid, username = make_user()
    login(client, username)
    _age_session(app_engine, uid, idle=29)
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 200
    _age_session(app_engine, uid, idle=31)
    r = client.get("/api/v1/auth/session", base_url=HTTPS)
    assert r.status_code == 401
    assert "Max-Age=0" in r.headers.get(
        "Set-Cookie", ""
    ) or "expires=Thu, 01 Jan 1970" in r.headers.get("Set-Cookie", "")


def test_absolute_timeout(app_engine: Engine, client: FlaskClient, make_user: Any) -> None:
    uid, username = make_user()
    login(client, username)
    _age_session(app_engine, uid, absolute=True)
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401


def test_session_reports_the_server_idle_deadline(
    app_engine: Engine, client: FlaskClient, make_user: Any
) -> None:
    """REV-028 I0-002: the client shows the deadline the server enforces, in UTC."""
    uid, username = make_user()
    body = login(client, username).get_json()
    for key in ("idle_expires_at", "absolute_expires_at"):
        assert body[key].endswith("+00:00"), key
    first = datetime.fromisoformat(body["idle_expires_at"])
    assert abs(first - (datetime.now(UTC) + timedelta(minutes=30))) < timedelta(seconds=30)
    assert first <= datetime.fromisoformat(body["absolute_expires_at"])
    # Within a minute of the last recorded activity the deadline does not move ...
    again = client.get("/api/v1/auth/session", base_url=HTTPS).get_json()
    assert again["idle_expires_at"] == body["idle_expires_at"]
    # ... after it, a request extends it, and the response says so.
    _age_session(app_engine, uid, idle=10)
    renewed = datetime.fromisoformat(
        client.get("/api/v1/auth/session", base_url=HTTPS).get_json()["idle_expires_at"]
    )
    assert abs(renewed - (datetime.now(UTC) + timedelta(minutes=30))) < timedelta(seconds=30)


def test_rejected_sign_out_leaves_the_session_and_successful_one_ends_it(
    client: FlaskClient, make_user: Any
) -> None:
    """REV-028 I0-001, server side: only a confirmed sign-out ends the session."""
    _, username = make_user()
    login(client, username)
    assert client.post("/api/v1/auth/logout", base_url=HTTPS).status_code == 403
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 200
    token = csrf(client)
    r = client.post("/api/v1/auth/logout", base_url=HTTPS, headers={"X-CSRF-Token": token})
    assert r.status_code == 204
    assert "__Host-argos_session=;" in r.headers.get("Set-Cookie", "")
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401


def test_password_change_invalidates_every_session(
    app: Any, app_engine: Engine, make_user: Any
) -> None:
    uid, username = make_user()
    first, second = app.test_client(), app.test_client()
    login(first, username)
    login(second, username)
    r = first.post(
        "/api/v1/auth/password",
        base_url=HTTPS,
        headers={"X-CSRF-Token": csrf(first)},
        json={"current_password": PASSWORD, "new_password": "A-new-synthetic-passphrase-2"},
    )
    assert r.status_code == 200
    assert second.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401
    assert first.get("/api/v1/auth/session", base_url=HTTPS).status_code == 200
    with app_engine.connect() as conn:
        assert (
            conn.execute(
                text("SELECT COUNT(*) FROM user_session WHERE user_id = :u"), {"u": uid}
            ).scalar_one()
            == 1
        )
    third = app.test_client()
    assert login(third, username).status_code == 401
    assert login(third, username, "A-new-synthetic-passphrase-2").status_code == 200


def test_deactivated_user_session_ends(
    app_engine: Engine, client: FlaskClient, make_user: Any
) -> None:
    uid, username = make_user()
    login(client, username)
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE user_account SET status = 'deactivated' WHERE id = :u"), {"u": uid}
        )
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401
    assert login(client, username).status_code == 401


# --- AC-02.3: throttling, lockout, no account disclosure ---------------------------------------


def test_failure_responses_do_not_reveal_whether_account_exists(
    client: FlaskClient, make_user: Any
) -> None:
    _, username = make_user()
    wrong = login(client, username, "Not-the-right-passphrase")
    unknown = login(client, "no-such-synthetic-user", "Not-the-right-passphrase")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json()["detail"] == unknown.get_json()["detail"]


def test_lockout_after_threshold(client: FlaskClient, make_user: Any, settings: Any) -> None:
    _, username = make_user()
    for _ in range(settings.throttle_max_failures):
        assert login(client, username, "Not-the-right-passphrase").status_code == 401
    # Locked: even the right password is refused, with the same message.
    r = login(client, username)
    assert r.status_code == 401
    assert r.get_json()["detail"].startswith("Sign-in failed")


def test_lockout_expires(
    app_engine: Engine, client: FlaskClient, make_user: Any, settings: Any
) -> None:
    _, username = make_user()
    for _ in range(settings.throttle_max_failures):
        login(client, username, "Not-the-right-passphrase")
    with app_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE auth_throttle SET locked_until = UTC_TIMESTAMP(6) - "
                "INTERVAL 1 SECOND, failures = 0"
            )
        )
    assert login(client, username).status_code == 200


def test_throttle_never_stores_attempted_username(app_engine: Engine, client: FlaskClient) -> None:
    login(client, "Typed-My-Passphrase-Here", "x")
    with app_engine.connect() as conn:
        raw = conn.execute(text("SELECT key_hash FROM auth_throttle")).scalars().all()
    assert all(b"Typed" not in k for k in raw)


def test_sign_in_attempts_are_audited(
    app_engine: Engine, client: FlaskClient, make_user: Any
) -> None:
    uid, username = make_user()
    login(client, username, "Not-the-right-passphrase")
    login(client, username)
    with app_engine.connect() as conn:
        actions = (
            conn.execute(
                text(
                    "SELECT action FROM audit_event WHERE entity_type = 'user_account' "
                    "AND entity_id = :u ORDER BY id"
                ),
                {"u": str(uid)},
            )
            .scalars()
            .all()
        )
        leaked = conn.execute(
            text(
                "SELECT COUNT(*) FROM audit_event WHERE CAST(new_values AS CHAR) LIKE :p "
                "OR CAST(previous_values AS CHAR) LIKE :p"
            ),
            {"p": f"%{PASSWORD}%"},
        ).scalar_one()
    assert actions == ["sign_in_failed", "sign_in"]
    assert leaked == 0


# --- CSRF, content types, headers ---------------------------------------------------------------


def test_state_change_requires_csrf_token(client: FlaskClient, make_user: Any) -> None:
    _, username = make_user()
    login(client, username)
    assert client.post("/api/v1/auth/logout", base_url=HTTPS).status_code == 403
    assert (
        client.post(
            "/api/v1/auth/logout", base_url=HTTPS, headers={"X-CSRF-Token": "forged"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/logout", base_url=HTTPS, headers={"X-CSRF-Token": csrf(client)}
        ).status_code
        == 204
    )
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401


def test_csrf_token_belongs_to_one_session(app: Any, make_user: Any) -> None:
    _, a = make_user()
    _, b = make_user()
    first, second = app.test_client(), app.test_client()
    login(first, a)
    login(second, b)
    other = csrf(second)
    assert (
        first.post(
            "/api/v1/auth/logout", base_url=HTTPS, headers={"X-CSRF-Token": other}
        ).status_code
        == 403
    )


def test_sign_in_accepts_json_only(client: FlaskClient) -> None:
    r = client.post("/api/v1/auth/login", base_url=HTTPS, data={"username": "x", "password": "y"})
    assert r.status_code == 415


def test_security_headers(client: FlaskClient) -> None:
    r = client.get("/api/v1/health", base_url=HTTPS)
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"
    for header in (
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Request-ID",
        "Referrer-Policy",
    ):
        assert header in r.headers
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert r.headers["Cache-Control"] == "no-store"


def test_must_change_password_limits_the_session(client: FlaskClient, make_user: Any) -> None:
    _, username = make_user(must_change=True)
    body = login(client, username).get_json()
    assert body["must_change_password"] is True
    assert client.get("/api/v1/openapi.json", base_url=HTTPS).status_code == 403
    r = client.post(
        "/api/v1/auth/password",
        base_url=HTTPS,
        headers={"X-CSRF-Token": csrf(client)},
        json={"current_password": PASSWORD, "new_password": "A-new-synthetic-passphrase-3"},
    )
    assert r.status_code == 200 and r.get_json()["must_change_password"] is False
    assert client.get("/api/v1/openapi.json", base_url=HTTPS).status_code == 200


def test_logs_contain_no_credentials(
    client: FlaskClient, make_user: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    _, username = make_user()
    login(client, username, "Not-the-right-passphrase")
    login(client, username)
    out = capsys.readouterr()
    logs = out.out + out.err
    assert "Not-the-right-passphrase" not in logs and PASSWORD not in logs
    assert '"route": "/api/v1/auth/login"' in logs
