"""Reading role assignments at access time (database design §5.2)."""

from __future__ import annotations

from sqlalchemy import Connection, text

from argos.access.model import Principal, ProgramPosition, RoleGrant
from argos.access.scope import covers


def grants_for(conn: Connection, user_id: int) -> tuple[RoleGrant, ...]:
    rows = conn.execute(
        text(
            "SELECT role, access, scope_type, org_unit_id, program_id FROM role_assignment"
            " WHERE user_id = :u ORDER BY id"
        ),
        {"u": user_id},
    ).all()
    return tuple(RoleGrant(*row) for row in rows)


def managing_directors(conn: Connection, program: ProgramPosition) -> set[int]:
    """Active users holding a Director grant with manage scope over the program: directly,
    or through its department or college (BR-R15, D-076). Read at access time."""
    users = conn.execute(
        text(
            "SELECT DISTINCT r.user_id FROM role_assignment r"
            " JOIN user_account u ON u.id = r.user_id"
            " WHERE r.role = 'director' AND r.access = 'manage' AND u.status = 'active'"
        )
    ).scalars()
    found = set()
    for user_id in users:
        principal = Principal(int(user_id), "local", True, False, grants_for(conn, int(user_id)))
        if covers(principal, program, "director", "manage"):
            found.add(int(user_id))
    return found
