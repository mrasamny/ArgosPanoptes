"""Where programs and courses sit in the organization, resolved at access time
(ADR-008; architecture §13; AC-03.5)."""

from __future__ import annotations

from sqlalchemy import Connection, text

from argos.access.model import CourseResource, ProgramPosition

_PROGRAMS = (
    "SELECT p.id AS program_id, p.owning_unit_id AS unit_id, o.parent_id AS college_id"
    " FROM program p JOIN org_unit o ON o.id = p.owning_unit_id"
)

# A course is in a program's curriculum when the inclusion's latest version is active.
_ACTIVE_INCLUSION = (
    "(SELECT v.active FROM program_course_version v WHERE v.program_course_id = pc.id"
    " ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1) = 1"
)


def _position(row: object) -> ProgramPosition:
    units = {row.unit_id}  # type: ignore[attr-defined]
    if row.college_id is not None:  # type: ignore[attr-defined]
        units.add(row.college_id)  # type: ignore[attr-defined]
    return ProgramPosition(row.program_id, frozenset(units))  # type: ignore[attr-defined]


def program(conn: Connection, program_id: int) -> ProgramPosition | None:
    row = conn.execute(text(_PROGRAMS + " WHERE p.id = :p"), {"p": program_id}).one_or_none()
    return None if row is None else _position(row)


def course(conn: Connection, course_id: int) -> CourseResource | None:
    row = conn.execute(
        text(
            "SELECT c.id, c.owning_unit_id, o.parent_id, c.responsible_program_id FROM course c"
            " JOIN org_unit o ON o.id = c.owning_unit_id WHERE c.id = :c"
        ),
        {"c": course_id},
    ).one_or_none()
    if row is None:
        return None
    units = {row.owning_unit_id} | ({row.parent_id} if row.parent_id is not None else set())
    unit_programs = frozenset(
        conn.execute(
            text("SELECT id FROM program WHERE owning_unit_id = :u"), {"u": row.owning_unit_id}
        ).scalars()
    )
    curriculum = tuple(
        _position(r)
        for r in conn.execute(
            text(
                _PROGRAMS + " JOIN program_course pc ON pc.program_id = p.id"
                " WHERE pc.course_id = :c AND " + _ACTIVE_INCLUSION + " ORDER BY p.id"
            ),
            {"c": course_id},
        ).all()
    )
    responsible = None
    if row.responsible_program_id is not None:
        responsible = program(conn, int(row.responsible_program_id))
    return CourseResource(
        course_id=int(row.id),
        owning_units=frozenset(units),
        unit_program_ids=unit_programs,
        curriculum_programs=curriculum,
        responsible_program=responsible,
    )


def clo_course(conn: Connection, clo_id: int) -> CourseResource | None:
    course_id = conn.execute(
        text("SELECT course_id FROM clo WHERE id = :i"), {"i": clo_id}
    ).scalar_one_or_none()
    return None if course_id is None else course(conn, int(course_id))


def plo_program(conn: Connection, plo_id: int) -> ProgramPosition | None:
    program_id = conn.execute(
        text("SELECT program_id FROM plo WHERE id = :i"), {"i": plo_id}
    ).scalar_one_or_none()
    return None if program_id is None else program(conn, int(program_id))
