"""The global revision clock (ADR-013; database design §6.3).

Every transaction that creates versions, evidence or declarations, or finalizes a unit,
runs inside `versioning()`. It:

1. runs at READ COMMITTED, so reads after the lock see everything committed before it;
2. locks the single clock row (SELECT ... FOR UPDATE) as its first statement;
3. increments it, inserts the `revision` row and hands the number to the caller, who
   stamps every row it writes;
4. holds the lock until commit, so revision numbers are committed in order.

A finalized unit uses only versions whose revision_no is at most its own, so a change
committed after a finalization can never appear in it.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import Connection, Engine, text


@dataclass(frozen=True)
class Revision:
    connection: Connection
    revision_no: int


@contextmanager
def versioning(engine: Engine, kind: str, actor_user_id: int | None) -> Iterator[Revision]:
    if not kind or len(kind) > 40:
        raise ValueError("kind must be 1 to 40 characters")
    with (
        engine.connect().execution_options(isolation_level="READ COMMITTED") as conn,
        conn.begin(),
    ):
        current = conn.execute(
            text("SELECT last_revision_no FROM revision_clock WHERE id = 1 FOR UPDATE")
        ).scalar_one()
        revision_no = int(current) + 1
        conn.execute(
            text("UPDATE revision_clock SET last_revision_no = :n WHERE id = 1"),
            {"n": revision_no},
        )
        conn.execute(
            text(
                "INSERT INTO revision (revision_no, recorded_at, actor_user_id, kind) "
                "VALUES (:n, UTC_TIMESTAMP(6), :actor, :kind)"
            ),
            {"n": revision_no, "actor": actor_user_id, "kind": kind},
        )
        yield Revision(conn, revision_no)


def current_revision(conn: Connection) -> int:
    """The latest committed revision number (preliminary results use it, §6.1)."""
    return int(
        conn.execute(text("SELECT last_revision_no FROM revision_clock WHERE id = 1")).scalar_one()
    )
