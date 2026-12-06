"""Shared fixtures. Database tests run against MySQL 8.4 (the development stack or CI).

The test database `argos_test` is rebuilt from empty by the real migrations at the
start of each run, which also tests "upgrade from empty" (database design §13).
Synthetic data only.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, text

from argos.config import database_url

TEST_DB = os.environ.get("ARGOS_TEST_DB_NAME", "argos_test")
BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _db_configured() -> bool:
    return bool(os.environ.get("ARGOS_DB_MIGRATE_PASSWORD")) and bool(
        os.environ.get("ARGOS_DB_APP_PASSWORD")
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if _db_configured():
        return
    skip = pytest.mark.skip(reason="database not configured (run `make dev-env db-up`)")
    for item in items:
        if "db" in item.keywords:
            item.add_marker(skip)


def rebuild_test_database() -> None:
    migrate = create_engine(database_url("migrate", TEST_DB))
    with migrate.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        tables = (
            conn.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema = :s"),
                {"s": TEST_DB},
            )
            .scalars()
            .all()
        )
        for table in tables:
            conn.execute(text(f"DROP TABLE `{table}`"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    migrate.dispose()
    cfg = Config(os.path.join(BACKEND, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND, "migrations"))
    cfg.attributes["url"] = database_url("migrate", TEST_DB)
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session")
def migrated() -> None:
    rebuild_test_database()


@pytest.fixture(scope="session")
def app_engine(migrated: None) -> Iterator[Engine]:
    engine = create_engine(
        database_url("app", TEST_DB), pool_reset_on_return="rollback", hide_parameters=True
    )
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def migrate_engine(migrated: None) -> Iterator[Engine]:
    engine = create_engine(database_url("migrate", TEST_DB))
    yield engine
    engine.dispose()


@pytest.fixture
def conn(app_engine: Engine) -> Iterator[Connection]:
    """A connection as the app account, inside a transaction that is rolled back."""
    with app_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()
