"""Schema tests (database design §13 step 4 and §15): structure, triggers, constraints."""

from __future__ import annotations

import pytest
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import DatabaseError, IntegrityError, OperationalError

from migrations.schema_0001 import TABLES
from migrations.triggers_0001 import TRIGGERS, VERSION_TABLES
from tests.conftest import TEST_DB
from tests.db import seed

pytestmark = pytest.mark.db

REFUSED = (DatabaseError, IntegrityError, OperationalError)


def refused(conn: Connection, sql: str, params: dict[str, object] | None = None) -> str:
    """Run a statement that must fail; return the error text. The transaction survives."""
    with pytest.raises(REFUSED) as info:
        conn.execute(text(sql), params or {})
    return str(info.value.orig if hasattr(info.value, "orig") else info.value)


# --- Structure -----------------------------------------------------------------------------


def test_every_designed_table_exists(conn: Connection) -> None:
    actual = set(
        conn.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = :s"),
            {"s": TEST_DB},
        ).scalars()
    )
    assert {name for name, _ in TABLES} <= actual


def test_no_floating_point_column(conn: Connection) -> None:
    """DB-06 / ADR-004: exact numbers only."""
    floats = (
        conn.execute(
            text(
                "SELECT CONCAT(table_name, '.', column_name) FROM information_schema.columns "
                "WHERE table_schema = :s AND data_type IN ('float', 'double', 'real')"
            ),
            {"s": TEST_DB},
        )
        .scalars()
        .all()
    )
    assert floats == []


def test_every_trigger_exists(migrate_engine: Engine) -> None:
    """Trigger metadata is visible only to accounts holding TRIGGER (not the app account)."""
    with migrate_engine.connect() as conn:
        actual = set(
            conn.execute(
                text(
                    "SELECT trigger_name FROM information_schema.triggers WHERE trigger_schema = :s"
                ),
                {"s": TEST_DB},
            ).scalars()
        )
    assert {name for name, _, _ in TRIGGERS} == actual


def test_every_version_table_has_an_update_trigger(migrate_engine: Engine) -> None:
    """Database design §6.2: fails if a version table lacks its immutability trigger."""
    conn = migrate_engine.connect()
    rows = (
        conn.execute(
            text(
                "SELECT event_object_table FROM information_schema.triggers "
                "WHERE trigger_schema = :s AND event_manipulation = 'UPDATE'"
            ),
            {"s": TEST_DB},
        )
        .scalars()
        .all()
    )
    assert set(rows) >= VERSION_TABLES
    version_like = set(
        conn.execute(
            text(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = :s "
                "AND table_name LIKE '%\\_version'"
            ),
            {"s": TEST_DB},
        ).scalars()
    ) - {"framework_version", "alembic_version"}  # not versioned rows
    conn.close()
    assert version_like <= VERSION_TABLES


def test_reference_data(conn: Connection) -> None:
    assert conn.execute(text("SELECT code FROM methodology_version")).scalars().all() == ["M-1.0"]
    values = dict(
        conn.execute(
            text(
                "SELECT setting_key, CAST(value AS CHAR) FROM setting_value"
                # The seeded rows: later tests append versions effective from a term.
                " WHERE scope_type = 'institution' AND effective_from_term_id IS NULL"
            )
        )
        .tuples()
        .all()
    )
    assert values == {
        "mean_target": "3.5000",
        "observation_threshold": "3.0000",
        "percentage_target": "75.0000",
        "diagnostic_difference_threshold": "0.5000",
        "low_n_threshold": "10.0000",
        "instrument_share_threshold": "50.0000",
        "course_share_threshold": "60.0000",
    }


def test_no_break_glass_account_in_migrations(conn: Connection) -> None:
    """Database design §13: the break-glass Administrator is never created by a migration."""
    assert (
        conn.execute(text("SELECT COUNT(*) FROM user_account WHERE is_break_glass")).scalar_one()
        == 0
    )


# --- Privileges (AC-34.2) ------------------------------------------------------------------


def test_app_account_cannot_update_or_delete_audit(conn: Connection) -> None:
    conn.execute(
        text(
            "INSERT INTO audit_event (occurred_at, actor_kind, action, entity_type, entity_id, "
            "request_id) VALUES (UTC_TIMESTAMP(6), 'system', 'test', 'x', '1', UUID())"
        )
    )
    assert "command denied" in refused(conn, "UPDATE audit_event SET action = 'changed'")
    assert "command denied" in refused(conn, "DELETE FROM audit_event")


def test_audit_triggers_refuse_even_with_privileges(migrate_engine: Engine) -> None:
    """Defense in depth: the migrate account holds UPDATE, but the trigger still refuses."""
    with migrate_engine.connect() as c:
        tx = c.begin()
        c.execute(
            text(
                "INSERT INTO audit_event (occurred_at, actor_kind, action, entity_type, entity_id, "
                "request_id) VALUES (UTC_TIMESTAMP(6), 'system', 'test', 'x', '1', UUID())"
            )
        )
        assert "immutable" in refused(c, "UPDATE audit_event SET action = 'changed'")
        assert "cannot be deleted" in refused(c, "DELETE FROM audit_event")
        tx.rollback()


def test_audit_event_about_a_unit_has_no_reason(conn: Connection) -> None:
    """Database design §5.11 / §7.3: free text about a unit never enters the audit."""
    msg = refused(
        conn,
        "INSERT INTO audit_event (occurred_at, actor_kind, action, entity_type, entity_id, "
        "reporting_unit_id, reason, request_id) VALUES (UTC_TIMESTAMP(6), 'system', 'x', 'y', "
        "'1', 1, 'N=4 mean=3.1234', UUID())",
    )
    assert "ck_audit_event_unit_no_reason" in msg


def test_app_account_has_no_ddl(conn: Connection) -> None:
    assert "command denied" in refused(conn, "DROP TABLE score_frequency")


# --- Versions are immutable ------------------------------------------------------------------


def test_clo_version_result_columns_immutable_descriptive_editable(conn: Connection) -> None:
    c = seed.chain(conn)
    clo = seed.insert(
        conn,
        "INSERT INTO clo (course_id, created_at) VALUES (:c, UTC_TIMESTAMP(6))",
        {"c": c.course_id},
    )
    cv = seed.insert(
        conn,
        "INSERT INTO clo_version (clo_id, version_no, effective_from_term_id, effective_from_seq,"
        " revision_no, change_class, status, code, description) VALUES (:clo, 1, :t, :s, :r,"
        " 'initial', 'active', 'CLO 1', 'Synthetic description')",
        {"clo": clo, "t": c.term_id, "s": c.term_seq, "r": c.revision_no},
    )
    conn.execute(
        text("UPDATE clo_version SET description = 'Corrected wording' WHERE id = :i"), {"i": cv}
    )
    assert "immutable" in refused(
        conn, "UPDATE clo_version SET status = 'discontinued' WHERE id = :i", {"i": cv}
    )
    assert "cannot be deleted" in refused(conn, "DELETE FROM clo_version WHERE id = :i", {"i": cv})


def test_comparable_to_previous_only_on_revisions(conn: Connection) -> None:
    c = seed.chain(conn)
    clo = seed.insert(
        conn,
        "INSERT INTO clo (course_id, created_at) VALUES (:c, UTC_TIMESTAMP(6))",
        {"c": c.course_id},
    )
    msg = refused(
        conn,
        "INSERT INTO clo_version (clo_id, version_no, effective_from_term_id, effective_from_seq,"
        " revision_no, change_class, status, code, description) VALUES (:clo, 1, :t, :s, :r,"
        " 'revision', 'active', 'CLO 1', 'x')",
        {"clo": clo, "t": c.term_id, "s": c.term_seq, "r": c.revision_no},
    )
    assert "ck_clo_version_comparable" in msg


def test_versions_cannot_be_effective_from_a_session(conn: Connection) -> None:
    """Database design §5.3: a session has no sequence, so the composite key cannot match."""
    c = seed.chain(conn)
    session = seed.insert(
        conn,
        "INSERT INTO term (parent_term_id, code, name, term_type, academic_year, start_date,"
        " end_date) VALUES (:p, :c, 'Accelerated I', 'session', '2025-2026', '2025-08-25',"
        " '2025-10-15')",
        {"p": c.term_id, "c": f"S{seed.tag()}"},
    )
    pcv = refused(
        conn,
        "INSERT INTO program_course_version (program_course_id, version_no,"
        " effective_from_term_id, effective_from_seq, revision_no, active, requirement)"
        " VALUES (:pc, 1, :t, :s, :r, TRUE, 'required')",
        {"pc": c.program_course_id, "t": session, "s": c.term_seq, "r": c.revision_no},
    )
    assert "foreign key" in pcv.lower()


def test_settings_scope_and_range(conn: Connection) -> None:
    c = seed.chain(conn)
    rev = seed.new_revision(conn)
    assert "ck_setting_value_institution_only" in refused(
        conn,
        "INSERT INTO setting_value (setting_key, scope_type, program_id, version_no, revision_no,"
        " value) VALUES ('low_n_threshold', 'program', :p, 1, :r, 10)",
        {"p": c.program_id, "r": rev},
    )
    assert "ck_setting_value_range" in refused(
        conn,
        "INSERT INTO setting_value (setting_key, scope_type, version_no, revision_no, value)"
        " VALUES ('mean_target', 'institution', 99, :r, 5.5)",
        {"r": rev},
    )
    assert "immutable" in refused(
        conn, "UPDATE setting_value SET value = 3.75 WHERE setting_key = 'mean_target'"
    )


# --- Evidence: same-unit chain, immutability and the purge guard ---------------------------------


def test_evidence_rows_are_immutable(conn: Connection) -> None:
    c = seed.chain(conn)
    for sql in (
        "UPDATE evidence_version SET n_valid = 99 WHERE id = :v",
        "UPDATE score_frequency SET obs_count = 99 WHERE evidence_version_id = :v",
        "UPDATE evidence_submission SET classification = 'combined' WHERE id = :s",
        "UPDATE eligibility_declaration SET eligible_count = 99 WHERE id = :d",
    ):
        assert "immutable" in refused(
            conn, sql, {"v": c.version_id, "s": c.submission_id, "d": c.declaration_id}
        )


def test_evidence_delete_refused_without_purge_guard(conn: Connection) -> None:
    c = seed.chain(conn)
    for sql in (
        "DELETE FROM evidence_version WHERE id = :v",
        "DELETE FROM score_frequency WHERE evidence_version_id = :v",
        "DELETE FROM evidence_dataset WHERE id = :d",
        "DELETE FROM evidence_submission WHERE id = :s",
        "DELETE FROM eligibility_declaration WHERE id = :e",
    ):
        msg = refused(
            conn,
            sql,
            {"v": c.version_id, "d": c.dataset_id, "s": c.submission_id, "e": c.declaration_id},
        )
        assert "purge" in msg


def _purge_unit(conn: Connection, unit: int) -> None:
    conn.execute(text("DELETE FROM evidence_version WHERE reporting_unit_id = :u"), {"u": unit})
    conn.execute(text("DELETE FROM evidence_dataset WHERE reporting_unit_id = :u"), {"u": unit})
    conn.execute(text("DELETE FROM evidence_submission WHERE reporting_unit_id = :u"), {"u": unit})
    conn.execute(
        text("DELETE FROM eligibility_declaration WHERE reporting_unit_id = :u"), {"u": unit}
    )


def test_purge_deletes_only_while_guard_present(conn: Connection) -> None:
    c = seed.chain(conn)
    conn.execute(text("INSERT INTO purge_guard VALUES (CONNECTION_ID(), RANDOM_BYTES(16))"))
    _purge_unit(conn, c.unit_id)
    conn.execute(text("DELETE FROM purge_guard WHERE connection_id = CONNECTION_ID()"))
    remaining = conn.execute(
        text(
            "SELECT (SELECT COUNT(*) FROM evidence_version WHERE reporting_unit_id = :u)"
            " + (SELECT COUNT(*) FROM score_frequency f JOIN evidence_version v"
            "    ON v.id = f.evidence_version_id WHERE v.reporting_unit_id = :u)"
            " + (SELECT COUNT(*) FROM evidence_submission WHERE reporting_unit_id = :u)"
            " + (SELECT COUNT(*) FROM eligibility_declaration WHERE reporting_unit_id = :u)"
        ),
        {"u": c.unit_id},
    ).scalar_one()
    assert remaining == 0


def test_purge_guard_failure_path(app_engine: Engine) -> None:
    """REV-022 DB-003-01: a rolled-back purge leaves no guard; another connection's guard
    does not enable deletes on this one."""
    with app_engine.connect() as setup:
        tx = setup.begin()
        c = seed.chain(setup)
        tx.commit()
    with app_engine.connect() as purger:
        tx = purger.begin()
        purger.execute(text("INSERT INTO purge_guard VALUES (CONNECTION_ID(), RANDOM_BYTES(16))"))
        purger.execute(text("DELETE FROM evidence_version WHERE id = :v"), {"v": c.version_id})
        tx.rollback()  # the purge fails midway
        assert purger.execute(text("SELECT COUNT(*) FROM purge_guard")).scalar_one() == 0
        purger.rollback()
        msg = refused(purger, "DELETE FROM evidence_version WHERE id = :v", {"v": c.version_id})
        assert "purge" in msg
        purger.rollback()
    with app_engine.connect() as other, app_engine.connect() as victim:
        other_tx = other.begin()
        other.execute(text("INSERT INTO purge_guard VALUES (CONNECTION_ID(), RANDOM_BYTES(16))"))
        msg = refused(victim, "DELETE FROM evidence_version WHERE id = :v", {"v": c.version_id})
        assert "purge" in msg
        other_tx.rollback()
        victim.rollback()
    with app_engine.connect() as check:
        assert (
            check.execute(
                text("SELECT COUNT(*) FROM evidence_version WHERE id = :v"), {"v": c.version_id}
            ).scalar_one()
            == 1
        )


def test_same_unit_links(conn: Connection) -> None:
    """DB-10: a version, its dataset and its submission share one unit; a submission cannot
    use another unit's declaration."""
    a = seed.chain(conn)
    b = seed.chain(conn)
    msg = refused(
        conn,
        "INSERT INTO evidence_version (dataset_id, instrument_id, reporting_unit_id, version_no,"
        " revision_no, submission_id, max_score, n_valid, capped_count, floored_count,"
        " rules_version, created_at) VALUES (:d, :i, :u, 2, :r, :s, 10, 1, 0, 0, 'x',"
        " UTC_TIMESTAMP(6))",
        {
            "d": a.dataset_id,
            "i": a.instrument_id,
            "u": a.unit_id,
            "r": a.revision_no,
            "s": b.submission_id,
        },
    )
    assert "foreign key" in msg.lower()
    msg = refused(
        conn,
        "INSERT INTO evidence_submission (reporting_unit_id, instrument_id, revision_no,"
        " file_format, payload_schema_version, fingerprint, classification, declined_items,"
        " eligibility_declaration_id, submitted_by, submitted_at) VALUES (:u, :i, :r, 'manual',"
        " 1, RANDOM_BYTES(32), 'new', JSON_ARRAY(), :d, :by, UTC_TIMESTAMP(6))",
        {
            "u": a.unit_id,
            "i": a.instrument_id,
            "r": a.revision_no,
            "d": b.declaration_id,
            "by": a.user_id,
        },
    )
    assert "foreign key" in msg.lower()


def test_eligibility_below_five_cannot_be_stored(conn: Connection) -> None:
    c = seed.chain(conn)
    msg = refused(
        conn,
        "INSERT INTO eligibility_declaration (reporting_unit_id, version_no, revision_no, basis,"
        " eligible_count, declared_by, declared_at) VALUES (:u, 2, :r, 'declared', 4, :by,"
        " UTC_TIMESTAMP(6))",
        {"u": c.unit_id, "r": c.revision_no, "by": c.user_id},
    )
    assert "ck_eligibility_declaration_min5" in msg


def test_withheld_record_has_no_count_columns(conn: Connection) -> None:
    """AC-15.1: no count, score or N column exists on the withheld record."""
    columns = set(
        conn.execute(
            text(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = :s "
                "AND table_name = 'withheld_record'"
            ),
            {"s": TEST_DB},
        ).scalars()
    )
    assert columns == {
        "id",
        "reporting_unit_id",
        "reason",
        "instrument_names",
        "recorded_by",
        "recorded_at",
        "purge_id",
    }


# --- Instrument and component identity (DB-11) -----------------------------------------------


def test_instrument_identity_rules(conn: Connection) -> None:
    c = seed.chain(conn)
    base = (
        "INSERT INTO instrument (reporting_unit_id, course_id, source, external_id, user_key,"
        " created_at) VALUES (:u, :c, :src, :ext, :key, UTC_TIMESTAMP(6))"
    )
    p = {"u": c.unit_id, "c": c.course_id}
    assert refused(conn, base, {**p, "src": "external", "ext": None, "key": None})
    assert refused(conn, base, {**p, "src": "canvas", "ext": "123", "key": "x"})
    assert refused(conn, base, {**p, "src": "external", "ext": None, "key": "   "})
    # Same unit and key (case-insensitive collation): one instrument.
    assert "Duplicate" in refused(
        conn, base, {**p, "src": "external", "ext": None, "key": "exam 1"}
    )
    assert "rows are immutable" in refused(
        conn, "UPDATE instrument SET user_key = 'Exam 2' WHERE id = :i", {"i": c.instrument_id}
    )


def test_component_replacement(conn: Connection) -> None:
    """REV-020 DB-001-03, REV-021 DB-002-02: retire first, then insert the replacement."""
    c = seed.chain(conn)
    assert "only title" in refused(
        conn, "UPDATE component SET level = 'item' WHERE id = :i", {"i": c.component_id}
    )
    insert_new = (
        "INSERT INTO component (instrument_id, reporting_unit_id, course_id,"
        " component_key, level, component_type, title, replaces_component_id)"
        " VALUES (:i, :u, :c, 'total', 'item', 'question', 'Total', :old)"
    )
    params = {"i": c.instrument_id, "u": c.unit_id, "c": c.course_id, "old": c.component_id}
    # Reverse order fails: the old component is still current.
    assert "retired" in refused(conn, insert_new, params)
    conn.execute(
        text("UPDATE component SET retired_at = UTC_TIMESTAMP(6) WHERE id = :i"),
        {"i": c.component_id},
    )
    conn.execute(text(insert_new), params)
    current = conn.execute(
        text("SELECT COUNT(*) FROM component WHERE instrument_id = :i AND current_key = 'total'"),
        {"i": c.instrument_id},
    ).scalar_one()
    assert current == 1
    assert "set once" in refused(
        conn,
        "UPDATE component SET retired_at = UTC_TIMESTAMP(6) - INTERVAL 1 DAY WHERE id = :i",
        {"i": c.component_id},
    )
    # A component is replaced at most once.
    assert refused(conn, insert_new, params)


def test_component_maps_only_to_a_clo_of_its_course(conn: Connection) -> None:
    """DB-05."""
    a = seed.chain(conn)
    b = seed.chain(conn)
    other_clo = seed.insert(
        conn,
        "INSERT INTO clo (course_id, created_at) VALUES (:c, UTC_TIMESTAMP(6))",
        {"c": b.course_id},
    )
    msg = refused(
        conn,
        "INSERT INTO component_clo_mapping (component_id, clo_id, course_id) "
        "VALUES (:comp, :clo, :c)",
        {"comp": a.component_id, "clo": other_clo, "c": a.course_id},
    )
    assert "foreign key" in msg.lower()


# --- Organization, terms, curriculum ------------------------------------------------------------


def test_department_must_be_under_a_college(conn: Connection) -> None:
    c = seed.chain(conn)
    assert "under a college" in refused(
        conn,
        "INSERT INTO org_unit (unit_type, code, name, parent_id) VALUES ('department', :c, 'x',"
        " :p)",
        {"c": f"D{seed.tag()}", "p": c.department_id},
    )
    assert "under a college" in refused(
        conn,
        "INSERT INTO org_unit (unit_type, code, name) VALUES ('department', :c, 'x')",
        {"c": f"D{seed.tag()}"},
    )


def test_session_is_one_level_only(conn: Connection) -> None:
    c = seed.chain(conn)
    session = seed.insert(
        conn,
        "INSERT INTO term (parent_term_id, code, name, term_type, academic_year, start_date,"
        " end_date) VALUES (:p, :c, 'Session', 'session', '2025-2026', '2025-08-25', '2025-10-15')",
        {"p": c.term_id, "c": f"S{seed.tag()}"},
    )
    assert "one level" in refused(
        conn,
        "INSERT INTO term (parent_term_id, code, name, term_type, academic_year, start_date,"
        " end_date) VALUES (:p, :c, 'Nested', 'session', '2025-2026', '2025-08-25', '2025-10-15')",
        {"p": session, "c": f"S{seed.tag()}"},
    )


def test_term_sequence_frozen_once_active(conn: Connection) -> None:
    term_id, seq = seed.term(conn, status="planned")
    conn.execute(text("UPDATE term SET sequence = :s WHERE id = :t"), {"s": seq + 1, "t": term_id})
    conn.execute(text("UPDATE term SET status = 'active' WHERE id = :t"), {"t": term_id})
    assert "cannot change" in refused(
        conn, "UPDATE term SET sequence = :s WHERE id = :t", {"s": seq + 2, "t": term_id}
    )


def test_responsible_program_must_be_a_curriculum_program(conn: Connection) -> None:
    """AC-06.1: the responsible program is one whose curriculum includes the course."""
    a = seed.chain(conn)
    b = seed.chain(conn)
    conn.execute(
        text("UPDATE course SET responsible_program_id = :p WHERE id = :c"),
        {"p": a.program_id, "c": a.course_id},
    )
    msg = refused(
        conn,
        "UPDATE course SET responsible_program_id = :p WHERE id = :c",
        {"p": b.program_id, "c": a.course_id},
    )
    assert "foreign key" in msg.lower()


def test_section_group_same_course_and_term(conn: Connection) -> None:
    a = seed.chain(conn)
    b = seed.chain(conn)
    group = seed.insert(
        conn,
        "INSERT INTO section_group (course_id, term_id, label) VALUES (:c, :t, 'Combined shell')",
        {"c": b.course_id, "t": b.term_id},
    )
    msg = refused(
        conn,
        "UPDATE section SET section_group_id = :g WHERE id = :s",
        {"g": group, "s": a.section_id},
    )
    assert "foreign key" in msg.lower()


def test_one_break_glass_account(conn: Connection) -> None:
    conn.execute(
        text(
            "INSERT INTO user_account (username, display_name, is_break_glass,"
            " created_at, updated_at) VALUES (:u, 'BG', TRUE, UTC_TIMESTAMP(6),"
            " UTC_TIMESTAMP(6))"
        ),
        {"u": f"bg-{seed.tag()}"},
    )
    assert "Duplicate" in refused(
        conn,
        "INSERT INTO user_account (username, display_name, is_break_glass, created_at,"
        " updated_at) VALUES (:u, 'BG2', TRUE, UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))",
        {"u": f"bg-{seed.tag()}"},
    )


# --- Workflow ----------------------------------------------------------------------------------


def test_finalized_cycle_is_immutable(conn: Connection) -> None:
    c = seed.chain(conn)
    ua = seed.insert(
        conn,
        "INSERT INTO unit_assessment (reporting_unit_id, cycle_no, status, status_reason,"
        " finalized_by, finalized_at, finalized_revision_no) VALUES (:u, 1, 'finalized',"
        " 'N=4 mean=3.1234', :by, UTC_TIMESTAMP(6), :r)",
        {"u": c.unit_id, "by": c.user_id, "r": c.revision_no},
    )
    assert "immutable" in refused(
        conn, "UPDATE unit_assessment SET status = 'returned' WHERE id = :i", {"i": ua}
    )
    assert "only by the purge" in refused(
        conn, "UPDATE unit_assessment SET status_reason = NULL WHERE id = :i", {"i": ua}
    )
    conn.execute(
        text(
            "UPDATE unit_assessment SET reopened_by = :by, reopened_at ="
            " UTC_TIMESTAMP(6), reopen_reason = 'Correction' WHERE id = :i"
        ),
        {"by": c.user_id, "i": ua},
    )
    assert "set once" in refused(
        conn, "UPDATE unit_assessment SET reopen_reason = 'Other' WHERE id = :i", {"i": ua}
    )
    # The purge may clear both unit-linked reasons (§7.3).
    conn.execute(text("INSERT INTO purge_guard VALUES (CONNECTION_ID(), RANDOM_BYTES(16))"))
    conn.execute(
        text("UPDATE unit_assessment SET status_reason = NULL, reopen_reason = NULL WHERE id = :i"),
        {"i": ua},
    )
    conn.execute(text("DELETE FROM purge_guard WHERE connection_id = CONNECTION_ID()"))
    assert "cannot be deleted" in refused(
        conn, "DELETE FROM unit_assessment WHERE id = :i", {"i": ua}
    )


# --- Column catalogue (database design §11; AC-04.3, AC-06.4) ------------------------------


def test_column_catalogue_matches_schema(migrate_engine: Engine) -> None:
    import csv
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "schema" / "column_catalogue.csv"
    with path.open() as f:
        catalogue = {(r["table"], r["column"]): r["class"] for r in csv.DictReader(f)}
    with migrate_engine.connect() as conn:
        columns = conn.execute(
            text(
                "SELECT table_name, column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = :s AND table_name <> 'alembic_version'"
            ),
            {"s": TEST_DB},
        ).all()
    actual = {(t, c) for t, c, _ in columns}
    assert actual - catalogue.keys() == set(), "columns missing from the catalogue"
    assert catalogue.keys() - actual == set(), "catalogue entries without a column"
    # Free text and JSON can hold anything a user types: each must carry a reviewed class.
    unclassified = [
        f"{t}.{c}"
        for t, c, d in columns
        if d in {"text", "json"} and catalogue[(t, c)] == "structure"
    ]
    assert unclassified == []


def test_no_student_concept_in_schema(migrate_engine: Engine) -> None:
    """AC-04.3: no student entity or student identifier anywhere in the data model."""
    with migrate_engine.connect() as conn:
        names = (
            conn.execute(
                text(
                    "SELECT CONCAT(table_name, '.', column_name) FROM information_schema.columns "
                    "WHERE table_schema = :s AND (table_name LIKE '%student%' "
                    "OR column_name LIKE '%student%' OR column_name LIKE '%sis\\_%' "
                    "OR column_name LIKE '%canvas\\_user%')"
                ),
                {"s": TEST_DB},
            )
            .scalars()
            .all()
        )
    assert names == []
