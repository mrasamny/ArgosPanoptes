"""Configuration from the environment (architecture §17.4, §17.2a).

Infrastructure settings come from the environment; methodology values are
versioned settings in the database. Plain HTTP and other development relaxations
are allowed only when ARGOS_ENV is "development" or "test".
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import timedelta
from urllib.parse import quote_plus

DEVELOPMENT_ENVS = {"development", "test"}


class ConfigError(RuntimeError):
    """The configuration is unsafe or incomplete; the application refuses to start."""


def _require(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise ConfigError(f"{name} is not set")
    return value


def database_url(account: str = "app", database: str | None = None) -> str:
    """SQLAlchemy URL for one of the three database accounts (database design §12.1)."""
    if account not in {"app", "migrate", "backup"}:
        raise ConfigError(f"unknown database account {account!r}")
    password = _require(f"ARGOS_DB_{account.upper()}_PASSWORD")
    host = os.environ.get("ARGOS_DB_HOST", "127.0.0.1")
    port = os.environ.get("ARGOS_DB_PORT", "3307")
    name = database or os.environ.get("ARGOS_DB_NAME", "argos")
    return f"mysql+pymysql://{account}:{quote_plus(password)}@{host}:{port}/{name}?charset=utf8mb4"


@dataclass(frozen=True)
class Settings:
    env: str
    database_url: str
    secret_key: bytes
    throttle_key: bytes
    secure_cookies: bool
    session_cookie_name: str
    idle_timeout: timedelta = timedelta(minutes=30)
    absolute_timeout: timedelta = timedelta(hours=12)
    # AC-02.3: throttling and temporary lockout.
    throttle_max_failures: int = 5
    throttle_window: timedelta = timedelta(minutes=15)
    throttle_lockout: timedelta = timedelta(minutes=15)
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def is_development(self) -> bool:
        return self.env in DEVELOPMENT_ENVS


def load_settings(database: str | None = None) -> Settings:
    env = os.environ.get("ARGOS_ENV", "production")
    if env not in DEVELOPMENT_ENVS | {"staging", "production"}:
        raise ConfigError(
            f"ARGOS_ENV must be development, test, staging or production, not {env!r}"
        )
    secret = _require("ARGOS_SECRET_KEY").encode()
    throttle = _require("ARGOS_THROTTLE_KEY").encode()
    if len(secret) < 32 or len(throttle) < 32:
        raise ConfigError("ARGOS_SECRET_KEY and ARGOS_THROTTLE_KEY need at least 32 characters")
    development = env in DEVELOPMENT_ENVS
    # Production and staging refuse insecure cookies (architecture §17.2a).
    insecure = os.environ.get("ARGOS_INSECURE_COOKIES", "") == "1"
    if insecure and not development:
        raise ConfigError("ARGOS_INSECURE_COOKIES is allowed only in development")
    return Settings(
        env=env,
        database_url=database_url("app", database),
        secret_key=secret,
        throttle_key=throttle,
        secure_cookies=not insecure,
        # The __Host- prefix requires Secure, Path=/ and no Domain: the cookie cannot be
        # set by a sibling host or a sub-path (architecture §12.1).
        session_cookie_name="argos_session" if insecure else "__Host-argos_session",
    )
