"""Seed the operations drill (deploy/drill/run-drill.sh) with synthetic data, inside the
application image, against the drill's own production-like stack.

    python tools/drill_seed.py seed      one course with two sections: 330-01 keeps evidence for
                                         5 students, one score 7.3141 of 10 (the seeded value);
                                         499-01 is withheld (1 eligible student: no values ever
                                         reach the server, AC-15.1)
    python tools/drill_seed.py correct UNIT
                                         the correction showing 4 eligible students (BR-R08)
    python tools/drill_seed.py rows UNIT the unit's evidence rows (0 once purged)

Refuses to run unless ARGOS_DRILL=1 and ARGOS_ENV is not production. Synthetic data only.
"""

from __future__ import annotations

import os
import secrets
import sys
import uuid
from datetime import date

from argos.audit import service as audit
from argos.config import database_url, load_settings
from argos.curriculum import courses
from argos.curriculum.common import Context as CurriculumContext
from argos.evidence import payload as pl
from argos.evidence import service as evidence
from argos.identity import service as identity
from argos.identity.clock import utcnow
from argos.ops import protocol as ops_protocol
from argos.ops import purge
from argos.org import service as org
from argos.sections import service as sections
from argos.terms import service as terms
from sqlalchemy import create_engine, text

SEEDED = "7.3141"


def _guard() -> None:
    if (
        os.environ.get("ARGOS_DRILL") != "1"
        or os.environ.get("ARGOS_ENV") == "production"
    ):
        sys.exit(
            "refusing to run: the drill seeds synthetic data on a drill stack only"
        )


def seed() -> None:
    engine = create_engine(database_url("app"))
    actor, rid = audit.SYSTEM, str(uuid.uuid4())
    tag = secrets.token_hex(3).upper()
    with engine.begin() as conn:
        username = f"drill-{secrets.token_hex(4)}"
        identity.create_local_user(
            conn,
            username=username,
            display_name="Synthetic Drill Instructor",
            password=secrets.token_urlsafe(24),
            now=utcnow(),
            must_change=False,
        )
        teacher = int(
            conn.execute(
                text("SELECT id FROM user_account WHERE username = :u"), {"u": username}
            ).scalar_one()
        )
        octx = org.Context(actor, rid)
        college = org.create_unit(
            conn,
            octx,
            unit_type="college",
            code=f"DR{tag}",
            name=f"Drill College {tag}",
            parent_id=None,
        )
        dept = org.create_unit(
            conn,
            octx,
            unit_type="department",
            code=f"DD{tag}",
            name=f"Drill Dept {tag}",
            parent_id=college,
        )
        term = terms.create_term(
            conn,
            terms.Context(actor, rid),
            code=f"D{tag}",
            name=f"Drill Fall {tag}",
            term_type="fall",
            academic_year="2025-2026",
            start_date=date(2025, 8, 25),
            end_date=date(2025, 12, 12),
            sequence=secrets.randbelow(10**8) + 7 * 10**8,
            submission_deadline=None,
        )
    course = courses.create_course(
        engine,
        CurriculumContext(actor, rid),
        {
            "subject": f"D{tag}"[:10],
            "number": "330",
            "title": "Synthetic Drill Course",
            "credits": "3",
            "owning_unit_id": dept,
            "first_effective_term_id": term,
        },
        [],
        None,
        is_administrator=True,
        may_manage_program=lambda _p: True,
    )
    units = []
    with engine.begin() as conn:
        for number in ("01", "02"):
            section_id = sections.create_section(
                conn,
                sections.Context(actor, rid),
                course_id=course,
                term_id=term,
                section_number=number,
                crn=None,
                canvas_section_id=None,
                instructor_ids=[teacher],
            )
            units.append(int(sections.reporting_unit_of(conn, section_id=section_id)))
    ctx = evidence.Context(audit.Actor("user", teacher, "local"), rid)
    data = {
        "schema_version": 1,
        "file_format": "manual",
        "eligibility": {"basis": "declared", "count": 5},
        "instruments": [
            {
                "key": "Exam",
                "name": "Exam",
                "instrument_type": "exam",
                "assessment_date": None,
                "evidence_type": "direct",
                "group_graded": False,
                "components": [
                    {
                        "key": "Total",
                        "title": "Total",
                        "level": "total",
                        "component_type": "score",
                        "max_score": "10",
                        "min_score": "0",
                        "frequencies": [
                            {"score": s, "count": 1}
                            for s in ("8", "6", "10", "4", SEEDED)
                        ],
                        "exclusions": [],
                        "capped_count": 0,
                        "floored_count": 0,
                    }
                ],
            }
        ],
    }
    evidence.commit(engine, ctx, units[0], pl.build(data))
    evidence.withhold(engine, ctx, units[1], ["Capstone"])
    print(units[0], units[1], teacher)


def correct(unit: int) -> None:
    settings = load_settings()
    engine = create_engine(settings.database_url)
    protocol = ops_protocol.from_settings(settings.ops)
    with engine.connect() as conn:
        status = evidence.get_unit(conn, unit)
        teacher = conn.execute(
            text(
                "SELECT si.user_id FROM section_instructor si JOIN reporting_unit ru"
                " ON ru.section_id = si.section_id WHERE ru.id = :u LIMIT 1"
            ),
            {"u": unit},
        ).scalar_one()
    result = purge.request(
        engine,
        protocol,
        purge.Context(audit.Actor("user", int(teacher), "local"), str(uuid.uuid4())),
        unit,
        ["Exam"],
        status["label"],
    )
    print(result["state"])


def rows(unit: int) -> None:
    engine = create_engine(database_url("app"))
    with engine.connect() as conn:
        print(
            conn.execute(
                text(
                    "SELECT COUNT(*) FROM evidence_version WHERE reporting_unit_id = :u"
                ),
                {"u": unit},
            ).scalar_one()
        )


if __name__ == "__main__":
    _guard()
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "seed":
        seed()
    elif command == "correct":
        correct(int(sys.argv[2]))
    elif command == "rows":
        rows(int(sys.argv[2]))
    else:
        sys.exit(__doc__)
