"""Alembic environment. Migrations run as the `migrate` account (database design §12.1)."""

from __future__ import annotations

from alembic import context
from sqlalchemy import create_engine

from argos.config import database_url

url = context.config.attributes.get("url") or database_url("migrate")


def run_migrations_online() -> None:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, transactional_ddl=False)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline SQL generation is not supported; run against MySQL 8.4.")
run_migrations_online()
