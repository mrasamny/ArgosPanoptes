"""Revision clock (ADR-013; database design §6.3, §15)."""

from __future__ import annotations

import threading
import time

import pytest
from sqlalchemy import Engine, text

from argos.db.revision import current_revision, versioning

pytestmark = pytest.mark.db


def test_numbers_increase_and_are_recorded(app_engine: Engine) -> None:
    with versioning(app_engine, "test", None) as first:
        a = first.revision_no
    with versioning(app_engine, "test", None) as second:
        b = second.revision_no
    assert b == a + 1
    with app_engine.connect() as conn:
        assert current_revision(conn) >= b
        kinds = (
            conn.execute(
                text("SELECT kind FROM revision WHERE revision_no IN (:a, :b)"), {"a": a, "b": b}
            )
            .scalars()
            .all()
        )
    assert kinds == ["test", "test"]


def test_rolled_back_transaction_consumes_no_number(app_engine: Engine) -> None:
    with app_engine.connect() as conn:
        before = current_revision(conn)
    with pytest.raises(RuntimeError), versioning(app_engine, "test", None):
        raise RuntimeError("fails midway")
    with app_engine.connect() as conn:
        assert current_revision(conn) == before


def test_concurrent_transactions_commit_in_revision_order(app_engine: Engine) -> None:
    """The second transaction waits for the first; it then sees the first's committed rows
    (READ COMMITTED after the lock), so a later revision never misses an earlier one, and
    a finalization stamped with revision r can never include a change stamped later."""
    first_has_lock = threading.Event()
    release_first = threading.Event()
    result: dict[str, object] = {}

    def first() -> None:
        with versioning(app_engine, "first", None) as rev:
            result["first"] = rev.revision_no
            first_has_lock.set()
            release_first.wait(5)
            time.sleep(0.2)

    def second() -> None:
        first_has_lock.wait(5)
        started = time.monotonic()
        with versioning(app_engine, "second", None) as rev:
            result["second"] = rev.revision_no
            result["waited"] = time.monotonic() - started
            result["saw_first"] = rev.connection.execute(
                text("SELECT COUNT(*) FROM revision WHERE revision_no = :n"),
                {"n": result["first"]},
            ).scalar_one()

    t1 = threading.Thread(target=first)
    t2 = threading.Thread(target=second)
    t1.start()
    t2.start()
    first_has_lock.wait(5)
    time.sleep(0.2)
    release_first.set()
    t1.join(10)
    t2.join(10)
    assert result["second"] == result["first"] + 1  # type: ignore[operator]
    assert result["waited"] >= 0.2  # type: ignore[operator]
    assert result["saw_first"] == 1
