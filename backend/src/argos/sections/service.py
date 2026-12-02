"""Section position for authorization (ADR-008: scope resolved at access time).

Section management arrives in I-4. I-0 provides only the position lookup that the
policy decision function needs (AC-03.1, part).
"""

from __future__ import annotations

from sqlalchemy import Connection, text

from argos.access.model import ProgramPosition, SectionResource

_PROGRAM_UNITS = (
    "SELECT p.id AS program_id, p.owning_unit_id AS unit_id, o.parent_id AS college_id"
    " FROM program p JOIN org_unit o ON o.id = p.owning_unit_id"
)


def _position(row: object) -> ProgramPosition:
    units = {row.unit_id}  # type: ignore[attr-defined]
    if row.college_id is not None:  # type: ignore[attr-defined]
        units.add(row.college_id)  # type: ignore[attr-defined]
    return ProgramPosition(row.program_id, frozenset(units))  # type: ignore[attr-defined]


def position(conn: Connection, section_id: int) -> SectionResource | None:
    course = conn.execute(
        text(
            "SELECT s.id, s.course_id, c.responsible_program_id FROM section s"
            " JOIN course c ON c.id = s.course_id WHERE s.id = :s"
        ),
        {"s": section_id},
    ).one_or_none()
    if course is None:
        return None
    instructors = frozenset(
        conn.execute(
            text("SELECT user_id FROM section_instructor WHERE section_id = :s"),
            {"s": section_id},
        ).scalars()
    )
    programs = [
        _position(r)
        for r in conn.execute(
            text(
                _PROGRAM_UNITS + " JOIN program_course pc ON pc.program_id = p.id"
                " WHERE pc.course_id = :c ORDER BY p.id"
            ),
            {"c": course.course_id},
        ).all()
    ]
    responsible = next((p for p in programs if p.program_id == course.responsible_program_id), None)
    return SectionResource(
        section_id=course.id,
        course_id=course.course_id,
        instructor_ids=instructors,
        responsible_program=responsible,
        curriculum_programs=tuple(programs),
    )
