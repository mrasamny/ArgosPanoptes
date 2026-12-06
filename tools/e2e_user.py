"""Create a synthetic local user for the end-to-end tests and print its username.

Usage (development stack only):
    python tools/e2e_user.py PASSWORD [--must-change]
    python tools/e2e_user.py PASSWORD --admin    # prints "username totp-secret"

`--admin` grants the Administrator role and enrols a verified TOTP secret, so the test can
generate codes. Synthetic data only. Never run against staging or production.
"""

from __future__ import annotations

import os
import secrets
import sys

import pyotp
from sqlalchemy import create_engine, text

from argos.config import database_url, parse_field_keys
from argos.identity import service as identity
from argos.identity import totp
from argos.identity.clock import utcnow


def main() -> None:
    if os.environ.get("ARGOS_ENV") not in {"development", "test"}:
        sys.exit("refusing to run outside development or test")
    password = sys.argv[1]
    admin = "--admin" in sys.argv
    username = f"e2e-{'admin-' if admin else ''}{secrets.token_hex(4)}"
    engine = create_engine(database_url("app"))
    with engine.begin() as conn:
        user_id = identity.create_local_user(
            conn,
            username=username,
            display_name="Synthetic E2E Administrator" if admin else "Synthetic E2E User",
            password=password,
            now=utcnow(),
            must_change="--must-change" in sys.argv,
        )
        if admin:
            conn.execute(
                text(
                    "INSERT INTO role_assignment (user_id, role, access, scope_type, granted_at)"
                    " VALUES (:u, 'administrator', 'manage', 'institution', UTC_TIMESTAMP(6))"
                ),
                {"u": user_id},
            )
            keys = parse_field_keys(os.environ["ARGOS_FIELD_KEYS"])
            secret = totp.start_enrolment(conn, user_id, username, keys).secret
            assert totp.verify(conn, user_id, pyotp.TOTP(secret).now(), keys, utcnow())
    engine.dispose()
    print(f"{username} {secret}" if admin else username)


if __name__ == "__main__":
    main()
