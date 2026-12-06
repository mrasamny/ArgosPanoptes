"""Colleges, departments and programs (US-04; AC-04.1, AC-04.2, AC-04.4; database design
§5.3; UI design §10.5).

- A two-level tree: colleges, and departments placed under a college (a trigger also
  enforces this). A unit's type and a department's college are fixed once created:
  merging and reorganizing units are post-MVP (ORG-001; ORG-003 partial).
- A program has a unique code, a level and one owning unit, which is fixed for the same
  reason.
- Names and statuses are edited in place with the previous and new values audited.
  Finalized reports keep the name and state recorded at finalization (AC-04.2; I-8).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from argos.audit import service as audit
from argos.db.rows import changed, lock_version
from argos.errors import Duplicate, Invalid

UNIT_TYPES = ("college", "department")
LEVELS = ("undergraduate", "graduate")


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


def _code(value: str) -> str:
    code = value.strip()
    if not code or len(code) > 20:
        raise Invalid("A code is required, at most 20 characters.")
    return code


def _name(value: str) -> str:
    name = value.strip()
    if not name or len(name) > 200:
        raise Invalid("A name is required, at most 200 characters.")
    return name


def list_units(conn: Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            "SELECT id, unit_type, code, name, parent_id, status, row_version FROM org_unit"
            " ORDER BY unit_type = 'department', name, id"
        )
    ).all()
    return [dict(r._mapping) for r in rows]


def get_unit(conn: Connection, unit_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            "SELECT id, unit_type, code, name, parent_id, status, row_version FROM org_unit"
            " WHERE id = :i"
        ),
        {"i": unit_id},
    ).one_or_none()
    return None if row is None else dict(row._mapping)


def create_unit(
    conn: Connection,
    ctx: Context,
    *,
    unit_type: str,
    code: str,
    name: str,
    parent_id: int | None,
) -> int:
    if unit_type not in UNIT_TYPES:
        raise Invalid("A unit is a college or a department.")
    if unit_type == "college" and parent_id is not None:
        raise Invalid("A college has no parent.")
    if unit_type == "department":
        parent = get_unit(conn, parent_id) if parent_id is not None else None
        if parent is None or parent["unit_type"] != "college":
            raise Invalid("Place the department under a college (AC-04.4).")
    values = {"t": unit_type, "c": _code(code), "n": _name(name), "p": parent_id}
    try:
        result = conn.execute(
            text("INSERT INTO org_unit (unit_type, code, name, parent_id) VALUES (:t, :c, :n, :p)"),
            values,
        )
    except IntegrityError as err:
        raise Duplicate(f"The code {values['c']!r} is already in use.") from err
    unit_id = int(result.lastrowid)
    audit.write(
        conn,
        actor=ctx.actor,
        action="org_unit_created",
        entity_type="org_unit",
        entity_id=unit_id,
        request_id=ctx.request_id,
        new={
            "unit_type": unit_type,
            "code": values["c"],
            "name": values["n"],
            "parent_id": parent_id,
        },
    )
    return unit_id


def update_unit(
    conn: Connection, ctx: Context, unit_id: int, expected_version: int, values: dict[str, Any]
) -> None:
    row = lock_version(conn, "org_unit", unit_id, expected_version)
    clean: dict[str, Any] = {}
    if "code" in values:
        clean["code"] = _code(values["code"])
    if "name" in values:
        clean["name"] = _name(values["name"])
    if "status" in values:
        if values["status"] not in ("active", "inactive"):
            raise Invalid("A unit is active or inactive.")
        clean["status"] = values["status"]
    previous, new = changed(row, clean)
    if not new:
        return
    sets = ", ".join(f"{k} = :{k}" for k in new)
    try:
        conn.execute(
            text(
                f"UPDATE org_unit SET {sets}, row_version = row_version + 1"  # noqa: S608
                " WHERE id = :id"
            ),
            {**new, "id": unit_id},
        )
    except IntegrityError as err:
        raise Duplicate("That code is already in use.") from err
    audit.write(
        conn,
        actor=ctx.actor,
        action="org_unit_updated",
        entity_type="org_unit",
        entity_id=unit_id,
        request_id=ctx.request_id,
        previous=previous,
        new=new,
    )


_PROGRAM_COLUMNS = (
    "p.id, p.code, p.name, p.level, p.owning_unit_id, p.status, p.row_version,"
    " o.name AS owning_unit_name"
)


def list_programs(conn: Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            f"SELECT {_PROGRAM_COLUMNS} FROM program p"  # noqa: S608
            " JOIN org_unit o ON o.id = p.owning_unit_id ORDER BY p.name, p.id"
        )
    ).all()
    return [dict(r._mapping) for r in rows]


def get_program(conn: Connection, program_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            f"SELECT {_PROGRAM_COLUMNS} FROM program p"  # noqa: S608
            " JOIN org_unit o ON o.id = p.owning_unit_id WHERE p.id = :i"
        ),
        {"i": program_id},
    ).one_or_none()
    return None if row is None else dict(row._mapping)


def create_program(
    conn: Connection, ctx: Context, *, code: str, name: str, level: str, owning_unit_id: int
) -> int:
    """AC-04.1: a unique identifier, an owning unit and a level."""
    if level not in LEVELS:
        raise Invalid("The level is undergraduate or graduate.")
    if get_unit(conn, owning_unit_id) is None:
        raise Invalid("Choose the owning college or department.")
    values = {"c": _code(code), "n": _name(name), "l": level, "o": owning_unit_id}
    try:
        result = conn.execute(
            text("INSERT INTO program (code, name, level, owning_unit_id) VALUES (:c, :n, :l, :o)"),
            values,
        )
    except IntegrityError as err:
        raise Duplicate(f"The code {values['c']!r} is already in use.") from err
    program_id = int(result.lastrowid)
    audit.write(
        conn,
        actor=ctx.actor,
        action="program_created",
        entity_type="program",
        entity_id=program_id,
        request_id=ctx.request_id,
        new={
            "code": values["c"],
            "name": values["n"],
            "level": level,
            "owning_unit_id": owning_unit_id,
        },
    )
    return program_id


def update_program(
    conn: Connection,
    ctx: Context,
    program_id: int,
    expected_version: int,
    values: dict[str, Any],
) -> None:
    """Rename, change the level or code, discontinue or reactivate (audited; AC-04.2)."""
    row = lock_version(conn, "program", program_id, expected_version)
    clean: dict[str, Any] = {}
    if "code" in values:
        clean["code"] = _code(values["code"])
    if "name" in values:
        clean["name"] = _name(values["name"])
    if "level" in values:
        if values["level"] not in LEVELS:
            raise Invalid("The level is undergraduate or graduate.")
        clean["level"] = values["level"]
    if "status" in values:
        if values["status"] not in ("active", "discontinued"):
            raise Invalid("A program is active or discontinued.")
        clean["status"] = values["status"]
    previous, new = changed(row, clean)
    if not new:
        return
    sets = ", ".join(f"{k} = :{k}" for k in new)
    try:
        conn.execute(
            text(
                f"UPDATE program SET {sets}, row_version = row_version + 1"  # noqa: S608
                " WHERE id = :id"
            ),
            {**new, "id": program_id},
        )
    except IntegrityError as err:
        raise Duplicate("That code is already in use.") from err
    action = "program_updated"
    if new.get("status") == "discontinued":
        action = "program_discontinued"
    elif set(new) == {"name"}:
        action = "program_renamed"
    audit.write(
        conn,
        actor=ctx.actor,
        action=action,
        entity_type="program",
        entity_id=program_id,
        request_id=ctx.request_id,
        previous=previous,
        new=new,
    )


def program_position_units(conn: Connection, program_id: int) -> frozenset[int]:
    """The program's owning unit and the college above it, resolved now (AC-03.5)."""
    rows = conn.execute(
        text(
            "SELECT o.id, o.parent_id FROM program p JOIN org_unit o ON o.id = p.owning_unit_id"
            " WHERE p.id = :p"
        ),
        {"p": program_id},
    ).all()
    units: set[int] = set()
    for r in rows:
        units.add(r.id)
        if r.parent_id is not None:
            units.add(r.parent_id)
    return frozenset(units)
