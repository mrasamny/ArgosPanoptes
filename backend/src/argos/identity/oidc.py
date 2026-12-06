"""OIDC sign-in, linking and the Administrator MFA claim check (architecture §12.2; ADR-007;
AC-02.5, AC-02.10 – AC-02.12; D-078, D-079).

The flow is the authorization code flow with PKCE (S256), `state` and `nonce`, and a
confidential client (client_secret_basic). Authlib supplies the PKCE and token
primitives and its companion library joserfc verifies the ID token: signature against
the provider's published keys, issuer, audience, expiry, issue time and nonce.

HTTP calls to the provider go through a `Transport`, so tests run the whole flow against
a test provider with its own signing key (plan §10.2b, AC-02.12).

**Linking (AC-02.5).** An identity is matched by (issuer, subject). An unlinked identity
is denied, unless email linking is enabled, its email is verified, and exactly one active
user has that email: it is then linked and audited. There is no self-registration
(AC-01.5).

**MFA claim (AC-02.12).** A user holding the Administrator role is accepted only if `amr`
contains `mfa` or `acr` is on the configured allow-list. Otherwise the sign-in is refused
and audited, whatever the provider's own configuration. There is no fallback.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Protocol

from authlib.common.security import generate_token
from authlib.oauth2.rfc7636 import create_s256_code_challenge
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet
from sqlalchemy import Connection, text

from argos.audit import service as audit
from argos.config import OidcSettings
from argos.identity import sessions

ALGORITHMS = ("RS256", "ES256", "PS256")
_DISCOVERY_TTL = 3600.0
_HTTP_TIMEOUT = 10


class OidcError(Exception):
    """The provider exchange or the ID token failed verification."""


class Transport(Protocol):
    def get_json(self, url: str) -> dict[str, Any]: ...

    def post_form(
        self, url: str, form: Mapping[str, str], auth: tuple[str, str]
    ) -> dict[str, Any]: ...


class UrllibTransport:
    """HTTPS to the provider with the standard library (no extra HTTP client dependency)."""

    def get_json(self, url: str) -> dict[str, Any]:
        _require_https(url)
        with urllib.request.urlopen(url, timeout=_HTTP_TIMEOUT) as response:  # noqa: S310
            return dict(json.load(response))

    def post_form(self, url: str, form: Mapping[str, str], auth: tuple[str, str]) -> dict[str, Any]:
        _require_https(url)
        import base64

        user = urllib.parse.quote(auth[0], safe="")
        password = urllib.parse.quote(auth[1], safe="")
        basic = base64.b64encode(f"{user}:{password}".encode()).decode()
        request = urllib.request.Request(  # noqa: S310
            url,
            data=urllib.parse.urlencode(form).encode(),
            headers={
                "Authorization": f"Basic {basic}",
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=_HTTP_TIMEOUT) as response:  # noqa: S310
                return dict(json.load(response))
        except urllib.error.HTTPError as err:
            raise OidcError(f"token endpoint returned {err.code}") from err


def _require_https(url: str) -> None:
    if urllib.parse.urlsplit(url).scheme != "https":
        raise OidcError("the provider must be reached over HTTPS")


@dataclass
class _Cache:
    metadata: dict[str, Any] = field(default_factory=dict)
    keys: dict[str, Any] = field(default_factory=dict)
    fetched_at: float = 0.0


_cache: dict[str, _Cache] = {}


def _provider(
    settings: OidcSettings, transport: Transport, refresh_keys: bool = False
) -> tuple[dict[str, Any], dict[str, Any]]:
    entry = _cache.setdefault(settings.issuer, _Cache())
    if not entry.metadata or time.monotonic() - entry.fetched_at > _DISCOVERY_TTL:
        url = settings.issuer.rstrip("/") + "/.well-known/openid-configuration"
        metadata = transport.get_json(url)
        if metadata.get("issuer") != settings.issuer:
            raise OidcError("the discovery document names a different issuer")
        entry.metadata, entry.keys, entry.fetched_at = metadata, {}, time.monotonic()
    if not entry.keys or refresh_keys:
        entry.keys = transport.get_json(entry.metadata["jwks_uri"])
    return entry.metadata, entry.keys


def _key_set(jwks: dict[str, Any]) -> KeySet:
    return KeySet.import_key_set(jwks)  # type: ignore[arg-type]


def clear_cache() -> None:
    _cache.clear()


@dataclass(frozen=True)
class Transaction:
    """What the callback needs to finish the flow. Kept in a signed, short-lived,
    HttpOnly cookie by the API layer; never in browser storage."""

    state: str
    nonce: str
    code_verifier: str


def begin(settings: OidcSettings, transport: Transport) -> tuple[str, Transaction]:
    metadata, _ = _provider(settings, transport)
    txn = Transaction(generate_token(32), generate_token(32), generate_token(64))
    query = urllib.parse.urlencode(
        {
            "response_type": "code",
            "client_id": settings.client_id,
            "redirect_uri": settings.redirect_uri,
            "scope": "openid email profile",
            "state": txn.state,
            "nonce": txn.nonce,
            "code_challenge": create_s256_code_challenge(txn.code_verifier),
            "code_challenge_method": "S256",
        }
    )
    return f"{metadata['authorization_endpoint']}?{query}", txn


@dataclass(frozen=True)
class Claims:
    issuer: str
    subject: str
    email: str | None
    email_verified: bool
    amr: tuple[str, ...]
    acr: str | None


def complete(
    settings: OidcSettings,
    transport: Transport,
    txn: Transaction,
    *,
    code: str,
    state: str,
    now: int | None = None,
) -> Claims:
    """Exchange the code and verify the ID token. Raises OidcError on any failure."""
    if not code or state != txn.state:
        raise OidcError("state mismatch")
    metadata, keys = _provider(settings, transport)
    tokens = transport.post_form(
        metadata["token_endpoint"],
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.redirect_uri,
            "code_verifier": txn.code_verifier,
        },
        (settings.client_id, settings.client_secret),
    )
    raw = tokens.get("id_token")
    if not isinstance(raw, str):
        raise OidcError("no ID token")
    try:
        try:
            token = jwt.decode(raw, _key_set(keys), algorithms=ALGORITHMS)
        except JoseError:
            # The provider may have rotated its keys: fetch them once more.
            _, keys = _provider(settings, transport, refresh_keys=True)
            token = jwt.decode(raw, _key_set(keys), algorithms=ALGORITHMS)
        jwt.JWTClaimsRegistry(
            now=now,
            leeway=60,
            iss={"essential": True, "value": settings.issuer},
            aud={"essential": True, "value": settings.client_id},
            sub={"essential": True},
            exp={"essential": True},
            iat={"essential": True},
            nonce={"essential": True, "value": txn.nonce},
        ).validate(token.claims)
    except (JoseError, ValueError) as err:
        raise OidcError(f"the ID token failed verification: {err}") from err
    claims = token.claims
    aud = claims.get("aud")
    if isinstance(aud, list) and len(aud) > 1 and claims.get("azp") != settings.client_id:
        raise OidcError("the ID token is for several audiences and not authorized for us")
    amr = claims.get("amr") or []
    email = claims.get("email")
    return Claims(
        issuer=str(claims["iss"]),
        subject=str(claims["sub"]),
        email=email.strip() if isinstance(email, str) and email.strip() else None,
        email_verified=claims.get("email_verified") is True,
        amr=tuple(str(v) for v in amr) if isinstance(amr, list) else (),
        acr=str(claims["acr"]) if claims.get("acr") is not None else None,
    )


def mfa_asserted(claims: Claims, settings: OidcSettings) -> bool:
    """D-078: `amr` contains `mfa`, or `acr` is on the explicit allow-list."""
    return "mfa" in claims.amr or (claims.acr is not None and claims.acr in settings.acr_allowlist)


# --- Sign-in ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OidcSignIn:
    ok: bool
    user_id: int | None = None
    session: sessions.NewSession | None = None
    refusal: str | None = None
    """The audited reason; never shown to the user, who sees one generic message."""


def _refuse(
    conn: Connection, reason: str, request_id: str, user_id: int | None = None
) -> OidcSignIn:
    audit.write(
        conn,
        actor=audit.ANONYMOUS,
        action="oidc_sign_in_refused",
        entity_type="user_account",
        entity_id=user_id if user_id is not None else "unknown",
        request_id=request_id,
        new={"reason": reason},
    )
    return OidcSignIn(ok=False, user_id=user_id, refusal=reason)


def _linked_user(conn: Connection, claims: Claims) -> int | None:
    value = conn.execute(
        text("SELECT user_id FROM oidc_identity WHERE issuer = :i AND subject = :s"),
        {"i": claims.issuer, "s": claims.subject},
    ).scalar()
    return None if value is None else int(value)


def sign_in(
    conn: Connection,
    claims: Claims,
    settings: OidcSettings,
    *,
    now: datetime,
    absolute_timeout: timedelta,
    idle_timeout: timedelta,
    request_id: str,
    secret: bytes,
) -> OidcSignIn:
    user_id = _linked_user(conn, claims)
    if user_id is None:
        if not settings.email_linking:
            return _refuse(conn, "identity not linked", request_id)
        if claims.email is None or not claims.email_verified:
            return _refuse(conn, "identity not linked; email missing or unverified", request_id)
        # The collation compares case-insensitively; exactly one active user must match.
        matches = (
            conn.execute(
                text("SELECT id FROM user_account WHERE email = :e AND status = 'active'"),
                {"e": claims.email},
            )
            .scalars()
            .all()
        )
        if len(matches) != 1:
            return _refuse(
                conn,
                "identity not linked; email matches no active user"
                if not matches
                else "identity not linked; email matches several users",
                request_id,
            )
        user_id = int(matches[0])
        conn.execute(
            text(
                "INSERT INTO oidc_identity (user_id, issuer, subject, link_method, linked_at,"
                " linked_by) VALUES (:u, :i, :s, 'verified_email', :now, NULL)"
            ),
            {"u": user_id, "i": claims.issuer, "s": claims.subject, "now": now},
        )
        audit.write(
            conn,
            actor=audit.SYSTEM,
            action="oidc_identity_linked",
            entity_type="user_account",
            entity_id=user_id,
            request_id=request_id,
            new={"issuer": claims.issuer, "subject": claims.subject, "method": "verified_email"},
        )

    row = conn.execute(
        text("SELECT status, oidc_login_enabled FROM user_account WHERE id = :u"),
        {"u": user_id},
    ).one()
    if row.status != "active":
        return _refuse(conn, "user deactivated", request_id, user_id)
    if not row.oidc_login_enabled:
        return _refuse(conn, "OIDC sign-in disabled for this user", request_id, user_id)
    is_admin = bool(
        conn.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM role_assignment WHERE user_id = :u"
                " AND role = 'administrator')"
            ),
            {"u": user_id},
        ).scalar()
    )
    mfa = mfa_asserted(claims, settings)
    if is_admin and not mfa:
        return _refuse(
            conn,
            "Administrator token does not assert a second factor (amr/acr)",
            request_id,
            user_id,
        )
    sessions.delete_expired(conn, now, idle_timeout)
    new = sessions.create(conn, user_id, "oidc", mfa, now, absolute_timeout, secret)
    audit.write(
        conn,
        actor=audit.Actor("user", user_id, "oidc"),
        action="sign_in",
        entity_type="user_account",
        entity_id=user_id,
        request_id=request_id,
        new={"mfa": mfa},
    )
    return OidcSignIn(ok=True, user_id=user_id, session=new)
