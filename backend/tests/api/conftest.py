"""API test fixtures: the real app against the migrated test database, over https://localhost
so Secure cookies behave as in production."""

from __future__ import annotations

import secrets
from collections.abc import Iterator
from dataclasses import replace
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine

from argos.api import create_app
from argos.config import Settings
from argos.identity import service as identity
from argos.identity.clock import utcnow
from tests.conftest import TEST_DB

PASSWORD = "Synthetic-passphrase-for-tests-1"

BASE_SETTINGS = Settings(
    env="test",
    database_url="unused",
    secret_key=b"s" * 48,
    throttle_key=b"t" * 48,
    secure_cookies=True,
    session_cookie_name="__Host-argos_session",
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


def login(client: FlaskClient, username: str, password: str = PASSWORD) -> Any:
    return client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
        base_url="https://localhost",
    )


__all__ = ["PASSWORD", "TEST_DB", "login"]
