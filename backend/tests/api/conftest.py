"""API test fixtures: the real app against the migrated test database, over https://localhost
so Secure cookies behave as in production."""

from __future__ import annotations

import secrets
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC
from typing import Any

import pyotp
import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from argos.api import create_app
from argos.config import Settings
from argos.identity import service as identity
from argos.identity import totp
from argos.identity.clock import utcnow
from tests.conftest import TEST_DB

PASSWORD = "Synthetic-passphrase-for-tests-1"

FIELD_KEYS = {"test1": b"k" * 32}

BASE_SETTINGS = Settings(
    env="test",
    database_url="unused",
    secret_key=b"s" * 48,
    throttle_key=b"t" * 48,
    secure_cookies=True,
    session_cookie_name="__Host-argos_session",
    field_keys=FIELD_KEYS,
)


@pytest.fixture
def settings() -> Settings:
    return replace(BASE_SETTINGS, throttle_key=secrets.token_bytes(32))


@pytest.fixture
def app(app_engine: Engine, settings: Settings) -> Flask:
    return create_app(settings, engine=app_engine)


@pytest.fixture
def client(app: Flask) -> Iterator[FlaskClient]:
    with app.test_client() as c:
        c.environ_base["wsgi.url_scheme"] = "https"
        c.environ_base["REMOTE_ADDR"] = f"10.0.{secrets.randbelow(250)}.{secrets.randbelow(250)}"
        yield c


@pytest.fixture
def make_user(app_engine: Engine) -> Any:
    def make(password: str = PASSWORD, must_change: bool = False) -> tuple[int, str]:
        username = f"synthetic-{secrets.token_hex(4)}"
        with app_engine.begin() as conn:
            uid = identity.create_local_user(
                conn,
                username=username,
                display_name="Synthetic User",
                password=password,
                now=utcnow(),
                must_change=must_change,
            )
        return uid, username

    return make


def grant(
    engine: Engine,
    user_id: int,
    role: str,
    access: str = "manage",
    scope_type: str = "institution",
    org_unit_id: int | None = None,
    program_id: int | None = None,
) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO role_assignment (user_id, role, access, scope_type, org_unit_id,"
                " program_id, granted_at) VALUES (:u, :r, :a, :s, :o, :p, UTC_TIMESTAMP(6))"
            ),
            {
                "u": user_id,
                "r": role,
                "a": access,
                "s": scope_type,
                "o": org_unit_id,
                "p": program_id,
            },
        )


def enrol_totp(engine: Engine, user_id: int, username: str) -> str:
    """Enrol and verify TOTP directly; returns the secret, for generating codes."""
    with engine.begin() as conn:
        secret = totp.start_enrolment(conn, user_id, username, FIELD_KEYS).secret
        code = pyotp.TOTP(secret).now()
        assert totp.verify(conn, user_id, code, FIELD_KEYS, utcnow())
    return secret


def next_code(secret: str) -> str:
    """A code for the next step, so it is never the step just used (replay refusal)."""
    t = pyotp.TOTP(secret)
    return t.at(utcnow().replace(tzinfo=UTC), counter_offset=1)


def csrf(client: FlaskClient) -> dict[str, str]:
    body = client.get("/api/v1/auth/session", base_url="https://localhost").get_json()
    return {"X-CSRF-Token": body["csrf_token"]}


@pytest.fixture
def sign_in_as(app_engine: Engine, make_user: Any) -> Any:
    """Sign a client in as a new user with the given grants; Administrators prove TOTP.
    Returns (user id, CSRF headers)."""

    def sign_in(client: FlaskClient, *grants: dict[str, Any]) -> tuple[int, dict[str, str]]:
        uid, username = make_user()
        for g in grants:
            grant(app_engine, uid, **g)
        is_admin = any(g["role"] == "administrator" for g in grants)
        secret = enrol_totp(app_engine, uid, username) if is_admin else None
        assert login(client, username).status_code == 200
        headers = csrf(client)
        if secret is not None:
            r = client.post(
                "/api/v1/auth/totp",
                json={"code": next_code(secret)},
                headers=headers,
                base_url="https://localhost",
            )
            assert r.status_code == 200, r.get_json()
            headers = {"X-CSRF-Token": r.get_json()["csrf_token"]}
        return uid, headers

    return sign_in


ADMIN = {"role": "administrator"}
STAKEHOLDER = {"role": "stakeholder", "access": "read"}


def login(client: FlaskClient, username: str, password: str = PASSWORD) -> Any:
    return client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
        base_url="https://localhost",
    )


from tests.api.curriculum_world import world  # noqa: E402, F401  (shared fixture)
from tests.api.evidence_world import units  # noqa: E402, F401  (shared fixture)

__all__ = ["ADMIN", "PASSWORD", "STAKEHOLDER", "TEST_DB", "csrf", "grant", "login"]
