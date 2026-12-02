"""Local password policy and hashing (AC-02.1, AC-02.2, AC-02.8; NFR-SEC-007).

- At least 12 characters; no composition rules (AC-02.1).
- Refused if on the offline common or breached list (AC-02.2). The list is bundled; no
  external service is called and nothing leaves the server.
- Hashed with Argon2id (memory-hard, salted).
"""

from __future__ import annotations

import hashlib
from functools import cache
from importlib import resources

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

MIN_LENGTH = 12
MAX_LENGTH = 256  # long passphrases are welcome; the bound only limits hashing cost

# argon2-cffi defaults to Argon2id with RFC 9106 low-memory parameters (64 MiB, t=3, p=4).
_hasher = PasswordHasher()


class PasswordRejected(ValueError):
    """A new password does not meet the policy; the message is shown to the user."""


@cache
def _common_list() -> bytes:
    data = resources.files("argos.identity").joinpath("data/common_password_sha256_64.bin")
    blob = data.read_bytes()
    if len(blob) % 8:
        raise RuntimeError("the common-password list is corrupt")
    return blob


def is_common(password: str) -> bool:
    """Binary search of sorted 8-byte SHA-256 prefixes of lower-cased passwords."""
    blob = _common_list()
    target = hashlib.sha256(password.lower().encode()).digest()[:8]
    lo, hi = 0, len(blob) // 8
    while lo < hi:
        mid = (lo + hi) // 2
        entry = blob[mid * 8 : mid * 8 + 8]
        if entry < target:
            lo = mid + 1
        elif entry > target:
            hi = mid
        else:
            return True
    return False


def check_policy(password: str) -> None:
    if len(password) < MIN_LENGTH:
        raise PasswordRejected(f"Use at least {MIN_LENGTH} characters.")
    if len(password) > MAX_LENGTH:
        raise PasswordRejected(f"Use at most {MAX_LENGTH} characters.")
    if is_common(password):
        raise PasswordRejected(
            "This password appears in lists of common or breached passwords. Choose another."
        )


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(encoded: str, password: str) -> bool:
    try:
        return _hasher.verify(encoded, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(encoded: str) -> bool:
    return _hasher.check_needs_rehash(encoded)


# Verified against when the username is unknown, so the response time does not reveal
# whether an account exists (AC-02.3).
DUMMY_HASH = _hasher.hash("argos-dummy-password-never-valid")
