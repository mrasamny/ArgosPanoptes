"""Statements signed by staging (architecture §9.1; D-100): **receipts** and **restore heads**.

- A **receipt** states the highest sequence number and record-file hash staging holds and has
  checked (a complete, unaltered chain of files), and the time; optionally the last backup
  staging pulled. It does not claim that payloads decrypt.
- A **restore head** is the same claim, signed at the moment staging delivers its ledger for a
  restore. The restore gate accepts it only if it was signed after the restore marker.

Both are Ed25519 signatures over canonical JSON, by staging's private key. Production holds
only staging's public key.
"""

from __future__ import annotations

import base64
import binascii
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from argos.ledger.records import Head, LedgerError, canonical

Kind = Literal["receipt", "restore_head"]
MAX_STATEMENT_BYTES = 4096


class StatementError(LedgerError):
    """A statement is malformed, or its signature does not verify."""


@dataclass(frozen=True)
class Statement:
    kind: Kind
    seq: int
    sha256: str
    signed_at: datetime
    last_backup: str | None = None
    """The newest dump file staging holds (receipts only), for system status."""

    @property
    def head(self) -> Head:
        return Head(self.seq, self.sha256)

    def fields(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "last_backup": self.last_backup,
            "seq": self.seq,
            "sha256": self.sha256,
            "signed_at": self.signed_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        }


def generate_key() -> tuple[bytes, bytes]:
    """(private PEM, public PEM) for staging's signing key."""
    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return private, public


def load_private(pem: bytes) -> Ed25519PrivateKey:
    key = serialization.load_pem_private_key(pem, password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise StatementError("staging's signing key must be an Ed25519 key")
    return key


def load_public(pem: bytes) -> Ed25519PublicKey:
    key = serialization.load_pem_public_key(pem)
    if not isinstance(key, Ed25519PublicKey):
        raise StatementError("staging's public key must be an Ed25519 key")
    return key


def sign(statement: Statement, key: Ed25519PrivateKey) -> bytes:
    body = canonical(statement.fields())
    signature = base64.b64encode(key.sign(body)).decode()
    return canonical({"signature": signature, "statement": statement.fields()}) + b"\n"


def verify(raw: bytes, key: Ed25519PublicKey, kind: Kind) -> Statement:
    """The statement, if its signature verifies with staging's public key and it is of the
    expected kind; StatementError otherwise."""
    if len(raw) > MAX_STATEMENT_BYTES:
        raise StatementError("the statement is too large")
    try:
        outer = json.loads(raw)
        fields = outer["statement"]
        signature = base64.b64decode(outer["signature"], validate=True)
    except (ValueError, KeyError, TypeError, binascii.Error) as err:
        raise StatementError("the statement is malformed") from err
    if not isinstance(fields, dict):
        raise StatementError("the statement is malformed")
    try:
        key.verify(signature, canonical(fields))
    except InvalidSignature as err:
        raise StatementError("the signature does not verify with staging's key") from err
    try:
        found = Statement(
            kind=fields["kind"],
            seq=int(fields["seq"]),
            sha256=str(fields["sha256"]),
            signed_at=datetime.strptime(fields["signed_at"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(
                tzinfo=UTC
            ),
            last_backup=fields.get("last_backup"),
        )
    except (KeyError, ValueError, TypeError) as err:
        raise StatementError("the statement is malformed") from err
    if found.kind != kind:
        raise StatementError(f"expected a {kind}, not a {found.kind}")
    return found
