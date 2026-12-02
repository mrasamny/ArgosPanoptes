"""Reading role assignments at access time (database design §5.2)."""

from __future__ import annotations

from sqlalchemy import Connection, text

from argos.access.model import RoleGrant


def grants_for(conn: Connection, user_id: int) -> tuple[RoleGrant, ...]:
    rows = conn.execute(
        text(
            "SELECT role, access, scope_type, org_unit_id, program_id FROM role_assignment"
            " WHERE user_id = :u ORDER BY id"
        ),
        {"u": user_id},
    ).all()
    return tuple(RoleGrant(*row) for row in rows)
