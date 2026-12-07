"""Sections, section groups, instructor assignments and "assessment not required" (US-11;
AC-11.1 – AC-11.7, AC-01.2; database design §5.5; UI design §10.1, §8.1).

- A section belongs to one course and one term. Its number is a string, so "01" stays
  "01" (AC-11.1). Its course and term are fixed; its number, CRN and Canvas ID are edited
  in place and audited (AC-11.7).
- Every section and every section group is a **reporting unit** (DB-04), created with it,
  together with the unit's first assessment cycle, `not_started` (AC-27.1; the workflow
  itself is I-8).
- A group combines sections of the same course and term (AC-11.3); the database enforces
  this. Its instructors are its sections' instructors.
- "Assessment not required" takes a unit out of completion monitoring (AC-11.4). It is the
  unit's assessment status, set by this module as architecture §5.1 assigns it; the reason
  is unit-linked free text kept on the unit's own row (§7.3).
- Each section is bound to the CLO and mapping versions in effect at its term's sequence
  (AC-11.6): `bound_versions()` reads them; a finalized section reads them up to its
  finalization revision (I-8, ADR-013).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, Engine, bindparam, text
from sqlalchemy.exc import IntegrityError

from argos.access.model import ProgramPosition, SectionResource
from argos.audit import service as audit
from argos.curriculum.common import in_effect_sql, term_sequence
from argos.db.revision import current_revision
from argos.db.rows import changed, lock_version
from argos.errors import Duplicate, Forbidden, Invalid, NotFound

_PROGRAM_UNITS = (
    "SELECT p.id AS program_id, p.owning_unit_id AS unit_id, o.parent_id AS college_id"
    " FROM program p JOIN org_unit o ON o.id = p.owning_unit_id"
)

# The course is in the program's curriculum now: the inclusion's latest version is active.
_ACTIVE_INCLUSION = (
    "(SELECT v.active FROM program_course_version v WHERE v.program_course_id = pc.id"
    " ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1) = 1"
)


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


def _position(row: object) -> ProgramPosition:
    units = {row.unit_id}  # type: ignore[attr-defined]
    if row.college_id is not None:  # type: ignore[attr-defined]
        units.add(row.college_id)  # type: ignore[attr-defined]
    return ProgramPosition(row.program_id, frozenset(units))  # type: ignore[attr-defined]


def _course_position(
    conn: Connection, course_id: int
) -> tuple[ProgramPosition | None, tuple[ProgramPosition, ...]]:
    responsible_id = conn.execute(
        text("SELECT responsible_program_id FROM course WHERE id = :c"), {"c": course_id}
    ).scalar_one_or_none()
    responsible = None
    if responsible_id is not None:
        row = conn.execute(
            text(_PROGRAM_UNITS + " WHERE p.id = :p"), {"p": responsible_id}
        ).one_or_none()
        responsible = None if row is None else _position(row)
    programs = tuple(
        _position(r)
        for r in conn.execute(
            text(
                _PROGRAM_UNITS + " JOIN program_course pc ON pc.program_id = p.id"
                " WHERE pc.course_id = :c AND " + _ACTIVE_INCLUSION + " ORDER BY p.id"
            ),
            {"c": course_id},
        ).all()
    )
    return responsible, programs


def _assignee(conn: Connection, column: str, value: int) -> int | None:
    """The user the unit's current assessment cycle is reassigned to (AC-27.6), if any."""
    found = conn.execute(
        text(
            "SELECT ua.responsible_instructor_id FROM reporting_unit ru"  # noqa: S608
            " JOIN unit_assessment ua ON ua.reporting_unit_id = ru.id"
            f" WHERE ru.{column} = :v ORDER BY ua.cycle_no DESC LIMIT 1"
        ),
        {"v": value},
    ).scalar_one_or_none()
    return None if found is None else int(found)


def position(conn: Connection, section_id: int) -> SectionResource | None:
    """A section's position for the policy: its instructors, its course's responsible
    program and current curriculum programs (ADR-008: resolved at access time)."""
    row = conn.execute(
        text("SELECT id, course_id FROM section WHERE id = :s"), {"s": section_id}
    ).one_or_none()
    if row is None:
        return None
    instructors = frozenset(
        conn.execute(
            text("SELECT user_id FROM section_instructor WHERE section_id = :s"),
            {"s": section_id},
        ).scalars()
    )
    responsible, programs = _course_position(conn, int(row.course_id))
    return SectionResource(
        section_id=int(row.id),
        course_id=int(row.course_id),
        instructor_ids=instructors,
        responsible_program=responsible,
        curriculum_programs=programs,
        assignee_id=_assignee(conn, "section_id", section_id),
    )


def group_position(conn: Connection, group_id: int) -> SectionResource | None:
    """A section group's position: its instructors are its sections' instructors."""
    row = conn.execute(
        text("SELECT id, course_id FROM section_group WHERE id = :g"), {"g": group_id}
    ).one_or_none()
    if row is None:
        return None
    instructors = frozenset(
        conn.execute(
            text(
                "SELECT si.user_id FROM section_instructor si"
                " JOIN section s ON s.id = si.section_id"
                " WHERE s.section_group_id = :g"
            ),
            {"g": group_id},
        ).scalars()
    )
    responsible, programs = _course_position(conn, int(row.course_id))
    return SectionResource(
        section_id=0,
        course_id=int(row.course_id),
        instructor_ids=instructors,
        responsible_program=responsible,
        curriculum_programs=programs,
        assignee_id=_assignee(conn, "section_group_id", group_id),
    )


def unit_position(conn: Connection, reporting_unit_id: int) -> SectionResource | None:
    """A reporting unit's position: its section's, or its group's (DB-04). Evidence and the
    workspace belong to the unit (I-5)."""
    row = conn.execute(
        text("SELECT section_id, section_group_id FROM reporting_unit WHERE id = :u"),
        {"u": reporting_unit_id},
    ).one_or_none()
    if row is None:
        return None
    if row.section_id is not None:
        return position(conn, int(row.section_id))
    return group_position(conn, int(row.section_group_id))


def _audit(ctx: Context, conn: Connection, action: str, etype: str, eid: Any, **kw: Any) -> None:
    audit.write(
        conn,
        actor=ctx.actor,
        action=action,
        entity_type=etype,
        entity_id=eid,
        request_id=ctx.request_id,
        **kw,
    )


def _text(value: str | None, label: str, limit: int, *, required: bool = True) -> str | None:
    value = (value or "").strip()
    if not value:
        if required:
            raise Invalid(f"{label} is required.")
        return None
    if len(value) > limit:
        raise Invalid(f"{label} has at most {limit} characters.")
    return value


def _new_unit(conn: Connection, kind: str, unit_id: int, course_id: int, term_id: int) -> int:
    column = "section_id" if kind == "section" else "section_group_id"
    reporting_unit = int(
        conn.execute(
            text(
                f"INSERT INTO reporting_unit (unit_kind, {column}, course_id, term_id)"  # noqa: S608
                " VALUES (:k, :i, :c, :t)"
            ),
            {"k": kind, "i": unit_id, "c": course_id, "t": term_id},
        ).lastrowid
    )
    conn.execute(
        text(
            "INSERT INTO unit_assessment (reporting_unit_id, cycle_no, status)"
            " VALUES (:u, 1, 'not_started')"
        ),
        {"u": reporting_unit},
    )
    return reporting_unit


def _active_user(conn: Connection, user_id: int) -> None:
    status = conn.execute(
        text("SELECT status FROM user_account WHERE id = :u"), {"u": user_id}
    ).scalar_one_or_none()
    if status is None:
        raise Invalid("The instructor has no account.")
    if status != "active":
        raise Invalid("The instructor's account is deactivated.")


def _assign(conn: Connection, ctx: Context, section_id: int, user_id: int) -> None:
    _active_user(conn, user_id)
    try:
        conn.execute(
            text(
                "INSERT INTO section_instructor (section_id, user_id, assigned_at, assigned_by)"
                " VALUES (:s, :u, UTC_TIMESTAMP(6), :by)"
            ),
            {"s": section_id, "u": user_id, "by": ctx.actor.user_id},
        )
    except IntegrityError as err:
        raise Duplicate("The instructor is already assigned to this section.") from err
    _audit(ctx, conn, "instructor_assigned", "section", section_id, new={"user_id": user_id})


# --- Sections -----------------------------------------------------------------------------


def create_section(
    conn: Connection,
    ctx: Context,
    *,
    course_id: int,
    term_id: int,
    section_number: str,
    crn: str | None,
    canvas_section_id: str | None,
    instructor_ids: list[int],
) -> int:
    """AC-11.1, AC-11.7: a section of a course in a term or session, with its instructors."""
    number = _text(section_number, "A section number", 10)
    crn_ = _text(crn, "The CRN", 10, required=False)
    canvas = _text(canvas_section_id, "The Canvas section ID", 40, required=False)
    if conn.execute(text("SELECT id FROM course WHERE id = :c"), {"c": course_id}).first() is None:
        raise Invalid("The course does not exist.")
    if conn.execute(text("SELECT id FROM term WHERE id = :t"), {"t": term_id}).first() is None:
        raise Invalid("The term does not exist.")
    if len(set(instructor_ids)) != len(instructor_ids):
        raise Invalid("An instructor is listed more than once.")
    try:
        section_id = int(
            conn.execute(
                text(
                    "INSERT INTO section (course_id, term_id, section_number, crn,"
                    " canvas_section_id)"
                    " VALUES (:c, :t, :n, :crn, :cv)"
                ),
                {"c": course_id, "t": term_id, "n": number, "crn": crn_, "cv": canvas},
            ).lastrowid
        )
    except IntegrityError as err:
        message = str(err.orig)
        if "uq_section_crn" in message:
            raise Duplicate(f"Another section in this term has CRN {crn_}.") from err
        raise Duplicate(f"Section {number} of this course already exists in this term.") from err
    reporting_unit = _new_unit(conn, "section", section_id, course_id, term_id)
    _audit(
        ctx,
        conn,
        "section_created",
        "section",
        section_id,
        reporting_unit_id=reporting_unit,
        new={
            "course_id": course_id,
            "term_id": term_id,
            "section_number": number,
            "crn": crn_,
            "canvas_section_id": canvas,
        },
    )
    for user_id in instructor_ids:
        _assign(conn, ctx, section_id, user_id)
    return section_id


def update_section(
    conn: Connection, ctx: Context, section_id: int, expected_version: int, values: dict[str, Any]
) -> None:
    """AC-11.7: number, CRN and Canvas ID, edited in place and audited. Course and term
    are fixed: the reporting unit and its evidence belong to them."""
    row = lock_version(conn, "section", section_id, expected_version)
    clean: dict[str, Any] = {}
    if "section_number" in values:
        clean["section_number"] = _text(values["section_number"], "A section number", 10)
    if "crn" in values:
        clean["crn"] = _text(values["crn"], "The CRN", 10, required=False)
    if "canvas_section_id" in values:
        clean["canvas_section_id"] = _text(
            values["canvas_section_id"], "The Canvas section ID", 40, required=False
        )
    previous, new = changed(row, clean)
    if not new:
        return
    sets = ", ".join(f"{k} = :{k}" for k in new)
    try:
        conn.execute(
            text(f"UPDATE section SET {sets}, row_version = row_version + 1 WHERE id = :id"),  # noqa: S608
            {**new, "id": section_id},
        )
    except IntegrityError as err:
        raise Duplicate("That section number or CRN is already in use in this term.") from err
    _audit(ctx, conn, "section_updated", "section", section_id, previous=previous, new=new)


def assign_instructor(conn: Connection, ctx: Context, section_id: int, user_id: int) -> None:
    if (
        conn.execute(text("SELECT id FROM section WHERE id = :s"), {"s": section_id}).first()
        is None
    ):
        raise NotFound("The section does not exist.")
    _assign(conn, ctx, section_id, user_id)


def remove_instructor(conn: Connection, ctx: Context, section_id: int, user_id: int) -> None:
    removed = conn.execute(
        text("DELETE FROM section_instructor WHERE section_id = :s AND user_id = :u"),
        {"s": section_id, "u": user_id},
    ).rowcount
    if not removed:
        raise NotFound("The instructor is not assigned to this section.")
    _audit(ctx, conn, "instructor_removed", "section", section_id, previous={"user_id": user_id})


def _instructors(conn: Connection, section_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    out: dict[int, list[dict[str, Any]]] = {}
    if not section_ids:
        return out
    for r in conn.execute(
        text(
            "SELECT si.section_id, u.id, u.display_name, u.username FROM section_instructor si"
            " JOIN user_account u ON u.id = si.user_id WHERE si.section_id IN :ids"
            " ORDER BY u.display_name"
        ).bindparams(bindparam("ids", expanding=True)),
        {"ids": section_ids},
    ).all():
        out.setdefault(int(r.section_id), []).append(
            {"id": int(r.id), "display_name": r.display_name, "username": r.username}
        )
    return out


_SECTION_SELECT = (
    "SELECT s.id, s.course_id, co.subject, co.number AS course_number, co.title AS course_title,"
    " co.responsible_program_id IS NULL AS pending_assignment,"
    " s.term_id, t.code AS term_code, s.section_number, s.crn, s.canvas_section_id,"
    " s.section_group_id, g.label AS group_label, ru.id AS reporting_unit_id,"
    " ua.status, ua.status_reason, s.row_version AS version"
    " FROM section s JOIN course co ON co.id = s.course_id JOIN term t ON t.id = s.term_id"
    " LEFT JOIN section_group g ON g.id = s.section_group_id"
    " JOIN reporting_unit ru ON ru.section_id = s.id"
    " JOIN unit_assessment ua ON ua.reporting_unit_id = ru.id AND ua.cycle_no = ("
    "  SELECT MAX(x.cycle_no) FROM unit_assessment x WHERE x.reporting_unit_id = ru.id)"
)


def _section_items(conn: Connection, rows: Sequence[Any]) -> list[dict[str, Any]]:
    staff = _instructors(conn, [int(r.id) for r in rows])
    return [
        {
            **dict(r._mapping),
            "pending_assignment": bool(r.pending_assignment),
            "instructors": staff.get(int(r.id), []),
        }
        for r in rows
    ]


def list_sections(conn: Connection, term_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            _SECTION_SELECT
            + " WHERE s.term_id = :t ORDER BY co.subject, co.number, s.section_number"
        ),
        {"t": term_id},
    ).all()
    return _section_items(conn, rows)


def get_section(conn: Connection, section_id: int) -> dict[str, Any]:
    rows = conn.execute(text(_SECTION_SELECT + " WHERE s.id = :s"), {"s": section_id}).all()
    if not rows:
        raise NotFound("The section does not exist.")
    return _section_items(conn, rows)[0]


# --- Groups (AC-11.3) ---------------------------------------------------------------------


def create_group(
    conn: Connection,
    ctx: Context,
    *,
    label: str,
    canvas_course_id: str | None,
    section_ids: list[int],
) -> int:
    """Group sections of one course and term that share a combined Canvas shell. Each
    section joins at most one group; a section keeps any evidence of its own (MR-25)."""
    label_ = _text(label, "A label", 100)
    canvas = _text(canvas_course_id, "The Canvas course ID", 40, required=False)
    if len(section_ids) < 2 or len(set(section_ids)) != len(section_ids):
        raise Invalid("A group combines two or more different sections.")
    rows = conn.execute(
        text(
            "SELECT id, course_id, term_id, section_group_id FROM section WHERE id IN :ids"
            " FOR UPDATE"
        ).bindparams(bindparam("ids", expanding=True)),
        {"ids": section_ids},
    ).all()
    if len(rows) != len(section_ids):
        raise Invalid("A chosen section does not exist.")
    if len({(r.course_id, r.term_id) for r in rows}) != 1:
        raise Invalid("A group contains sections of one course and term only.")
    if any(r.section_group_id is not None for r in rows):
        raise Invalid("A section can belong to only one group.")
    course_id, term_id = int(rows[0].course_id), int(rows[0].term_id)
    group_id = int(
        conn.execute(
            text(
                "INSERT INTO section_group (course_id, term_id, label, canvas_course_id)"
                " VALUES (:c, :t, :l, :cv)"
            ),
            {"c": course_id, "t": term_id, "l": label_, "cv": canvas},
        ).lastrowid
    )
    conn.execute(
        text(
            "UPDATE section SET section_group_id = :g, row_version = row_version + 1"
            " WHERE id IN :ids"
        ).bindparams(bindparam("ids", expanding=True)),
        {"g": group_id, "ids": section_ids},
    )
    reporting_unit = _new_unit(conn, "group", group_id, course_id, term_id)
    _audit(
        ctx,
        conn,
        "section_group_created",
        "section_group",
        group_id,
        reporting_unit_id=reporting_unit,
        new={"label": label_, "canvas_course_id": canvas, "section_ids": sorted(section_ids)},
    )
    return group_id


def list_groups(conn: Connection, term_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            "SELECT g.id, g.course_id, co.subject, co.number AS course_number, g.term_id,"
            " g.label, g.canvas_course_id, ru.id AS reporting_unit_id, ua.status,"
            " ua.status_reason FROM section_group g JOIN course co ON co.id = g.course_id"
            " JOIN reporting_unit ru ON ru.section_group_id = g.id"
            " JOIN unit_assessment ua ON ua.reporting_unit_id = ru.id AND ua.cycle_no = ("
            "  SELECT MAX(x.cycle_no) FROM unit_assessment x WHERE x.reporting_unit_id = ru.id)"
            " WHERE g.term_id = :t ORDER BY co.subject, co.number, g.label"
        ),
        {"t": term_id},
    ).all()
    members: dict[int, list[dict[str, Any]]] = {}
    for m in conn.execute(
        text(
            "SELECT s.section_group_id, s.id, s.section_number FROM section s"
            " WHERE s.term_id = :t AND s.section_group_id IS NOT NULL ORDER BY s.section_number"
        ),
        {"t": term_id},
    ).all():
        members.setdefault(int(m.section_group_id), []).append(
            {"id": int(m.id), "section_number": m.section_number}
        )
    return [{**dict(r._mapping), "sections": members.get(int(r.id), [])} for r in rows]


# --- "Assessment not required" (AC-11.4) ---------------------------------------------------


def set_required(
    conn: Connection,
    ctx: Context,
    *,
    reporting_unit_id: int,
    required: bool,
    reason: str | None,
) -> str:
    """Mark a unit's assessment not required, which removes it from completion monitoring,
    or required again. Allowed while no assessment has been submitted or finalized."""
    row = conn.execute(
        text(
            "SELECT id, status FROM unit_assessment WHERE reporting_unit_id = :u"
            " ORDER BY cycle_no DESC LIMIT 1 FOR UPDATE"
        ),
        {"u": reporting_unit_id},
    ).one_or_none()
    if row is None:
        raise NotFound("The section does not exist.")
    if required:
        if row.status != "not_required":
            raise Invalid("The assessment is already required.")
        new_status, reason_ = "not_started", None
    else:
        if row.status not in ("not_started", "in_progress"):
            raise Invalid("Only an assessment not yet submitted can be marked not required.")
        reason_ = _text(reason, "A reason", 2000)
        new_status = "not_required"
    conn.execute(
        text(
            "UPDATE unit_assessment SET status = :st, status_reason = :r,"
            " row_version = row_version + 1 WHERE id = :i"
        ),
        {"st": new_status, "r": reason_, "i": row.id},
    )
    conn.execute(
        text(
            "INSERT INTO assessment_event (unit_assessment_id, event_kind, from_status, to_status,"
            " actor_id, occurred_at, comment) VALUES (:a, 'transition', :f, :t, :u,"
            " UTC_TIMESTAMP(6), :c)"
        ),
        {"a": row.id, "f": row.status, "t": new_status, "u": ctx.actor.user_id, "c": reason_},
    )
    # The reason stays on the unit's own rows (§7.3); the audit event carries none.
    _audit(
        ctx,
        conn,
        "assessment_required" if required else "assessment_not_required",
        "unit_assessment",
        int(row.id),
        reporting_unit_id=reporting_unit_id,
        previous={"status": row.status},
        new={"status": new_status},
    )
    return new_status


def reporting_unit_of(
    conn: Connection, *, section_id: int | None = None, group_id: int | None = None
) -> int:
    column, value = (
        ("section_id", section_id) if section_id is not None else ("section_group_id", group_id)
    )
    unit = conn.execute(
        text(f"SELECT id FROM reporting_unit WHERE {column} = :v"),  # noqa: S608
        {"v": value},
    ).scalar_one_or_none()
    if unit is None:
        raise NotFound("The section does not exist.")
    return int(unit)


# --- Progress (AC-11.5, I-4 part) ----------------------------------------------------------


def progress(conn: Connection, term_id: int) -> list[dict[str, Any]]:
    """Every reporting unit of the term with its assessment status, course and whether
    the course is pending assignment (AC-06.5). The caller filters by scope."""
    rows = conn.execute(
        text(
            "SELECT ru.id AS reporting_unit_id, ru.unit_kind, ru.course_id, co.subject,"
            " co.number AS course_number, co.responsible_program_id IS NULL AS pending_assignment,"
            " COALESCE(s.section_number, g.label) AS label, s.id AS section_id,"
            " g.id AS section_group_id, ua.status FROM reporting_unit ru"
            " JOIN course co ON co.id = ru.course_id"
            " LEFT JOIN section s ON s.id = ru.section_id"
            " LEFT JOIN section_group g ON g.id = ru.section_group_id"
            " JOIN unit_assessment ua ON ua.reporting_unit_id = ru.id AND ua.cycle_no = ("
            "  SELECT MAX(x.cycle_no) FROM unit_assessment x WHERE x.reporting_unit_id = ru.id)"
            " WHERE ru.term_id = :t ORDER BY co.subject, co.number, ru.unit_kind DESC, label"
        ),
        {"t": term_id},
    ).all()
    return [{**dict(r._mapping), "pending_assignment": bool(r.pending_assignment)} for r in rows]


# --- AC-11.6: the versions a section is bound to ---------------------------------------------


def bound_versions(
    conn: Connection, section_id: int, revision: int | None = None
) -> dict[str, Any]:
    """The course's CLO versions, and each curriculum program's CLO→PLO mapping versions,
    in effect at the section's term sequence (a session reads its term's). A mapping is
    listed only on an applicable path for that term: the mapping, its CLO and its PLO are
    in effect and active, and the program's curriculum includes the course then
    (architecture §8.1; REV-034 I4-001). A mapping awaiting confirmation is listed with that
    state; it does not count until confirmed (BR-R14). Preliminary reads use the current
    revision; a finalized section will use its own (I-8)."""
    section = conn.execute(
        text("SELECT course_id, term_id FROM section WHERE id = :s"), {"s": section_id}
    ).one_or_none()
    if section is None:
        raise NotFound("The section does not exist.")
    params = {
        "seq": term_sequence(conn, int(section.term_id)),
        "rev": current_revision(conn) if revision is None else revision,
        "course": section.course_id,
    }
    clos = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT c.id AS clo_id, v.id AS version_id, v.version_no, v.code, v.description,"  # noqa: S608
                " t.code AS effective_from_code FROM clo c JOIN clo_version v ON v.id = "
                + in_effect_sql("clo_version", "x", "c.id")
                + " JOIN term t ON t.id = v.effective_from_term_id"
                " WHERE c.course_id = :course AND v.status = 'active' ORDER BY v.code, c.id"
            ),
            params,
        ).all()
    ]
    mappings = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT m.clo_id, m.plo_id, p.code AS program_code, pv.code AS plo_code,"  # noqa: S608
                " v.version_no, v.confirmation FROM clo_plo_mapping m"
                " JOIN clo c ON c.id = m.clo_id JOIN program p ON p.id = m.program_id"
                " JOIN clo_plo_mapping_version v ON v.id = "
                + in_effect_sql("clo_plo_mapping_version", "x", "m.id")
                + " JOIN plo_version pv ON pv.id = "
                + in_effect_sql("plo_version", "y", "m.plo_id")
                + " JOIN clo_version cv ON cv.id = "
                + in_effect_sql("clo_version", "z", "m.clo_id")
                + " JOIN program_course pc ON pc.program_id = m.program_id"
                " AND pc.course_id = c.course_id"
                " JOIN program_course_version iv ON iv.id = "
                + in_effect_sql("program_course_version", "w", "pc.id")
                + " WHERE c.course_id = :course AND v.active = 1 AND cv.status = 'active'"
                " AND pv.status = 'active' AND iv.active = 1 ORDER BY p.code, pv.code"
            ),
            params,
        ).all()
    ]
    return {"clos": clos, "mappings": mappings}


# --- Bulk section import (AC-11.2, AC-11.9) -------------------------------------------------


@dataclass(frozen=True)
class RowResult:
    row: int
    created: bool
    section_id: int | None
    reason: str | None


def import_sections(
    engine: Engine,
    ctx: Context,
    rows: list[dict[str, Any]],
    *,
    may_manage_course: Callable[[int], bool],
) -> list[RowResult]:
    """AC-11.2: create the valid rows with their instructor assignments; report each invalid
    row with its reason; nothing is created for an invalid row, and no account is created.
    A row repeating another's course, term and section number is invalid, as is every row
    that repeats it. Audited with the counts (AC-11.9)."""

    def key(r: dict[str, Any]) -> tuple[str, str, str, str]:
        return (
            str(r.get("subject") or "").strip().upper(),
            str(r.get("number") or "").strip(),
            str(r.get("term") or "").strip(),
            str(r.get("section_number") or "").strip(),
        )

    counts = Counter(key(r) for r in rows)
    results: list[RowResult] = []
    for index, row in enumerate(rows, start=1):
        if all(key(row)) and counts[key(row)] > 1:
            results.append(RowResult(index, False, None, "The section repeats in the file."))
            continue
        try:
            with engine.begin() as conn:
                subject, number, term_code, section_number = key(row)
                for value, label in (
                    (subject, "course subject"),
                    (number, "course number"),
                    (term_code, "term"),
                    (section_number, "section number"),
                ):
                    if not value:
                        raise Invalid(f"The {label} is missing.")
                course = conn.execute(
                    text("SELECT id FROM course WHERE subject = :s AND number = :n"),
                    {"s": subject, "n": number},
                ).scalar_one_or_none()
                if course is None:
                    raise Invalid(f"Unknown course {subject} {number}.")
                term = conn.execute(
                    text("SELECT id FROM term WHERE code = :c"), {"c": term_code}
                ).scalar_one_or_none()
                if term is None:
                    raise Invalid(f"Unknown term {term_code}.")
                if not may_manage_course(int(course)):
                    raise Forbidden("The course is outside your scope.")
                instructors = []
                for username in row.get("instructors") or []:
                    uid = conn.execute(
                        text("SELECT id FROM user_account WHERE username = :u"),
                        {"u": str(username).strip()},
                    ).scalar_one_or_none()
                    if uid is None:
                        raise Invalid(f"The instructor {username!r} has no account.")
                    instructors.append(int(uid))
                section_id = create_section(
                    conn,
                    ctx,
                    course_id=int(course),
                    term_id=int(term),
                    section_number=section_number,
                    crn=row.get("crn"),
                    canvas_section_id=row.get("canvas_section_id"),
                    instructor_ids=instructors,
                )
            results.append(RowResult(index, True, section_id, None))
        except (Invalid, Duplicate, Forbidden) as err:
            results.append(RowResult(index, False, None, err.detail))
    created = sum(1 for r in results if r.created)
    with engine.begin() as conn:
        _audit(
            ctx,
            conn,
            "section_import",
            "section_import",
            ctx.request_id,
            new={"rows": len(rows), "created": created, "rejected": len(rows) - created},
        )
    return results
