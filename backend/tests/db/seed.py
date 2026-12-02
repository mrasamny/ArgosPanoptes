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


@dataclass
class Protected:
    """One row in every table that carries an update or delete trigger (database design §6.2),
    keyed by table, as the WHERE parameters that select exactly that row."""

    chain: Chain
    rows: dict[str, dict[str, object]]


def protected(conn: Connection) -> Protected:
    """Builds on `chain()`: adds a version row to each versioned table, an exclusion count,
    a finalized cycle and a report snapshot. Synthetic values only."""
    c = chain(conn)
    t = tag()
    clo = insert(
        conn, f"INSERT INTO clo (course_id, created_at) VALUES (:c, {NOW})", {"c": c.course_id}
    )
    eff = {"t": c.term_id, "s": c.term_seq, "r": c.revision_no}
    clo_v = insert(
        conn,
        "INSERT INTO clo_version (clo_id, version_no, effective_from_term_id, effective_from_seq,"
        " revision_no, change_class, status, code, description) VALUES (:x, 1, :t, :s, :r,"
        " 'initial', 'active', 'CLO 1', 'Synthetic CLO')",
        {"x": clo, **eff},
    )
    plo = insert(conn, "INSERT INTO plo (program_id) VALUES (:p)", {"p": c.program_id})
    plo_v = insert(
        conn,
        "INSERT INTO plo_version (plo_id, version_no, effective_from_term_id, effective_from_seq,"
        " revision_no, change_class, status, code, title, description) VALUES (:x, 1, :t, :s,"
        " :r, 'initial', 'active', 'PLO 1', 'Synthetic PLO', 'Synthetic PLO description')",
        {"x": plo, **eff},
    )
    pcv = insert(
        conn,
        "INSERT INTO program_course_version (program_course_id, version_no,"
        " effective_from_term_id, effective_from_seq, revision_no, active, requirement)"
        " VALUES (:x, 1, :t, :s, :r, TRUE, 'required')",
        {"x": c.program_course_id, **eff},
    )
    cpm = insert(
        conn,
        "INSERT INTO clo_plo_mapping (program_id, clo_id, plo_id) VALUES (:p, :c, :l)",
        {"p": c.program_id, "c": clo, "l": plo},
    )
    cpm_v = insert(
        conn,
        "INSERT INTO clo_plo_mapping_version (mapping_id, version_no, effective_from_term_id,"
        " effective_from_seq, revision_no, active, confirmation, confirmed_clo_version_id)"
        " VALUES (:x, 1, :t, :s, :r, TRUE, 'confirmed', :cv)",
        {"x": cpm, "cv": clo_v, **eff},
    )
    agency = insert(
        conn, "INSERT INTO accreditation_agency (name) VALUES (:n)", {"n": f"Agency {t}"}
    )
    framework = insert(
        conn, "INSERT INTO framework (agency_id, name) VALUES (:a, 'Synthetic')", {"a": agency}
    )
    fv = insert(
        conn,
        "INSERT INTO framework_version (framework_id, label, effective_from_term_id)"
        " VALUES (:f, '2025', :t)",
        {"f": framework, "t": c.term_id},
    )
    outcome = insert(
        conn,
        "INSERT INTO accreditation_outcome (framework_version_id, code, text)"
        " VALUES (:f, 'SO-1', 'Synthetic outcome')",
        {"f": fv},
    )
    pom = insert(
        conn,
        "INSERT INTO plo_outcome_mapping (plo_id, outcome_id) VALUES (:p, :o)",
        {"p": plo, "o": outcome},
    )
    pom_v = insert(
        conn,
        "INSERT INTO plo_outcome_mapping_version (mapping_id, version_no, effective_from_term_id,"
        " effective_from_seq, revision_no, active) VALUES (:x, 1, :t, :s, :r, TRUE)",
        {"x": pom, **eff},
    )
    ccm = insert(
        conn,
        "INSERT INTO component_clo_mapping (component_id, clo_id, course_id) VALUES (:k, :c, :co)",
        {"k": c.component_id, "c": clo, "co": c.course_id},
    )
    ccm_v = insert(
        conn,
        "INSERT INTO component_clo_mapping_version (mapping_id, version_no, revision_no, active)"
        " VALUES (:x, 1, :r, TRUE)",
        {"x": ccm, "r": c.revision_no},
    )
    iv = insert(
        conn,
        "INSERT INTO instrument_version (instrument_id, version_no, revision_no, evidence_type,"
        " selection_mode, group_graded, name, instrument_type, assessment_date, max_score)"
        " VALUES (:x, 1, :r, 'direct', 'total', FALSE, 'Exam 1', 'exam', '2025-10-01', 100)",
        {"x": c.instrument_id, "r": c.revision_no},
    )
    mv = insert(
        conn,
        f"INSERT INTO methodology_version (code, approved_by_decision, effective_from_term_id,"
        f" effective_from_seq, created_at) VALUES (:code, 'D-000', :t, :s, {NOW})",
        {"code": f"T-{t}", "t": c.term_id, "s": c.term_seq},
    )
    sv = insert(
        conn,
        "INSERT INTO setting_value (setting_key, scope_type, program_id, version_no,"
        " effective_from_term_id, effective_from_seq, revision_no, value)"
        " VALUES ('mean_target', 'program', :p, 1, :t, :s, :r, 3.5)",
        {"p": c.program_id, **eff},
    )
    cs = insert(
        conn,
        "INSERT INTO category_set (program_id, version_no, effective_from_term_id,"
        " effective_from_seq, revision_no) VALUES (:p, 1, :t, :s, :r)",
        {"p": c.program_id, **eff},
    )
    conn.execute(
        text(
            "INSERT INTO performance_category (category_set_id, ordinal, label, lower_bound)"
            " VALUES (:cs, 1, 'Meets', 3)"
        ),
        {"cs": cs},
    )
    conn.execute(text("INSERT INTO exclusion_count VALUES (:v, 'missing', 1)"), {"v": c.version_id})
    period = insert(
        conn, "INSERT INTO period (code, name) VALUES (:c, :n)", {"c": f"AY{t}", "n": f"Period {t}"}
    )
    snapshot = insert(
        conn,
        f"INSERT INTO program_report_snapshot (program_id, period_id, methodology_version_id,"
        f" finalized_by, finalized_at, report_model, manifest, content_sha256)"
        f" VALUES (:p, :pe, :m, :u, {NOW}, JSON_OBJECT(), JSON_OBJECT(), UNHEX(SHA2(:t, 256)))",
        {"p": c.program_id, "pe": period, "m": mv, "u": c.user_id, "t": t},
    )
    ua = insert(
        conn,
        f"INSERT INTO unit_assessment (reporting_unit_id, cycle_no, status, status_reason,"
        f" responsible_instructor_id, submitted_by, submitted_at, finalized_by, finalized_at,"
        f" finalized_revision_no) VALUES (:u, 1, 'finalized', 'Synthetic reason', :by, :by,"
        f" {NOW}, :by, {NOW}, :r)",
        {"u": c.unit_id, "by": c.user_id, "r": c.revision_no},
    )
    audit = insert(
        conn,
        "INSERT INTO audit_event (occurred_at, actor_kind, action, entity_type, entity_id,"
        f" request_id) VALUES ({NOW}, 'system', 'test', 'x', '1', UUID())",
    )
    by_id = {
        "program_course_version": pcv,
        "clo_version": clo_v,
        "plo_version": plo_v,
        "clo_plo_mapping_version": cpm_v,
        "plo_outcome_mapping_version": pom_v,
        "component_clo_mapping_version": ccm_v,
        "instrument_version": iv,
        "methodology_version": mv,
        "setting_value": sv,
        "category_set": cs,
        "eligibility_declaration": c.declaration_id,
        "evidence_version": c.version_id,
        "evidence_dataset": c.dataset_id,
        "evidence_submission": c.submission_id,
        "instrument": c.instrument_id,
        "component": c.component_id,
        "unit_assessment": ua,
        "program_report_snapshot": snapshot,
        "audit_event": audit,
        "org_unit": c.department_id,
        "term": c.term_id,
    }
    rows: dict[str, dict[str, object]] = {k: {"id": v} for k, v in by_id.items()}
    rows["performance_category"] = {"category_set_id": cs, "ordinal": 1}
    rows["score_frequency"] = {"evidence_version_id": c.version_id, "raw_score": 10}
    rows["exclusion_count"] = {"evidence_version_id": c.version_id, "reason": "missing"}
    return Protected(c, rows)
