"""Create the break-glass Administrator (database design §13; AC-02.7).

Run once at deployment by the operator: `argos-break-glass`. The password is read from
the terminal, never from arguments or the environment, so no credential is in shell
history, the repository or a migration. At most one break-glass account can exist (a
unique key in the schema).

The account can sign in locally; Administrator rights apply only after TOTP enrolment,
which arrives in I-2 (AC-02.4).
"""

from __future__ import annotations

import getpass
import sys

from sqlalchemy import Connection, create_engine, text

from argos.audit import service as audit
from argos.config import database_url
from argos.identity import service as identity
from argos.identity.clock import utcnow
from argos.identity.passwords import PasswordRejected


def create_break_glass(conn: Connection, username: str, display_name: str, password: str) -> int:
    if conn.execute(text("SELECT COUNT(*) FROM user_account WHERE is_break_glass")).scalar():
        raise RuntimeError("A break-glass Administrator already exists.")
    now = utcnow()
    user_id = identity.create_local_user(
        conn,
        username=username,
        display_name=display_name,
        password=password,
        now=now,
        is_break_glass=True,
    )
    conn.execute(
        text(
            "INSERT INTO role_assignment (user_id, role, access, scope_type, granted_at)"
            " VALUES (:u, 'administrator', 'manage', 'institution', :now)"
        ),
        {"u": user_id, "now": now},
    )
    audit.write(
        conn,
        actor=audit.SYSTEM,
        action="break_glass_created",
        entity_type="user_account",
        entity_id=user_id,
        new={"username": username, "role": "administrator"},
    )
    return user_id


def main() -> None:
    username = input("Break-glass username: ").strip()
    display_name = input("Display name: ").strip() or username
    password = getpass.getpass("Password (12 or more characters): ")
    if getpass.getpass("Repeat the password: ") != password:
        sys.exit("The passwords do not match.")
    engine = create_engine(database_url("app"))
    try:
        with engine.begin() as conn:
            user_id = create_break_glass(conn, username, display_name, password)
    except (PasswordRejected, RuntimeError) as err:
        sys.exit(str(err))
    finally:
        engine.dispose()
    print(f"Created break-glass Administrator {username!r} (id {user_id}).")


if __name__ == "__main__":
    main()
