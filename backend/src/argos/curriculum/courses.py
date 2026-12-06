"""Courses, curriculum inclusions and the responsible program (US-06; AC-06.1 – AC-06.6,
AC-11.8, AC-11.9; database design §5.4; UI design §9.4, §10.3).

- A course is stored once (subject + number) with the CRS-001 attributes only (AC-06.4).
  Its owning unit is fixed once created, as a program's is (I-2 report §5, item 9).
- A course is included in a program's curriculum through `program_course`; the
  inclusion's effect over time is a series of versions (active or ended, required or
  elective), each effective from a term (AC-06.1, AC-06.2).
- The responsible program is set only by an Administrator, must be a program whose
  curriculum currently includes the course, and its inclusion cannot be ended while it is
  responsible (AC-06.1, AC-06.6). Without one the course is *pending assignment* (AC-06.5).
- A bulk import applies each row atomically and is audited with its counts (AC-11.8,
  AC-11.9).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import IntegrityError

from argos.curriculum.common import (
    Context,
    effective_term,
    latest,
    next_version_no,
    required_text,
    write_audit,
)
from argos.db.revision import versioning
from argos.db.rows import changed, lock_version
from argos.errors import Duplicate, Forbidden, Invalid, NotFound

REQUIREMENTS = ("required", "elective")
STATUSES = ("active", "inactive")

# The inclusion's latest version is active: the course is in the curriculum now.
_ACTIVE_NOW = (
    "(SELECT v.active FROM program_course_version v WHERE v.program_course_id = pc.id"
    " ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1) = 1"
)


@dataclass(frozen=True)
class Inclusion:
    program_id: int
    effective_from_term_id: int
    requirement: str


def _credits(value: Any) -> Decimal:
    if isinstance(value, float | bool):
        raise Invalid("Send credits as a decimal string.")
    try:
        credits = Decimal(str(value).strip())
    except InvalidOperation as err:
        raise Invalid("Credits must be a number.") from err
    if not credits.is_finite() or credits < 0 or credits >= 100:
        raise Invalid("Credits must be between 0 and 99.99.")
    if credits.as_tuple().exponent < -2:  # type: ignore[operator]
        raise Invalid("Credits have at most two decimal places.")
    return credits


def _subject(value: str) -> str:
    return required_text(value, "A subject", 10).upper()


def _number(value: str) -> str:
    return required_text(value, "A course number", 10)


# --- Reading ------------------------------------------------------------------------------


def list_courses(conn: Connection) -> list[dict[str, Any]]:
    """Every course with its current curriculum programs and responsible program."""
    rows = conn.execute(
        text(
            "SELECT c.id, c.subject, c.number, c.title, c.credits, c.owning_unit_id,"
            " o.name AS owning_unit_name, c.status, c.responsible_program_id,"
            " rp.code AS responsible_program_code, c.row_version AS version"
            " FROM course c JOIN org_unit o ON o.id = c.owning_unit_id"
            " LEFT JOIN program rp ON rp.id = c.responsible_program_id"
            " ORDER BY c.subject, c.number"
        )
    ).all()
    programs: dict[int, list[dict[str, Any]]] = {}
    for r in conn.execute(
        text(
            "SELECT pc.course_id, p.id, p.code FROM program_course pc"  # noqa: S608
            " JOIN program p ON p.id = pc.program_id WHERE " + _ACTIVE_NOW + " ORDER BY p.code"
        )
    ).all():
        programs.setdefault(int(r.course_id), []).append({"id": int(r.id), "code": r.code})
    return [{**dict(r._mapping), "programs": programs.get(int(r.id), [])} for r in rows]


def get_course(conn: Connection, course_id: int) -> dict[str, Any]:
    row = conn.execute(
        text(
            "SELECT c.id, c.subject, c.number, c.title, c.credits, c.owning_unit_id,"
            " o.name AS owning_unit_name, c.first_effective_term_id, t.code AS first_term_code,"
            " c.status, c.responsible_program_id, c.row_version AS version"
            " FROM course c JOIN org_unit o ON o.id = c.owning_unit_id"
            " JOIN term t ON t.id = c.first_effective_term_id WHERE c.id = :c"
        ),
        {"c": course_id},
    ).one_or_none()
    if row is None:
        raise NotFound("The course does not exist.")
    inclusions = []
    for pc in conn.execute(
        text(
            "SELECT pc.id, p.id AS program_id, p.code, p.name FROM program_course pc"
            " JOIN program p ON p.id = pc.program_id WHERE pc.course_id = :c ORDER BY p.code"
        ),
        {"c": course_id},
    ).all():
        versions = [
            dict(v._mapping)
            for v in conn.execute(
                text(
                    "SELECT v.version_no, v.effective_from_term_id, t.code AS effective_from_code,"
                    " v.active, v.requirement, v.revision_no FROM program_course_version v"
                    " JOIN term t ON t.id = v.effective_from_term_id"
                    " WHERE v.program_course_id = :i"
                    " ORDER BY v.effective_from_seq, v.version_no"
                ),
                {"i": pc.id},
            ).all()
        ]
        for v in versions:
            v["active"] = bool(v["active"])
        current = versions[-1] if versions else None
        inclusions.append(
            {
                "program_id": int(pc.program_id),
                "program_code": pc.code,
                "program_name": pc.name,
                "active": bool(current and current["active"]),
                "requirement": current["requirement"] if current else None,
                "versions": versions,
            }
        )
    return {**dict(row._mapping), "inclusions": inclusions}


def in_curriculum_now(conn: Connection, course_id: int, program_id: int) -> bool:
    return bool(
        conn.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM program_course pc WHERE pc.course_id = :c"  # noqa: S608
                " AND pc.program_id = :p AND " + _ACTIVE_NOW + ")"
            ),
            {"c": course_id, "p": program_id},
        ).scalar()
    )


# --- Creating -----------------------------------------------------------------------------


def _check_unit(conn: Connection, unit_id: int) -> None:
    if not conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM org_unit WHERE id = :i)"), {"i": unit_id}
    ).scalar():
        raise Invalid("The owning unit does not exist.")


def _check_program(conn: Connection, program_id: int) -> None:
    if not conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM program WHERE id = :i)"), {"i": program_id}
    ).scalar():
        raise Invalid("The program does not exist.")


def _include(
    conn: Connection, course_id: int, inclusion: Inclusion, revision_no: int
) -> dict[str, Any]:
    term = effective_term(conn, inclusion.effective_from_term_id)
    if inclusion.requirement not in REQUIREMENTS:
        raise Invalid("An inclusion is required or elective.")
    pc_id = conn.execute(
        text("SELECT id FROM program_course WHERE course_id = :c AND program_id = :p"),
        {"c": course_id, "p": inclusion.program_id},
    ).scalar_one_or_none()
    if pc_id is None:
        pc_id = conn.execute(
            text("INSERT INTO program_course (program_id, course_id) VALUES (:p, :c)"),
            {"p": inclusion.program_id, "c": course_id},
        ).lastrowid
    conn.execute(
        text(
            "INSERT INTO program_course_version (program_course_id, version_no,"
            " effective_from_term_id, effective_from_seq, revision_no, active, requirement)"
            " VALUES (:pc, :v, :t, :s, :r, TRUE, :req)"
        ),
        {
            "pc": pc_id,
            "v": next_version_no(conn, "program_course_version", int(pc_id)),
            "t": term.id,
            "s": term.sequence,
            "r": revision_no,
            "req": inclusion.requirement,
        },
    )
    return {
        "program_id": inclusion.program_id,
        "effective_from_term": term.code,
        "requirement": inclusion.requirement,
    }


def _create(
    conn: Connection,
    ctx: Context,
    revision_no: int,
    values: dict[str, Any],
    inclusions: list[Inclusion],
    responsible_program_id: int | None,
) -> int:
    subject, number = _subject(values["subject"]), _number(values["number"])
    title = required_text(values["title"], "A title", 200)
    credits = _credits(values["credits"])
    status = values.get("status") or "active"
    if status not in STATUSES:
        raise Invalid("A course is active or inactive.")
    _check_unit(conn, values["owning_unit_id"])
    first = conn.execute(
        text("SELECT id FROM term WHERE id = :i"), {"i": values["first_effective_term_id"]}
    ).scalar_one_or_none()
    if first is None:
        raise Invalid("The first effective term does not exist.")
    programs = [i.program_id for i in inclusions]
    if len(set(programs)) != len(programs):
        raise Invalid("A program is listed more than once.")
    for program_id in programs:
        _check_program(conn, program_id)
    if responsible_program_id is not None and responsible_program_id not in programs:
        raise Invalid("The responsible program must be one of the course's curriculum programs.")
    try:
        course_id = int(
            conn.execute(
                text(
                    "INSERT INTO course (subject, number, title, credits, owning_unit_id,"
                    " first_effective_term_id, status) VALUES (:s, :n, :t, :c, :u, :f, :st)"
                ),
                {
                    "s": subject,
                    "n": number,
                    "t": title,
                    "c": credits,
                    "u": values["owning_unit_id"],
                    "f": first,
                    "st": status,
                },
            ).lastrowid
        )
    except IntegrityError as err:
        raise Duplicate(f"The course {subject} {number} already exists.") from err
    included = [_include(conn, course_id, i, revision_no) for i in inclusions]
    if responsible_program_id is not None:
        conn.execute(
            text("UPDATE course SET responsible_program_id = :p WHERE id = :c"),
            {"p": responsible_program_id, "c": course_id},
        )
    write_audit(
        ctx,
        conn,
        "course_created",
        "course",
        course_id,
        revision_no=revision_no,
        new={
            "subject": subject,
            "number": number,
            "title": title,
            "credits": credits,
            "owning_unit_id": values["owning_unit_id"],
            "first_effective_term_id": first,
            "status": status,
            "inclusions": included,
            "responsible_program_id": responsible_program_id,
        },
    )
    return course_id


def _authorize_inclusions(
    inclusions: list[Inclusion],
    responsible_program_id: int | None,
    *,
    is_administrator: bool,
    may_manage_program: Callable[[int], bool],
) -> None:
    """AC-11.8: only an Administrator assigns a responsible program (D-076); a Director's
    inclusions must be in programs they manage, and a Director's course must be included
    in at least one, or they could not reach it again."""
    if is_administrator:
        return
    if responsible_program_id is not None:
        raise Forbidden("Only an Administrator assigns a responsible program.")
    if not inclusions:
        raise Forbidden("Include the course in a curriculum you manage.")
    for inclusion in inclusions:
        if not may_manage_program(inclusion.program_id):
            raise Forbidden("You can add a course only to the curricula of programs you manage.")


def create_course(
    engine: Engine,
    ctx: Context,
    values: dict[str, Any],
    inclusions: list[Inclusion],
    responsible_program_id: int | None,
    *,
    is_administrator: bool,
    may_manage_program: Callable[[int], bool],
) -> int:
    """AC-06.1: one course, its curriculum inclusions and any responsible program,
    created together."""
    _authorize_inclusions(
        inclusions,
        responsible_program_id,
        is_administrator=is_administrator,
        may_manage_program=may_manage_program,
    )
    with versioning(engine, "course_create", ctx.actor.user_id) as rev:
        return _create(
            rev.connection, ctx, rev.revision_no, values, inclusions, responsible_program_id
        )


# --- Changing -----------------------------------------------------------------------------


def update_course(
    conn: Connection, ctx: Context, course_id: int, expected_version: int, values: dict[str, Any]
) -> None:
    """The CRS-001 attributes, edited in place and audited. The owning unit is fixed."""
    row = lock_version(conn, "course", course_id, expected_version)
    clean: dict[str, Any] = {}
    if "subject" in values:
        clean["subject"] = _subject(values["subject"])
    if "number" in values:
        clean["number"] = _number(values["number"])
    if "title" in values:
        clean["title"] = required_text(values["title"], "A title", 200)
    if "credits" in values:
        clean["credits"] = _credits(values["credits"])
    if "status" in values:
        if values["status"] not in STATUSES:
            raise Invalid("A course is active or inactive.")
        clean["status"] = values["status"]
    previous, new = changed(row, clean)
    if not new:
        return
    sets = ", ".join(f"{k} = :{k}" for k in new)
    try:
        conn.execute(
            text(f"UPDATE course SET {sets}, row_version = row_version + 1 WHERE id = :id"),  # noqa: S608
            {**new, "id": course_id},
        )
    except IntegrityError as err:
        raise Duplicate("Another course already has that subject and number.") from err
    write_audit(ctx, conn, "course_updated", "course", course_id, previous=previous, new=new)


def set_inclusion(
    engine: Engine,
    ctx: Context,
    *,
    course_id: int,
    program_id: int,
    active: bool,
    requirement: str,
    effective_from_term_id: int,
) -> int:
    """Include, change or end a course's inclusion in a program's curriculum from a term.
    Appends a version; returns its revision (AC-06.1, AC-06.2, AC-06.6)."""
    if requirement not in REQUIREMENTS:
        raise Invalid("An inclusion is required or elective.")
    with versioning(engine, "curriculum_inclusion", ctx.actor.user_id) as rev:
        conn = rev.connection
        course = conn.execute(
            text("SELECT id, responsible_program_id FROM course WHERE id = :c FOR UPDATE"),
            {"c": course_id},
        ).one_or_none()
        if course is None:
            raise NotFound("The course does not exist.")
        _check_program(conn, program_id)
        term = effective_term(conn, effective_from_term_id)
        pc_id = conn.execute(
            text("SELECT id FROM program_course WHERE course_id = :c AND program_id = :p"),
            {"c": course_id, "p": program_id},
        ).scalar_one_or_none()
        current = None if pc_id is None else latest(conn, "program_course_version", int(pc_id))
        if current is None and not active:
            raise Invalid("The course is not in this program's curriculum.")
        if not active and course.responsible_program_id == program_id:
            raise Invalid(
                "This program is the course's responsible program. An Administrator must assign"
                " another responsible program, or clear the assignment, before this inclusion"
                " can end (AC-06.6)."
            )
        if current is not None:
            if term.sequence < current.effective_from_seq:
                raise Invalid("The change cannot take effect before the inclusion's latest change.")
            if bool(current.active) == active and (
                not active or current.requirement == requirement
            ):
                raise Invalid("Nothing would change.")
        if pc_id is None:
            pc_id = conn.execute(
                text("INSERT INTO program_course (program_id, course_id) VALUES (:p, :c)"),
                {"p": program_id, "c": course_id},
            ).lastrowid
        version_no = next_version_no(conn, "program_course_version", int(pc_id))
        if not active and current is not None:
            requirement = current.requirement
        conn.execute(
            text(
                "INSERT INTO program_course_version (program_course_id, version_no,"
                " effective_from_term_id, effective_from_seq, revision_no, active, requirement)"
                " VALUES (:pc, :v, :t, :s, :r, :a, :req)"
            ),
            {
                "pc": pc_id,
                "v": version_no,
                "t": term.id,
                "s": term.sequence,
                "r": rev.revision_no,
                "a": active,
                "req": requirement,
            },
        )
        write_audit(
            ctx,
            conn,
            "curriculum_inclusion_changed",
            "course",
            course_id,
            revision_no=rev.revision_no,
            previous=None
            if current is None
            else {"active": bool(current.active), "requirement": current.requirement},
            new={
                "program_id": program_id,
                "active": active,
                "requirement": requirement,
                "effective_from_term": term.code,
                "version_no": version_no,
            },
        )
        return rev.revision_no


def set_responsible_program(
    conn: Connection,
    ctx: Context,
    course_id: int,
    expected_version: int,
    program_id: int | None,
) -> None:
    """AC-06.1: set or clear the responsible program; it must be a program whose
    curriculum includes the course now. Clearing returns the course to pending (AC-06.5)."""
    row = lock_version(conn, "course", course_id, expected_version)
    if program_id is not None and not in_curriculum_now(conn, course_id, program_id):
        raise Invalid("The responsible program must be one whose curriculum includes the course.")
    if row.responsible_program_id == program_id:
        return
    conn.execute(
        text(
            "UPDATE course SET responsible_program_id = :p, row_version = row_version + 1"
            " WHERE id = :c"
        ),
        {"p": program_id, "c": course_id},
    )
    write_audit(
        ctx,
        conn,
        "responsible_program_changed",
        "course",
        course_id,
        previous={"responsible_program_id": row.responsible_program_id},
        new={"responsible_program_id": program_id},
    )


# --- Bulk import (AC-11.8, AC-11.9) ---------------------------------------------------------


@dataclass(frozen=True)
class RowResult:
    row: int
    created: bool
    course_id: int | None
    reason: str | None


def _lookup(conn: Connection, table: str, column: str, code: str) -> int | None:
    value = conn.execute(
        text(f"SELECT id FROM {table} WHERE {column} = :c"),  # noqa: S608 - constants
        {"c": (code or "").strip()},
    ).scalar_one_or_none()
    return None if value is None else int(value)


def _row_values(
    conn: Connection, row: dict[str, Any]
) -> tuple[dict[str, Any], list[Inclusion], int | None]:
    for key, label in (
        ("subject", "subject"),
        ("number", "number"),
        ("title", "title"),
        ("credits", "credits"),
        ("owning_unit", "owning unit"),
        ("first_term", "first effective term"),
    ):
        if not str(row.get(key) or "").strip():
            raise Invalid(f"The {label} is missing.")
    unit = _lookup(conn, "org_unit", "code", row["owning_unit"])
    if unit is None:
        raise Invalid(f"Unknown owning unit {row['owning_unit']!r}.")
    first = _lookup(conn, "term", "code", row["first_term"])
    if first is None:
        raise Invalid(f"Unknown term {row['first_term']!r}.")
    inclusions = []
    for item in row.get("curricula") or []:
        program = _lookup(conn, "program", "code", item.get("program", ""))
        if program is None:
            raise Invalid(f"Unknown program {item.get('program')!r}.")
        term = _lookup(conn, "term", "code", item.get("term", ""))
        if term is None:
            raise Invalid(f"Unknown term {item.get('term')!r}.")
        requirement = (item.get("requirement") or "").strip().lower()
        if requirement not in REQUIREMENTS:
            raise Invalid("Each curriculum entry is required or elective.")
        inclusions.append(Inclusion(program, term, requirement))
    responsible = None
    if str(row.get("responsible_program") or "").strip():
        responsible = _lookup(conn, "program", "code", row["responsible_program"])
        if responsible is None:
            raise Invalid(f"Unknown program {row['responsible_program']!r}.")
        if responsible not in [i.program_id for i in inclusions]:
            raise Invalid("The responsible program is not among the row's curriculum programs.")
    status = str(row.get("status") or "active").strip().lower()
    values = {
        "subject": row["subject"],
        "number": row["number"],
        "title": row["title"],
        "credits": row["credits"],
        "owning_unit_id": unit,
        "first_effective_term_id": first,
        "status": status,
    }
    return values, inclusions, responsible


def import_courses(
    engine: Engine,
    ctx: Context,
    rows: list[dict[str, Any]],
    *,
    is_administrator: bool,
    may_manage_program: Callable[[int], bool],
) -> list[RowResult]:
    """Apply each row atomically: the course, its inclusions and any responsible program
    are created together, or nothing from the row is (AC-11.8). A subject and number that
    repeat in the file reject every row that carries them. The import is audited with the
    numbers of rows created and rejected (AC-11.9)."""
    keys = Counter(
        (str(r.get("subject") or "").strip().upper(), str(r.get("number") or "").strip())
        for r in rows
    )
    results: list[RowResult] = []
    for index, row in enumerate(rows, start=1):
        key = (str(row.get("subject") or "").strip().upper(), str(row.get("number") or "").strip())
        if all(key) and keys[key] > 1:
            results.append(RowResult(index, False, None, f"{key[0]} {key[1]} repeats in the file."))
            continue
        try:
            with versioning(engine, "course_import", ctx.actor.user_id) as rev:
                values, inclusions, responsible = _row_values(rev.connection, row)
                _authorize_inclusions(
                    inclusions,
                    responsible,
                    is_administrator=is_administrator,
                    may_manage_program=may_manage_program,
                )
                course_id = _create(
                    rev.connection, ctx, rev.revision_no, values, inclusions, responsible
                )
            results.append(RowResult(index, True, course_id, None))
        except (Invalid, Duplicate, Forbidden) as err:
            results.append(RowResult(index, False, None, err.detail))
    created = sum(1 for r in results if r.created)
    with engine.begin() as conn:
        write_audit(
            ctx,
            conn,
            "course_import",
            "course_import",
            ctx.request_id,
            new={"rows": len(rows), "created": created, "rejected": len(rows) - created},
        )
    return results
