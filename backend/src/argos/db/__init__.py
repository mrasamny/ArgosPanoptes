"""Database engine and transactions (SQLAlchemy 2, PyMySQL)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Connection, Engine, create_engine, event, text


def make_engine(url: str) -> Engine:
    engine = create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=3600,
        # Every connection returned to the pool is rolled back (database design §6.2).
        pool_reset_on_return="rollback",
        # Statement parameters never appear in exception messages, so an error during an
        # evidence write cannot put a score into a log or error report (AC-13.7).
        hide_parameters=True,
    )

    @event.listens_for(engine, "connect")
    def _session_settings(dbapi_connection, _record):  # type: ignore[no-untyped-def]
        with dbapi_connection.cursor() as cursor:
            cursor.execute("SET time_zone = '+00:00'")

    return engine


@contextmanager
def transaction(engine: Engine) -> Iterator[Connection]:
    """One transaction; commits on success, rolls back on any error."""
    with engine.begin() as connection:
        yield connection


def utc_now_sql() -> str:
    return "UTC_TIMESTAMP(6)"


def ping(engine: Engine) -> bool:
    with engine.connect() as connection:
        return connection.execute(text("SELECT 1")).scalar() == 1
