"""Minimal synthetic rows for schema tests, inserted with plain SQL as the app account.

Every value is synthetic (CLAUDE.md; D-016). Codes are suffixed with a random tag so
tests that commit do not collide.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass

from sqlalchemy import Connection, text

__all__ = ["text"]

NOW = "UTC_TIMESTAMP(6)"


def tag() -> str:
    return secrets.token_hex(3)


def insert(conn: Connection, sql: str, params: dict[str, object] | None = None) -> int:
    result = conn.execute(text(sql), params or {})
    return int(result.lastrowid)


def new_revision(conn: Connection, kind: str = "test") -> int:
    conn.execute(text("SELECT last_revision_no FROM revision_clock WHERE id = 1 FOR UPDATE"))
    conn.execute(text("UPDATE revision_clock SET last_revision_no = last_revision_no + 1"))
    rev = int(conn.execute(text("SELECT last_revision_no FROM revision_clock")).scalar_one())
    conn.execute(
        text(f"INSERT INTO revision (revision_no, recorded_at, kind) VALUES (:r, {NOW}, :k)"),
        {"r": rev, "k": kind},
    )
    return rev


@dataclass
class Chain:
    """One reporting unit with one instrument, component, declaration and evidence version."""

    user_id: int
    college_id: int
    department_id: int
    program_id: int
    term_id: int
    term_seq: int
    course_id: int
    program_course_id: int
    section_id: int
    unit_id: int
    instrument_id: int
    component_id: int
    declaration_id: int
    submission_id: int
    dataset_id: int
    version_id: int
    revision_no: int


def user(conn: Connection, name: str | None = None) -> int:
    name = name or f"user-{tag()}"
    return insert(
        conn,
        f"INSERT INTO user_account (username, display_name, created_at, updated_at) "
        f"VALUES (:u, :d, {NOW}, {NOW})",
        {"u": name, "d": f"Synthetic {name}"},
    )


def term(conn: Connection, seq: int | None = None, status: str = "planned") -> tuple[int, int]:
    seq = seq if seq is not None else secrets.randbelow(10**8) + 1000
    t = tag()
    term_id = insert(
        conn,
        "INSERT INTO term (code, name, term_type, academic_year, start_date, end_date, sequence,"
        " status) VALUES (:c, :n, 'fall', '2025-2026', '2025-08-25', '2025-12-15', :s, :st)",
        {"c": f"F{t}", "n": f"Fall {t}", "s": seq, "st": status},
    )
    return term_id, seq


def chain(conn: Connection) -> Chain:
    t = tag()
    user_id = user(conn)
    rev = new_revision(conn)
    college = insert(
        conn,
        "INSERT INTO org_unit (unit_type, code, name) VALUES ('college', :c, :n)",
        {"c": f"C{t}", "n": f"College {t}"},
    )
    dept = insert(
        conn,
        "INSERT INTO org_unit (unit_type, code, name, parent_id) VALUES ('department', :c, :n, :p)",
        {"c": f"D{t}", "n": f"Department {t}", "p": college},
    )
    program = insert(
        conn,
        "INSERT INTO program (code, name, level, owning_unit_id) "
        "VALUES (:c, :n, 'undergraduate', :u)",
        {"c": f"P{t}", "n": f"Program {t}", "u": dept},
    )
    term_id, seq = term(conn)
    course = insert(
        conn,
        "INSERT INTO course (subject, number, title, credits, owning_unit_id,"
        " first_effective_term_id) VALUES (:s, '201', 'Synthetic', 3, :u, :t)",
        {"s": f"S{t}", "u": dept, "t": term_id},
    )
    pc = insert(
        conn,
        "INSERT INTO program_course (program_id, course_id) VALUES (:p, :c)",
        {"p": program, "c": course},
    )
    section = insert(
        conn,
        "INSERT INTO section (course_id, term_id, section_number) VALUES (:c, :t, '01')",
        {"c": course, "t": term_id},
    )
    unit = insert(
        conn,
        "INSERT INTO reporting_unit (unit_kind, section_id, course_id, term_id) "
        "VALUES ('section', :s, :c, :t)",
        {"s": section, "c": course, "t": term_id},
    )
    instrument = insert(
        conn,
        f"INSERT INTO instrument (reporting_unit_id, course_id, source, "
        f"user_key, created_at) VALUES (:u, :c, 'external', 'Exam 1', {NOW})",
        {"u": unit, "c": course},
    )
    component = insert(
        conn,
        "INSERT INTO component (instrument_id, reporting_unit_id, course_id,"
        " component_key, level, component_type, title) "
        "VALUES (:i, :u, :c, 'total', 'total', 'score', 'Total')",
        {"i": instrument, "u": unit, "c": course},
    )
    declaration = insert(
        conn,
        f"INSERT INTO eligibility_declaration (reporting_unit_id, version_no,"
        f" revision_no, basis, eligible_count, declared_by, declared_at) "
        f"VALUES (:u, 1, :r, 'declared', 10, :by, {NOW})",
        {"u": unit, "r": rev, "by": user_id},
    )
    submission = insert(
        conn,
        f"INSERT INTO evidence_submission (reporting_unit_id, instrument_id,"
        f" revision_no, file_format, payload_schema_version, fingerprint,"
        f" classification, declined_items, eligibility_declaration_id,"
        f" submitted_by, submitted_at) VALUES (:u, :i, :r, 'manual', 1,"
        f" UNHEX(SHA2(:fp, 256)), 'new', JSON_ARRAY(), :d, :by, {NOW})",
        {"u": unit, "i": instrument, "r": rev, "fp": t, "d": declaration, "by": user_id},
    )
    dataset = insert(
        conn,
        "INSERT INTO evidence_dataset (component_id, instrument_id, "
        "reporting_unit_id) VALUES (:c, :i, :u)",
        {"c": component, "i": instrument, "u": unit},
    )
    version = insert(
        conn,
        f"INSERT INTO evidence_version (dataset_id, instrument_id, "
        f"reporting_unit_id, version_no, revision_no, submission_id, max_score,"
        f" n_valid, capped_count, floored_count, rules_version, created_at) "
        f"VALUES (:d, :i, :u, 1, :r, :s, 10, 6, 0, 0, 'R-02/1', {NOW})",
        {"d": dataset, "i": instrument, "u": unit, "r": rev, "s": submission},
    )
    conn.execute(
        text("INSERT INTO score_frequency VALUES (:v, 7.3141, 2), (:v, 10, 4)"), {"v": version}
    )
    return Chain(
        user_id,
        college,
        dept,
        program,
        term_id,
        seq,
        course,
        pc,
        section,
        unit,
        instrument,
        component,
        declaration,
        submission,
        dataset,
        version,
        rev,
    )
