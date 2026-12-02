"""Create a synthetic local user for the end-to-end tests and print its username.

Usage (development stack only): python tools/e2e_user.py PASSWORD [--must-change]
Synthetic data only. Never run against staging or production.
"""

from __future__ import annotations

import os
import secrets
import sys

from sqlalchemy import create_engine

from argos.config import database_url
from argos.identity import service as identity
from argos.identity.clock import utcnow


def main() -> None:
    if os.environ.get("ARGOS_ENV") not in {"development", "test"}:
        sys.exit("refusing to run outside development or test")
    password = sys.argv[1]
    username = f"e2e-{secrets.token_hex(4)}"
    engine = create_engine(database_url("app"))
    with engine.begin() as conn:
        identity.create_local_user(conn, username=username, display_name="Synthetic E2E User",
                                   password=password, now=utcnow(),
                                   must_change="--must-change" in sys.argv)
    engine.dispose()
    print(username)


if __name__ == "__main__":
    main()
