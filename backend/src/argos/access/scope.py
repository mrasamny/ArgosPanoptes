"""Scope matching (architecture §7 notation; USR-003, D-034, AC-03.5)."""

from __future__ import annotations

from argos.access.model import Access, CourseResource, Principal, ProgramPosition, Role


def covers(
    principal: Principal, program: ProgramPosition, role: Role, access: Access = "manage"
) -> bool:
    """True if the principal holds `role` with `access` (manage implies read) over the
    program: institution-wide, the program itself, or a unit above it. Because the
    program's units are resolved at access time, a program added to a department later is
    covered at once (AC-03.5)."""
    for grant in principal.grants:
        if grant.role != role:
            continue
        if access == "manage" and grant.access != "manage":
            continue
        if grant.scope_type == "institution":
            return True
        if grant.scope_type == "program" and grant.program_id == program.program_id:
            return True
        if grant.scope_type == "org_unit" and grant.org_unit_id in program.unit_ids:
            return True
    return False


def covers_owning_unit(
    principal: Principal, course: CourseResource, role: Role, access: Access = "manage"
) -> bool:
    """True if the principal holds `role` with `access` over the course's owning unit
    (architecture §7 "U"; D-120): institution-wide, or the unit or its college. A grant for
    one program covers only courses its unit owns that are in that program's curriculum;
    it never reaches the unit's other courses (REV-032 I3-001)."""
    for grant in principal.grants:
        if grant.role != role:
            continue
        if access == "manage" and grant.access != "manage":
            continue
        if grant.scope_type == "institution":
            return True
        if grant.scope_type == "org_unit" and grant.org_unit_id in course.owning_units:
            return True
        if (
            grant.scope_type == "program"
            and grant.program_id in course.unit_program_ids
            and any(p.program_id == grant.program_id for p in course.curriculum_programs)
        ):
            return True
    return False
