"""Create a synthetic course with two CLOs and three sections for the end-to-end evidence and
mapping journeys, and print "username unit_a unit_b other_unit".

With --workflow (I-8), the course is also in a synthetic program's curriculum with that
program responsible for it, and a Director with manage scope over the program is created;
the output then ends with the Director's username.

With --findings (I-9), as --workflow, and the program also has a PLO to which CLO 1 is mapped,
and a period over the term, so the program report and its export have a result.

The instructor teaches sections 01 and 02 (units a and b); another synthetic instructor
teaches section 03, whose evidence the first must not reach (AC-03.1).

Usage (development stack only):
    python tools/e2e_section.py PASSWORD [--workflow | --findings]

Synthetic data only. Never run against staging or production.
"""

from __future__ import annotations

import os
import secrets
import sys
import uuid
from datetime import date

from sqlalchemy import create_engine, text

from argos.access import assignments
from argos.audit import service as audit
from argos.config import database_url
from argos.curriculum import courses, mappings, outcomes
from argos.curriculum.common import Context as CurriculumContext
from argos.identity import service as identity
from argos.identity.clock import utcnow
from argos.org import service as org
from argos.sections import service as sections
from argos.terms import service as terms


def main() -> None:
    if os.environ.get("ARGOS_ENV") not in {"development", "test"}:
        sys.exit("refusing to run outside development or test")
    password = sys.argv[1]
    findings = "--findings" in sys.argv[2:]
    workflow = findings or "--workflow" in sys.argv[2:]
    tag = secrets.token_hex(3).upper()
    engine = create_engine(database_url("app"))
    actor = audit.SYSTEM
    rid = str(uuid.uuid4())
    with engine.begin() as conn:
        users = []
        for role in ("Instructor", "Other Instructor", *(("Director",) if workflow else ())):
            username = f"e2e-inst-{secrets.token_hex(4)}"
            identity.create_local_user(
                conn,
                username=username,
                display_name=f"Synthetic E2E {role}",
                password=password,
                now=utcnow(),
                must_change=False,
            )
            uid = conn.execute(
                text("SELECT id FROM user_account WHERE username = :u"), {"u": username}
            ).scalar_one()
            users.append((username, int(uid)))
        octx = org.Context(actor, rid)
        college = org.create_unit(
            conn,
            octx,
            unit_type="college",
            code=f"E2E{tag}",
            name=f"E2E College {tag}",
            parent_id=None,
        )
        dept = org.create_unit(
            conn,
            octx,
            unit_type="department",
            code=f"E2D{tag}",
            name=f"E2E Dept {tag}",
            parent_id=college,
        )
        term = terms.create_term(
            conn,
            terms.Context(actor, rid),
            code=f"E{tag}",
            name=f"E2E Fall {tag}",
            term_type="fall",
            academic_year="2025-2026",
            start_date=date(2025, 8, 25),
            end_date=date(2025, 12, 12),
            sequence=secrets.randbelow(10**8) + 5 * 10**8,
            submission_deadline=None,
        )
        program = None
        if workflow:
            program = org.create_program(
                conn,
                octx,
                code=f"EP{tag}",
                name=f"E2E Program {tag}",
                level="undergraduate",
                owning_unit_id=dept,
            )
            assignments.add(
                conn,
                actor=actor,
                request_id=rid,
                now=utcnow(),
                user_id=users[2][1],
                role="director",
                access="manage",
                scope_type="program",
                program_id=program,
            )
    course = courses.create_course(
        engine,
        CurriculumContext(actor, rid),
        {
            "subject": f"E{tag}"[:10],
            "number": "201",
            "title": "Synthetic Data Structures",
            "credits": "3",
            "owning_unit_id": dept,
            "first_effective_term_id": term,
        },
        [courses.Inclusion(program, term, "required")] if program else [],
        program,
        is_administrator=True,
        may_manage_program=lambda _p: True,
    )
    clos = [
        outcomes.create_clo(
            engine,
            CurriculumContext(actor, rid),
            course,
            {"code": code, "description": f"Synthetic {code} for the end-to-end journeys."},
            term,
        )
        for code in ("CLO 1", "CLO 2")
    ]
    if findings and program is not None:
        plo = outcomes.create_plo(
            engine,
            CurriculumContext(actor, rid),
            program,
            {"code": "PLO 1", "title": "Synthetic PLO", "description": "Synthetic PLO for I-9."},
            term,
        )
        mappings.set_clo_mapping(
            engine,
            CurriculumContext(actor, rid),
            program_id=program,
            clo_id=clos[0],
            plo_id=plo,
            active=True,
            effective_from_term_id=term,
        )
        with engine.begin() as conn:
            terms.create_period(
                conn,
                terms.Context(actor, rid),
                code=f"P{tag}",
                name=f"E2E Fall {tag}",
                term_ids=[term],
            )
    units = []
    with engine.begin() as conn:
        sctx = sections.Context(actor, rid)
        for number, (_, uid) in (("01", users[0]), ("02", users[0]), ("03", users[1])):
            section_id = sections.create_section(
                conn,
                sctx,
                course_id=course,
                term_id=term,
                section_number=number,
                crn=None,
                canvas_section_id=None,
                instructor_ids=[uid],
            )
            units.append(sections.reporting_unit_of(conn, section_id=section_id))
    engine.dispose()
    print(users[0][0], *units, *((users[2][0],) if workflow else ()))


if __name__ == "__main__":
    main()
