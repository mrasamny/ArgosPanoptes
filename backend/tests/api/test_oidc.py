"""OIDC sign-in against a test provider (AC-02.5, AC-02.10 – AC-02.12; plan §10.2b).

The test provider has its own RSA signing key, publishes discovery and JWKS documents,
checks PKCE and client authentication at its token endpoint, and issues ID tokens with
whatever claims a test asks for. Synthetic identities only.
"""

from __future__ import annotations

import base64
import time
import urllib.parse
from collections.abc import Iterator, Mapping
from dataclasses import replace
from typing import Any

import pytest
from authlib.oauth2.rfc7636 import create_s256_code_challenge
from flask import Flask
from flask.testing import FlaskClient
from joserfc import jwt
from joserfc.jwk import RSAKey
from sqlalchemy import Engine, text

from argos.api import create_app
from argos.audit import service as audit
from argos.config import AUTHENTIK_DEFAULT_ACR, ConfigError, OidcSettings, Settings
from argos.identity import oidc
from tests.api.conftest import grant

HTTPS = "https://localhost"
ISSUER = "https://idp.test/application/o/argos/"
pytestmark = pytest.mark.db


class TestProvider:
    """A minimal OIDC provider for the code flow with PKCE."""

    __test__ = False

    def __init__(self) -> None:
        self.key = RSAKey.generate_key(2048, parameters={"kid": "test-1"}, private=True)
        self.pending: dict[str, dict[str, Any]] = {}
        self.client = ("argos", "synthetic-client-secret")

    def get_json(self, url: str) -> dict[str, Any]:
        if url == ISSUER + ".well-known/openid-configuration":
            return {
                "issuer": ISSUER,
                "authorization_endpoint": "https://idp.test/authorize",
                "token_endpoint": "https://idp.test/token",
                "jwks_uri": "https://idp.test/jwks",
            }
        if url == "https://idp.test/jwks":
            return {"keys": [self.key.as_dict(private=False)]}
        raise AssertionError(url)

    def authorize(self, location: str, claims: dict[str, Any], *, sign_with: Any = None) -> str:
        """The user signs in at the provider; returns the code for the callback."""
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(location).query))
        assert query["code_challenge_method"] == "S256"
        code = f"code-{len(self.pending)}-{time.monotonic_ns()}"
        now = int(time.time())
        payload = {
            "iss": ISSUER,
            "aud": "argos",
            "iat": now,
            "exp": now + 300,
            "nonce": query["nonce"],
            **claims,
        }
        self.pending[code] = {
            "challenge": query["code_challenge"],
            "token": jwt.encode({"alg": "RS256", "kid": "test-1"}, payload, sign_with or self.key),
        }
        return code

    def post_form(self, url: str, form: Mapping[str, str], auth: tuple[str, str]) -> dict[str, Any]:
        assert url == "https://idp.test/token"
        assert auth == self.client, "confidential client authentication"
        grant_ = self.pending.pop(form["code"])
        if create_s256_code_challenge(form["code_verifier"]) != grant_["challenge"]:
            raise oidc.OidcError("PKCE verification failed")
        return {"id_token": grant_["token"], "token_type": "Bearer"}


@pytest.fixture
def provider() -> TestProvider:
    oidc.clear_cache()
    return TestProvider()


def _oidc_settings(**kw: Any) -> OidcSettings:
    return OidcSettings(
        issuer=ISSUER,
        client_id="argos",
        client_secret="synthetic-client-secret",
        redirect_uri=f"{HTTPS}/api/v1/auth/oidc/callback",
        **kw,
    )


@pytest.fixture
def oidc_app(app_engine: Engine, settings: Settings, provider: TestProvider) -> Iterator[Flask]:
    app = create_app(replace(settings, oidc=_oidc_settings()), engine=app_engine)
    app.config["ARGOS_OIDC_TRANSPORT"] = provider
    yield app


def _client(app: Flask) -> FlaskClient:
    c = app.test_client()
    c.environ_base["wsgi.url_scheme"] = "https"
    return c


def sign_in(client: FlaskClient, provider: TestProvider, claims: dict[str, Any], **kw: Any) -> Any:
    start = client.get("/api/v1/auth/oidc/start", base_url=HTTPS)
    assert start.status_code == 302
    location = start.headers["Location"]
    assert location.startswith("https://idp.test/authorize?")
    code = provider.authorize(location, claims, **kw)
    state = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(location).query))["state"]
    return client.get(f"/api/v1/auth/oidc/callback?code={code}&state={state}", base_url=HTTPS)


def _signed_in(response: Any) -> bool:
    return response.status_code == 302 and response.headers["Location"] == "/"


def _link(engine: Engine, user_id: int, subject: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO oidc_identity (user_id, issuer, subject, link_method, linked_at)"
                " VALUES (:u, :i, :s, 'administrator', UTC_TIMESTAMP(6))"
            ),
            {"u": user_id, "i": ISSUER, "s": subject},
        )


def _new_user(engine: Engine, make_user: Any, email: str | None = None) -> int:
    uid, _ = make_user()
    if email:
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE user_account SET email = :e WHERE id = :u"), {"e": email, "u": uid}
            )
    return uid


def _refusals(engine: Engine, user_id: int | str) -> list[str]:
    with engine.connect() as conn:
        return [
            e.new_values["reason"]
            for e in audit.events_for(conn, "user_account", user_id)
            if e.action == "oidc_sign_in_refused"
        ]


def test_a_linked_identity_signs_in(
    oidc_app: Flask, provider: TestProvider, app_engine: Engine, make_user: Any
) -> None:
    uid = _new_user(app_engine, make_user)
    _link(app_engine, uid, f"sub-{uid}")
    client = _client(oidc_app)
    assert _signed_in(sign_in(client, provider, {"sub": f"sub-{uid}"}))
    session = client.get("/api/v1/auth/session", base_url=HTTPS).get_json()
    assert session["user"]["id"] == uid and session["auth_method"] == "oidc"


def test_ac_02_5_an_unlinked_identity_is_denied(
    oidc_app: Flask, provider: TestProvider, app_engine: Engine, make_user: Any
) -> None:
    uid = _new_user(app_engine, make_user, email=f"u{time.monotonic_ns()}@example.test")
    client = _client(oidc_app)
    r = sign_in(
        client, provider, {"sub": "nobody", "email": "x@example.test", "email_verified": True}
    )
    assert r.headers["Location"] == "/sign-in?oidc=failed"
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401
    assert _refusals(app_engine, uid) == []


def _linking_app(app_engine: Engine, settings: Settings, provider: TestProvider) -> Flask:
    app = create_app(replace(settings, oidc=_oidc_settings(email_linking=True)), engine=app_engine)
    app.config["ARGOS_OIDC_TRANSPORT"] = provider
    return app


def test_ac_02_5_a_verified_email_matching_one_active_user_is_linked_and_audited(
    app_engine: Engine, settings: Settings, provider: TestProvider, make_user: Any
) -> None:
    email = f"link{time.monotonic_ns()}@example.test"
    uid = _new_user(app_engine, make_user, email=email)
    client = _client(_linking_app(app_engine, settings, provider))
    assert _signed_in(
        sign_in(
            client, provider, {"sub": f"new-{uid}", "email": email.upper(), "email_verified": True}
        )
    )
    with app_engine.connect() as conn:
        link = conn.execute(
            text("SELECT user_id, link_method FROM oidc_identity WHERE subject = :s"),
            {"s": f"new-{uid}"},
        ).one()
        actions = [e.action for e in audit.events_for(conn, "user_account", uid)]
    assert (link.user_id, link.link_method) == (uid, "verified_email")
    assert "oidc_identity_linked" in actions


@pytest.mark.parametrize("case", ["two_users", "unverified", "no_match"])
def test_ac_02_5_ambiguous_or_unverified_email_is_denied(
    case: str, app_engine: Engine, settings: Settings, provider: TestProvider, make_user: Any
) -> None:
    email = f"{case}{time.monotonic_ns()}@example.test"
    if case != "no_match":
        _new_user(app_engine, make_user, email=email)
    if case == "two_users":
        _new_user(app_engine, make_user, email=email)
    client = _client(_linking_app(app_engine, settings, provider))
    r = sign_in(
        client,
        provider,
        {"sub": f"s-{email}", "email": email, "email_verified": case != "unverified"},
    )
    assert r.headers["Location"] == "/sign-in?oidc=failed"
    with app_engine.connect() as conn:
        assert (
            conn.execute(
                text("SELECT COUNT(*) FROM oidc_identity WHERE subject = :s"), {"s": f"s-{email}"}
            ).scalar()
            == 0
        )


def test_ac_02_10_oidc_disabled_for_one_user(
    oidc_app: Flask, provider: TestProvider, app_engine: Engine, make_user: Any
) -> None:
    uid = _new_user(app_engine, make_user)
    _link(app_engine, uid, f"sub-{uid}")
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE user_account SET oidc_login_enabled = FALSE WHERE id = :u"), {"u": uid}
        )
    r = sign_in(_client(oidc_app), provider, {"sub": f"sub-{uid}"})
    assert r.headers["Location"] == "/sign-in?oidc=failed"
    assert _refusals(app_engine, uid) == ["OIDC sign-in disabled for this user"]


def test_a_deactivated_user_is_refused_through_oidc(
    oidc_app: Flask, provider: TestProvider, app_engine: Engine, make_user: Any
) -> None:
    """AC-01.4: both sign-in methods are refused after deactivation."""
    uid = _new_user(app_engine, make_user)
    _link(app_engine, uid, f"sub-{uid}")
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE user_account SET status = 'deactivated' WHERE id = :u"), {"u": uid}
        )
    r = sign_in(_client(oidc_app), provider, {"sub": f"sub-{uid}"})
    assert r.headers["Location"] == "/sign-in?oidc=failed"


# --- AC-02.12: the Administrator MFA claim check -----------------------------------------------


@pytest.mark.parametrize(
    ("claims", "accepted"),
    [
        ({"amr": ["pwd"]}, False),
        ({}, False),
        ({"acr": AUTHENTIK_DEFAULT_ACR}, False),
        ({"amr": ["pwd", "mfa"]}, True),
    ],
)
def test_ac_02_12_admin_token_must_assert_a_second_factor(
    claims: dict[str, Any],
    accepted: bool,
    oidc_app: Flask,
    provider: TestProvider,
    app_engine: Engine,
    make_user: Any,
) -> None:
    uid = _new_user(app_engine, make_user)
    grant(app_engine, uid, "administrator")
    _link(app_engine, uid, f"sub-{uid}")
    client = _client(oidc_app)
    r = sign_in(client, provider, {"sub": f"sub-{uid}", **claims})
    assert _signed_in(r) is accepted
    if accepted:
        session = client.get("/api/v1/auth/session", base_url=HTTPS).get_json()
        assert session["mfa_satisfied"] is True and "admin" in session["navigation"]
        assert client.get("/api/v1/users", base_url=HTTPS).status_code == 200
    else:
        assert _refusals(app_engine, uid) == [
            "Administrator token does not assert a second factor (amr/acr)"
        ]


def test_ac_02_12_an_allow_listed_acr_is_accepted(
    app_engine: Engine, settings: Settings, provider: TestProvider, make_user: Any
) -> None:
    app = create_app(
        replace(settings, oidc=_oidc_settings(acr_allowlist=frozenset({"urn:test:mfa"}))),
        engine=app_engine,
    )
    app.config["ARGOS_OIDC_TRANSPORT"] = provider
    uid = _new_user(app_engine, make_user)
    grant(app_engine, uid, "administrator")
    _link(app_engine, uid, f"sub-{uid}")
    assert _signed_in(sign_in(_client(app), provider, {"sub": f"sub-{uid}", "acr": "urn:test:mfa"}))
    oidc.clear_cache()
    assert not _signed_in(
        sign_in(_client(app), provider, {"sub": f"sub-{uid}", "acr": "urn:test:other"})
    )


def test_ac_02_12_a_director_without_mfa_is_unaffected(
    oidc_app: Flask, provider: TestProvider, app_engine: Engine, make_user: Any
) -> None:
    uid = _new_user(app_engine, make_user)
    grant(app_engine, uid, "director")
    _link(app_engine, uid, f"sub-{uid}")
    assert _signed_in(sign_in(_client(oidc_app), provider, {"sub": f"sub-{uid}", "amr": ["pwd"]}))


def test_ac_02_12_authentik_default_acr_cannot_be_allow_listed() -> None:
    with pytest.raises(ConfigError, match="default acr"):
        _oidc_settings(acr_allowlist=frozenset({AUTHENTIK_DEFAULT_ACR}))


# --- ID token verification ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "tamper",
    ["wrong_key", "wrong_audience", "wrong_issuer", "expired", "state", "pkce"],
)
def test_a_token_failing_verification_is_refused(
    tamper: str, oidc_app: Flask, provider: TestProvider, app_engine: Engine, make_user: Any
) -> None:
    uid = _new_user(app_engine, make_user)
    _link(app_engine, uid, f"sub-{uid}")
    client = _client(oidc_app)
    claims: dict[str, Any] = {"sub": f"sub-{uid}"}
    kw: dict[str, Any] = {}
    if tamper == "wrong_key":
        kw["sign_with"] = RSAKey.generate_key(2048, parameters={"kid": "test-1"}, private=True)
    elif tamper == "wrong_audience":
        claims["aud"] = "someone-else"
    elif tamper == "wrong_issuer":
        claims["iss"] = "https://evil.test/"
    elif tamper == "expired":
        claims["exp"] = int(time.time()) - 3600
    start = client.get("/api/v1/auth/oidc/start", base_url=HTTPS)
    location = start.headers["Location"]
    code = provider.authorize(location, claims, **kw)
    state = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(location).query))["state"]
    if tamper == "state":
        state = "forged"
    if tamper == "pkce":
        provider.pending[code]["challenge"] = base64.urlsafe_b64encode(b"x" * 32).decode()
    r = client.get(f"/api/v1/auth/oidc/callback?code={code}&state={state}", base_url=HTTPS)
    assert r.headers["Location"] == "/sign-in?oidc=failed"
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401


def test_the_callback_without_the_transaction_cookie_is_refused(
    oidc_app: Flask, provider: TestProvider
) -> None:
    client = _client(oidc_app)
    r = client.get("/api/v1/auth/oidc/callback?code=x&state=y", base_url=HTTPS)
    assert r.headers["Location"] == "/sign-in?oidc=failed"
