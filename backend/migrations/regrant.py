"""Re-apply the application account's table privileges after a restore (architecture §17.4).

A logical dump holds the tables, not the accounts' grants, so a database restored onto a
rebuilt server needs the grants of migration 0001 again: SELECT and INSERT only on the
insert-only tables (the audit trail, AC-34.2), SELECT, INSERT, UPDATE and DELETE elsewhere.

Usage (the migrate container, with the migrate account):  python -m migrations.regrant
"""

from __future__ import annotations

import os

from sqlalchemy import create_engine, text

from argos.config import database_url
from migrations.schema_0001 import INSERT_ONLY_TABLES, TABLES


def main() -> None:
    account = os.environ.get("ARGOS_DB_APP_ACCOUNT", "'app'@'%'")
    engine = create_engine(database_url("migrate"))
    with engine.begin() as conn:
        for name, _ddl in TABLES:
            privileges = (
                "SELECT, INSERT" if name in INSERT_ONLY_TABLES else "SELECT, INSERT, UPDATE, DELETE"
            )
            conn.execute(text(f"GRANT {privileges} ON {name} TO {account}"))
    print(f"granted the application account's privileges on {len(TABLES)} tables")


if __name__ == "__main__":
    main()
