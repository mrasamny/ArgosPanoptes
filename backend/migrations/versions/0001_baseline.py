"""Baseline schema: every table, key, constraint and trigger of database design v1.0.

Revision ID: 0001
Revises:
"""

from __future__ import annotations

import os

from alembic import op

from migrations.schema_0001 import INSERT_ONLY_TABLES, LATE_CONSTRAINTS, TABLES
from migrations.triggers_0001 import TRIGGERS

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def app_account() -> str:
    """The account granted table privileges; empty disables grants (database design §12.1)."""
    return os.environ.get("ARGOS_DB_APP_ACCOUNT", "'app'@'%'")


def upgrade() -> None:
    for _name, ddl in TABLES:
        op.execute(ddl)
    for ddl in LATE_CONSTRAINTS:
        op.execute(ddl)
    for _name, _table, ddl in TRIGGERS:
        op.execute(ddl)
    op.execute("INSERT INTO revision_clock (id, last_revision_no) VALUES (1, 0)")

    account = app_account()
    if account:
        for name, _ddl in TABLES:
            privileges = (
                "SELECT, INSERT"
                if name in INSERT_ONLY_TABLES
                else ("SELECT, INSERT, UPDATE, DELETE")
            )
            op.execute(f"GRANT {privileges} ON {name} TO {account}")


def downgrade() -> None:
    raise NotImplementedError("Production migrations are forward-only (database design §13).")
