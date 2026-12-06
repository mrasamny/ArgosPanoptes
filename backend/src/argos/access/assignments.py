"""Role assignments (database design §5.2; AC-01.1, AC-01.6, AC-03.5).

Rules, also enforced by the schema's CHECK constraints:
- an Administrator assignment is institution-wide with manage access;
- a stakeholder assignment is read-only;
- a Director assignment is manage or read over the institution, an organizational unit
  (college or department) or a program.

A change applies to the user's next request, because roles are read at access time, and
is audited with its values (AC-01.6).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from argos.audit import service as audit
from argos.errors import Duplicate, Invalid, NotFound

ROLES = ("administrator", "director", "stakeholder")
ACCESS = ("manage", "read")
SCOPES = ("institution", "org_unit", "program")


def list_for_user(conn: Connection, user_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            "SELECT r.id, r.role, r.access, r.scope_type, r.org_unit_id, r.program_id,"
            " r.granted_at, COALESCE(o.name, p.name) AS scope_name,"
            " COALESCE(o.code, p.code) AS scope_code"
            " FROM role_assignment r LEFT JOIN org_unit o ON o.id = r.org_unit_id"
            " LEFT JOIN program p ON p.id = r.program_id WHERE r.user_id = :u ORDER BY r.id"
        ),
        {"u": user_id},
    ).all()
    return [dict(r._mapping) for r in rows]


def summaries(conn: Connection, user_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    out: dict[int, list[dict[str, Any]]] = {u: [] for u in user_ids}
    for user_id in user_ids:
        out[user_id] = list_for_user(conn, user_id)
    return out


def _validate(
    conn: Connection,
    role: str,
    access: str,
    scope_type: str,
    org_unit_id: int | None,
    program_id: int | None,
) -> None:
    if role not in ROLES or access not in ACCESS or scope_type not in SCOPES:
        raise Invalid("Unknown role, access or scope.")
    if role == "administrator" and (scope_type != "institution" or access != "manage"):
        raise Invalid("An Administrator assignment is institution-wide with manage access.")
    if role == "stakeholder" and access != "read":
        raise Invalid("A stakeholder assignment is read-only.")
    if scope_type == "institution" and (org_unit_id is not None or program_id is not None):
        raise Invalid("An institution-wide assignment names no unit or program.")
    if scope_type == "org_unit":
        if org_unit_id is None or program_id is not None:
            raise Invalid("Choose the college or department.")
        if not conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM org_unit WHERE id = :i)"), {"i": org_unit_id}
        ).scalar():
            raise Invalid("That college or department does not exist.")
    if scope_type == "program":
        if program_id is None or org_unit_id is not None:
            raise Invalid("Choose the program.")
        if not conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM program WHERE id = :i)"), {"i": program_id}
        ).scalar():
            raise Invalid("That program does not exist.")


def add(
    conn: Connection,
    *,
    actor: audit.Actor,
    request_id: str,
    now: Any,
    user_id: int,
    role: str,
    access: str,
    scope_type: str,
    org_unit_id: int | None = None,
    program_id: int | None = None,
) -> int:
    if not conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM user_account WHERE id = :u)"), {"u": user_id}
    ).scalar():
        raise NotFound(f"user {user_id} does not exist")
    _validate(conn, role, access, scope_type, org_unit_id, program_id)
    try:
        result = conn.execute(
            text(
                "INSERT INTO role_assignment (user_id, role, access, scope_type, org_unit_id,"
                " program_id, granted_at, granted_by) VALUES (:u, :r, :a, :s, :o, :p, :now, :by)"
            ),
            {
                "u": user_id,
                "r": role,
                "a": access,
                "s": scope_type,
                "o": org_unit_id,
                "p": program_id,
                "now": now,
                "by": actor.user_id,
            },
        )
    except IntegrityError as err:
        raise Duplicate("The user already holds this role over this scope.") from err
    assignment_id = int(result.lastrowid)
    audit.write(
        conn,
        actor=actor,
        action="role_assigned",
        entity_type="user_account",
        entity_id=user_id,
        request_id=request_id,
        new={
            "assignment_id": assignment_id,
            "role": role,
            "access": access,
            "scope_type": scope_type,
            "org_unit_id": org_unit_id,
            "program_id": program_id,
        },
    )
    return assignment_id


def remove(
    conn: Connection, *, actor: audit.Actor, request_id: str, user_id: int, assignment_id: int
) -> None:
    row = conn.execute(
        text(
            "SELECT role, access, scope_type, org_unit_id, program_id FROM role_assignment"
            " WHERE id = :id AND user_id = :u FOR UPDATE"
        ),
        {"id": assignment_id, "u": user_id},
    ).one_or_none()
    if row is None:
        raise NotFound("That role assignment does not exist for this user.")
    if row.role == "administrator" and actor.user_id == user_id:
        raise Invalid("You cannot remove your own Administrator role.")
    conn.execute(text("DELETE FROM role_assignment WHERE id = :id"), {"id": assignment_id})
    audit.write(
        conn,
        actor=actor,
        action="role_removed",
        entity_type="user_account",
        entity_id=user_id,
        request_id=request_id,
        previous={"assignment_id": assignment_id, **dict(row._mapping)},
    )
