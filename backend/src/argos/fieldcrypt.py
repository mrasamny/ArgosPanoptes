"""Application-level encryption of sensitive fields (architecture §17.3; ADR-012).

TOTP secrets and the OIDC client secret are encrypted with AES-256-GCM under a key from
the environment file, so a database copy or a leaked environment value alone is not
enough. Each ciphertext names its key id, so keys can be rotated: new values use the
first (current) key, and older keys stay readable while listed. The associated data binds
a ciphertext to its purpose (and, for TOTP, its user), so it cannot be moved elsewhere.

Format: version byte 1 ‖ 12-byte nonce ‖ ciphertext and tag. Text form: `key_id:base64url`.
"""

from __future__ import annotations

import base64
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_VERSION = b"\x01"


class FieldCryptError(ValueError):
    """A ciphertext cannot be decrypted: unknown key, wrong purpose or tampering."""


def encrypt(key: bytes, plaintext: bytes, purpose: str) -> bytes:
    nonce = secrets.token_bytes(12)
    return _VERSION + nonce + AESGCM(key).encrypt(nonce, plaintext, purpose.encode())


def decrypt(key: bytes, blob: bytes, purpose: str) -> bytes:
    if len(blob) < 1 + 12 + 16 or blob[:1] != _VERSION:
        raise FieldCryptError("not a field ciphertext")
    try:
        return AESGCM(key).decrypt(blob[1:13], blob[13:], purpose.encode())
    except InvalidTag as err:
        raise FieldCryptError("the ciphertext does not match its key or purpose") from err


def key_for(keys: dict[str, bytes], key_id: str) -> bytes:
    try:
        return keys[key_id]
    except KeyError as err:
        raise FieldCryptError(f"key {key_id!r} is not configured") from err


def encrypt_text(keys: dict[str, bytes], plaintext: str, purpose: str) -> str:
    key_id = next(iter(keys))
    blob = encrypt(keys[key_id], plaintext.encode(), purpose)
    return f"{key_id}:{base64.urlsafe_b64encode(blob).decode()}"


def decrypt_text(keys: dict[str, bytes], value: str, purpose: str) -> str:
    key_id, sep, encoded = value.strip().partition(":")
    if not sep:
        raise FieldCryptError("expected key_id:ciphertext")
    try:
        blob = base64.urlsafe_b64decode(encoded)
    except ValueError as err:
        raise FieldCryptError("the ciphertext is not base64url") from err
    return decrypt(key_for(keys, key_id), blob, purpose).decode()


def main() -> None:
    """`argos-encrypt-secret`: read a secret on standard input and print it encrypted under
    the current field key, for ARGOS_OIDC_CLIENT_SECRET_ENCRYPTED. The plaintext is never
    echoed or written anywhere."""
    import getpass
    import os
    import sys

    from argos.config import ConfigError, parse_field_keys

    try:
        keys = parse_field_keys(os.environ.get("ARGOS_FIELD_KEYS", ""))
    except ConfigError as err:
        sys.exit(str(err))
    secret = getpass.getpass("OIDC client secret: ") if sys.stdin.isatty() else sys.stdin.read()
    if not secret.strip():
        sys.exit("no secret given")
    print(encrypt_text(keys, secret.strip(), "oidc_client_secret"))
