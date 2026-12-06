"""Administrator TOTP (AC-02.4; architecture §12.1; ADR-007).

A local sign-in by a user holding the Administrator role does not satisfy MFA. Until the
user proves a TOTP code, the session can only enrol or verify TOTP, read itself and sign
out. A verified code replaces the session with one that satisfies MFA.

- RFC 6238 codes (pyotp): six digits, 30-second steps, SHA-1 (what authenticator apps
  support), accepted one step either side for clock drift.
- The secret is encrypted with an application key (`fieldcrypt`), bound to the user.
- A step once used is refused afterwards (`last_used_step`), so a code cannot be replayed.
- Enrolment stays unverified until the first correct code; an unverified secret may be
  replaced by starting again, a verified one only by an Administrator reset.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import pyotp
from sqlalchemy import Connection, text

from argos import fieldcrypt

ISSUER = "Argos Program Assessment"
_WINDOW = 1


def _purpose(user_id: int) -> str:
    return f"totp:{user_id}"


@dataclass(frozen=True)
class TotpState:
    enrolled: bool
    """A secret exists."""
    verified: bool
    """The first code has been proved: enrolment is complete."""


def state(conn: Connection, user_id: int) -> TotpState:
    row = conn.execute(
        text("SELECT verified_at FROM totp_credential WHERE user_id = :u"), {"u": user_id}
    ).one_or_none()
    return TotpState(row is not None, row is not None and row.verified_at is not None)


@dataclass(frozen=True)
class Enrolment:
    secret: str
    """Base32, shown once for manual entry."""
    uri: str
    """otpauth:// URI for a QR code."""


class TotpError(ValueError):
    pass


def start_enrolment(
    conn: Connection, user_id: int, username: str, keys: dict[str, bytes]
) -> Enrolment:
    if state(conn, user_id).verified:
        raise TotpError("TOTP is already enrolled. An Administrator can reset it.")
    secret = pyotp.random_base32()
    key_id = next(iter(keys))
    blob = fieldcrypt.encrypt(keys[key_id], secret.encode(), _purpose(user_id))
    conn.execute(
        text(
            "INSERT INTO totp_credential (user_id, secret_ciphertext, key_id, verified_at,"
            " last_used_step) VALUES (:u, :c, :k, NULL, NULL)"
            " ON DUPLICATE KEY UPDATE secret_ciphertext = :c, key_id = :k,"
            " verified_at = NULL, last_used_step = NULL"
        ),
        {"u": user_id, "c": blob, "k": key_id},
    )
    uri = pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=ISSUER)
    return Enrolment(secret, uri)


def verify(
    conn: Connection, user_id: int, code: str, keys: dict[str, bytes], now: datetime
) -> bool:
    """True if `code` is valid for a step not used before; records the step. The first
    valid code completes enrolment."""
    row = conn.execute(
        text(
            "SELECT secret_ciphertext, key_id, verified_at, last_used_step"
            " FROM totp_credential WHERE user_id = :u FOR UPDATE"
        ),
        {"u": user_id},
    ).one_or_none()
    code = code.strip().replace(" ", "")
    if row is None or len(code) != 6 or not code.isdigit():
        return False
    secret = fieldcrypt.decrypt(
        fieldcrypt.key_for(keys, row.key_id), row.secret_ciphertext, _purpose(user_id)
    ).decode()
    totp = pyotp.TOTP(secret)
    current = totp.timecode(now.replace(tzinfo=UTC))
    for step in range(current - _WINDOW, current + _WINDOW + 1):
        if row.last_used_step is not None and step <= row.last_used_step:
            continue
        if pyotp.utils.strings_equal(totp.generate_otp(step), code):
            conn.execute(
                text(
                    "UPDATE totp_credential SET last_used_step = :s,"
                    " verified_at = COALESCE(verified_at, :now) WHERE user_id = :u"
                ),
                {"s": step, "now": now, "u": user_id},
            )
            return True
    return False


def reset(conn: Connection, user_id: int) -> bool:
    """Remove a user's TOTP, so they enrol again at their next sign-in."""
    return bool(
        conn.execute(
            text("DELETE FROM totp_credential WHERE user_id = :u"), {"u": user_id}
        ).rowcount
    )
