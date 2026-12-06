"""Helpers for optimistic concurrency on editable rows (architecture §16: If-Match, 412)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Connection, text

from argos.errors import NotFound, VersionConflict


def lock_version(conn: Connection, table: str, row_id: int, expected: int | None) -> Any:
    """Lock the row and check its `row_version`; returns the row. `table` is a constant
    from the calling service, never user input."""
    row = conn.execute(
        text(f"SELECT * FROM {table} WHERE id = :id FOR UPDATE"),  # noqa: S608
        {"id": row_id},
    ).one_or_none()
    if row is None:
        raise NotFound(f"{table} {row_id} does not exist")
    if expected is not None and row.row_version != expected:
        raise VersionConflict()
    return row


def changed(row: Any, values: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The previous and new values of the fields that actually change."""
    previous = {k: getattr(row, k) for k, v in values.items() if getattr(row, k) != v}
    return previous, {k: values[k] for k in previous}
