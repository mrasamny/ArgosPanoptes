"""Configuration from the environment (architecture §17.4, §17.2a).

Infrastructure settings come from the environment; methodology values are
versioned settings in the database. Plain HTTP and other development relaxations
are allowed only when ARGOS_ENV is "development" or "test".
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import timedelta
from urllib.parse import quote_plus

from argos.fieldcrypt import FieldCryptError, decrypt_text

DEVELOPMENT_ENVS = {"development", "test"}

# Authentik emits this `acr` for every login, with or without a second factor, so it can
# never prove MFA (architecture §12.2; D-078). The application refuses to start with it.
AUTHENTIK_DEFAULT_ACR = "goauthentik.io/providers/oauth2/default"

_KEY_ID = re.compile(r"[A-Za-z0-9_-]{1,32}")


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
class OidcSettings:
    """The OIDC client (architecture §12.2). Absent when OIDC is not configured."""

    issuer: str
    client_id: str
    client_secret: str
    redirect_uri: str
    acr_allowlist: frozenset[str] = frozenset()
    email_linking: bool = False
    """Link an unlinked identity to the one active user with its verified email (AC-02.5)."""

    def __post_init__(self) -> None:
        if AUTHENTIK_DEFAULT_ACR in self.acr_allowlist:
            raise ConfigError(
                "ARGOS_OIDC_ACR_ALLOWLIST contains Authentik's default acr, which is emitted"
                " for every login and cannot prove a second factor (D-078)"
            )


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
    field_keys: dict[str, bytes] = field(default_factory=dict)
    """Application keys for sensitive fields (ADR-012), by key id; the first is current."""
    local_login_enabled: bool = True
    """False disables local sign-in for everyone except the break-glass account (AC-02.7)."""
    oidc: OidcSettings | None = None
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def current_field_key_id(self) -> str:
        if not self.field_keys:
            raise ConfigError("ARGOS_FIELD_KEYS is not set")
        return next(iter(self.field_keys))

    @property
    def is_development(self) -> bool:
        return self.env in DEVELOPMENT_ENVS


def parse_field_keys(value: str) -> dict[str, bytes]:
    """`id:hex,id:hex`: each key is 32 bytes (AES-256-GCM); the first is current."""
    keys: dict[str, bytes] = {}
    for item in value.split(","):
        key_id, _, material = item.strip().partition(":")
        if not _KEY_ID.fullmatch(key_id) or key_id in keys:
            raise ConfigError("ARGOS_FIELD_KEYS: each key needs a distinct id of 1 – 32 characters")
        try:
            raw = bytes.fromhex(material)
        except ValueError as err:
            raise ConfigError(f"ARGOS_FIELD_KEYS: key {key_id} is not hexadecimal") from err
        if len(raw) != 32:
            raise ConfigError(f"ARGOS_FIELD_KEYS: key {key_id} must be 32 bytes (64 hex digits)")
        keys[key_id] = raw
    return keys


def _flag(name: str, default: bool) -> bool:
    value = os.environ.get(name, "").strip().lower()
    if not value:
        return default
    if value in {"1", "true", "enabled", "yes"}:
        return True
    if value in {"0", "false", "disabled", "no"}:
        return False
    raise ConfigError(f"{name} must be enabled or disabled, not {value!r}")


def _decrypt_secret(field_keys: dict[str, bytes]) -> str:
    try:
        return decrypt_text(
            field_keys, _require("ARGOS_OIDC_CLIENT_SECRET_ENCRYPTED"), "oidc_client_secret"
        )
    except FieldCryptError as err:
        raise ConfigError(f"ARGOS_OIDC_CLIENT_SECRET_ENCRYPTED: {err}") from err


def _oidc_settings(field_keys: dict[str, bytes]) -> OidcSettings | None:
    issuer = os.environ.get("ARGOS_OIDC_ISSUER", "")
    if not issuer:
        return None
    # The client secret is stored encrypted under a field key (architecture §17.3).
    return OidcSettings(
        issuer=issuer,
        client_id=_require("ARGOS_OIDC_CLIENT_ID"),
        client_secret=_decrypt_secret(field_keys),
        redirect_uri=_require("ARGOS_OIDC_REDIRECT_URI"),
        acr_allowlist=frozenset(
            v.strip()
            for v in os.environ.get("ARGOS_OIDC_ACR_ALLOWLIST", "").split(",")
            if v.strip()
        ),
        email_linking=_flag("ARGOS_OIDC_EMAIL_LINKING", False),
    )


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
    field_keys = parse_field_keys(_require("ARGOS_FIELD_KEYS"))
    return Settings(
        env=env,
        database_url=database_url("app", database),
        secret_key=secret,
        throttle_key=throttle,
        field_keys=field_keys,
        local_login_enabled=_flag("ARGOS_LOCAL_LOGIN", True),
        oidc=_oidc_settings(field_keys),
        secure_cookies=not insecure,
        # The __Host- prefix requires Secure, Path=/ and no Domain: the cookie cannot be
        # set by a sibling host or a sub-path (architecture §12.1).
        session_cookie_name="argos_session" if insecure else "__Host-argos_session",
    )
