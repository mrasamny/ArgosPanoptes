"""Behaviour of every trigger in the baseline schema (database design §6.2 and §15,
"each trigger refuses its forbidden update and delete"; REV-028 I0-003).

One test case per trigger, chosen by the trigger's name: a trigger without a case fails
`test_trigger_behaviour`. Every statement runs as the app account, inside a transaction
that is rolled back, against the schema built by the real migrations.

- Immutable columns are checked one at a time. The new value is NULL (or 1 where the
  column is NULL): MySQL runs BEFORE triggers ahead of NOT NULL, CHECK and foreign-key
  checks, so the trigger's refusal is what the test sees.
- Each exception the design allows is exercised too: descriptive columns stay editable,
  purge-guarded deletes pass, a component is retired once, a finalized cycle is reopened
  once, and the purge clears the two unit-linked reasons.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest
from sqlalchemy import Connection, Engine, text

from migrations.triggers_0001 import (
    COMPONENT_FIXED_COLUMNS,
    FINALIZED_CYCLE_COLUMNS,
    IMMUTABLE_COLUMNS,
    TRIGGERS,
)
from tests.db import seed
from tests.db.test_schema import refused

pytestmark = pytest.mark.db

IMMUTABLE = "result-affecting columns are immutable"
ROWS_IMMUTABLE = "rows are immutable"
NO_DELETE = "rows cannot be deleted"
PURGE_ONLY = "deleted only by the BR-R08 purge"

# Descriptive columns, as database design §5 lists them; every other column is refused.
DESCRIPTIVE: dict[str, dict[str, object]] = {
    "clo_version": {"code": "CLO 1a", "description": "Corrected wording"},
    "plo_version": {"code": "PLO 1a", "title": "Corrected title", "description": "Corrected"},
    "instrument_version": {
        "name": "Exam 1 (corrected)",
        "instrument_type": "quiz",
        "assessment_date": "2025-10-02",
        "max_score": 50,
    },
}

# Delete order of a purge (children first), for the guarded-delete exception path.
PURGE_ORDER = [
    "score_frequency",
    "exclusion_count",
    "evidence_version",
    "evidence_dataset",
    "evidence_submission",
    "eligibility_declaration",
]


def _where(row: dict[str, object]) -> str:
    return " AND ".join(f"{k} = :{k}" for k in row)


def _columns(conn: Connection, table: str) -> list[str]:
    """Stored, non-generated columns of a table."""
    return list(
        conn.execute(
            text(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = DATABASE()"
                " AND table_name = :t AND extra NOT LIKE '%GENERATED%' ORDER BY ordinal_position"
            ),
            {"t": table},
        ).scalars()
    )


ALT_FOR_NULL = {
    "datetime": "'2020-01-01'",
    "date": "'2020-01-01'",
    "varchar": "'x'",
    "text": "'x'",
    "json": "JSON_OBJECT()",
    "binary": "0x00",
    "varbinary": "0x00",
}


def _changed(conn: Connection, table: str, column: str) -> str:
    """An assignment that changes the column: to NULL, or from NULL to a value of its type."""
    data_type = conn.execute(
        text(
            "SELECT data_type FROM information_schema.columns WHERE table_schema = DATABASE()"
            " AND table_name = :t AND column_name = :c"
        ),
        {"t": table, "c": column},
    ).scalar_one()
    alt = ALT_FOR_NULL.get(str(data_type).lower(), "1")
    return f"{column} = CASE WHEN {column} IS NULL THEN {alt} ELSE NULL END"


def _update(conn: Connection, table: str, row: dict[str, object], assignment: str) -> int:
    sql = f"UPDATE {table} SET {assignment} WHERE {_where(row)}"
    return int(conn.execute(text(sql), row).rowcount)


def _refuse_each_column(
    conn: Connection, table: str, row: dict[str, object], columns: list[str], message: str
) -> None:
    for column in columns:
        msg = refused(
            conn, f"UPDATE {table} SET {_changed(conn, table, column)} WHERE {_where(row)}", row
        )
        assert message in msg, f"{table}.{column}: {msg}"


def _guard(conn: Connection) -> None:
    conn.execute(text("INSERT INTO purge_guard VALUES (CONNECTION_ID(), RANDOM_BYTES(16))"))


def _unguard(conn: Connection) -> None:
    conn.execute(text("DELETE FROM purge_guard WHERE connection_id = CONNECTION_ID()"))


# --- Families of triggers --------------------------------------------------------------------


def version_update(conn: Connection, p: seed.Protected, table: str) -> None:
    row = p.rows[table]
    immutable = IMMUTABLE_COLUMNS[table]
    _refuse_each_column(conn, table, row, immutable, IMMUTABLE)
    descriptive = set(_columns(conn, table)) - set(immutable)
    assert descriptive == set(DESCRIPTIVE.get(table, {})), "descriptive columns differ from §5"
    for column, value in DESCRIPTIVE.get(table, {}).items():
        n = int(
            conn.execute(
                text(f"UPDATE {table} SET {column} = :new_value WHERE {_where(row)}"),
                {**row, "new_value": value},
            ).rowcount
        )
        assert n == 1, f"{table}.{column} should be editable"


def refuse_all_updates(conn: Connection, p: seed.Protected, table: str) -> None:
    row = p.rows[table]
    _refuse_each_column(conn, table, row, _columns(conn, table), ROWS_IMMUTABLE)


def refuse_delete(conn: Connection, p: seed.Protected, table: str) -> None:
    row = p.rows[table]
    sql = f"DELETE FROM {table} WHERE {_where(row)}"
    assert NO_DELETE in refused(conn, sql, row)
    _guard(conn)  # not even a purge deletes these rows
    assert NO_DELETE in refused(conn, sql, row)
    _unguard(conn)


def purge_only_delete(conn: Connection, p: seed.Protected, table: str) -> None:
    row = p.rows[table]
    sql = f"DELETE FROM {table} WHERE {_where(row)}"
    assert PURGE_ONLY in refused(conn, sql, row)
    _guard(conn)
    if table in PURGE_ORDER:
        version = {"v": p.chain.version_id}
        for earlier in PURGE_ORDER[: PURGE_ORDER.index(table)]:
            if earlier in ("score_frequency", "exclusion_count"):
                conn.execute(text(f"DELETE FROM {earlier} WHERE evidence_version_id = :v"), version)
            else:
                conn.execute(
                    text(f"DELETE FROM {earlier} WHERE reporting_unit_id = :u"),
                    {"u": p.chain.unit_id},
                )
    assert int(conn.execute(text(sql), row).rowcount) == 1
    _unguard(conn)


# --- Triggers with their own rules -----------------------------------------------------------


def audit_update(conn: Connection, p: seed.Protected, migrate: Engine) -> None:
    assert "command denied" in refused(conn, "UPDATE audit_event SET action = 'x'")
    with migrate.connect() as m:  # holds UPDATE, so only the trigger refuses
        m.begin()
        audit = seed.insert(
            m,
            "INSERT INTO audit_event (occurred_at, actor_kind, action, entity_type, entity_id,"
            " request_id) VALUES (UTC_TIMESTAMP(6), 'system', 'test', 'x', '1', UUID())",
        )
        _refuse_each_column(
            m, "audit_event", {"id": audit}, _columns(m, "audit_event"), ROWS_IMMUTABLE
        )
        m.rollback()


def audit_delete(conn: Connection, p: seed.Protected, migrate: Engine) -> None:
    assert "command denied" in refused(conn, "DELETE FROM audit_event")
    with migrate.connect() as m:
        m.begin()
        audit = seed.insert(
            m,
            "INSERT INTO audit_event (occurred_at, actor_kind, action, entity_type, entity_id,"
            " request_id) VALUES (UTC_TIMESTAMP(6), 'system', 'test', 'x', '1', UUID())",
        )
        assert NO_DELETE in refused(m, "DELETE FROM audit_event WHERE id = :id", {"id": audit})
        m.rollback()


def component_update(conn: Connection, p: seed.Protected) -> None:
    row = p.rows["component"]
    _refuse_each_column(conn, "component", row, COMPONENT_FIXED_COLUMNS, "only title")
    assert _update(conn, "component", row, "title = 'Total score'") == 1
    assert _update(conn, "component", row, "retired_at = UTC_TIMESTAMP(6)") == 1
    for assignment in ("retired_at = NULL", "retired_at = '2020-01-01'"):
        assert "set once" in refused(conn, f"UPDATE component SET {assignment} WHERE id = :id", row)


def component_insert(conn: Connection, p: seed.Protected) -> None:
    c = p.chain
    sql = (
        "INSERT INTO component (instrument_id, reporting_unit_id, course_id, component_key,"
        " level, component_type, title, replaces_component_id)"
        " VALUES (:i, :u, :c, 'total', 'item', 'question', 'Total', :old)"
    )
    params = {"i": c.instrument_id, "u": c.unit_id, "c": c.course_id, "old": c.component_id}
    assert "must name a retired component" in refused(conn, sql, params)
    conn.execute(
        text("UPDATE component SET retired_at = UTC_TIMESTAMP(6) WHERE id = :id"),
        {"id": c.component_id},
    )
    conn.execute(text(sql), params)


def _open_cycle(conn: Connection, p: seed.Protected) -> dict[str, object]:
    cycle = seed.insert(
        conn,
        "INSERT INTO unit_assessment (reporting_unit_id, cycle_no, status, status_reason)"
        " VALUES (:u, 2, 'in_progress', 'Synthetic reason')",
        {"u": p.chain.unit_id},
    )
    return {"id": cycle}


def unit_assessment_update(conn: Connection, p: seed.Protected) -> None:
    row = p.rows["unit_assessment"]
    by = {"by": p.chain.user_id}
    _refuse_each_column(conn, "unit_assessment", row, FINALIZED_CYCLE_COLUMNS, "immutable")
    for assignment in ("status_reason = 'Other'", "status_reason = NULL"):
        assert "only by the purge" in refused(
            conn, f"UPDATE unit_assessment SET {assignment} WHERE id = :id", row
        )
    # The reopen columns are set once.
    conn.execute(
        text(
            "UPDATE unit_assessment SET reopened_by = :by, reopened_at = UTC_TIMESTAMP(6),"
            " reopen_reason = 'Correction' WHERE id = :id"
        ),
        {**row, **by},
    )
    for assignment in (
        "reopened_by = NULL",
        "reopened_at = UTC_TIMESTAMP(6) + INTERVAL 1 DAY",
        "reopen_reason = 'Other'",
        "reopen_reason = NULL",
    ):
        assert "set once" in refused(
            conn, f"UPDATE unit_assessment SET {assignment} WHERE id = :id", row
        )
    # The purge clears both unit-linked reasons and nothing else.
    _guard(conn)
    assert "immutable" in refused(
        conn, "UPDATE unit_assessment SET status = 'returned' WHERE id = :id", row
    )
    assert "only by the purge" in refused(
        conn, "UPDATE unit_assessment SET status_reason = 'Other' WHERE id = :id", row
    )
    assert _update(conn, "unit_assessment", row, "status_reason = NULL, reopen_reason = NULL") == 1
    _unguard(conn)
    # A cycle that is not finalized can change freely.
    open_row = _open_cycle(conn, p)
    assert (
        _update(conn, "unit_assessment", open_row, "status = 'submitted', status_reason = NULL")
        == 1
    )


def unit_assessment_delete(conn: Connection, p: seed.Protected) -> None:
    row = p.rows["unit_assessment"]
    assert "cannot be deleted" in refused(conn, "DELETE FROM unit_assessment WHERE id = :id", row)
    open_row = _open_cycle(conn, p)
    assert (
        int(conn.execute(text("DELETE FROM unit_assessment WHERE id = :id"), open_row).rowcount)
        == 1
    )


def org_unit_insert(conn: Connection, p: seed.Protected) -> None:
    sql = (
        "INSERT INTO org_unit (unit_type, code, name, parent_id) VALUES ('department', :c, 'x', :p)"
    )
    for parent in (None, p.chain.department_id):
        assert "under a college" in refused(conn, sql, {"c": f"D{seed.tag()}", "p": parent})
    conn.execute(text(sql), {"c": f"D{seed.tag()}", "p": p.chain.college_id})


def org_unit_update(conn: Connection, p: seed.Protected) -> None:
    row = p.rows["org_unit"]
    other_dept = seed.insert(
        conn,
        "INSERT INTO org_unit (unit_type, code, name, parent_id)"
        " VALUES ('department', :c, 'x', :p)",
        {"c": f"D{seed.tag()}", "p": p.chain.college_id},
    )
    for parent in ("NULL", str(other_dept)):
        assert "under a college" in refused(
            conn, f"UPDATE org_unit SET parent_id = {parent} WHERE id = :id", row
        )
    other_college = seed.insert(
        conn,
        "INSERT INTO org_unit (unit_type, code, name) VALUES ('college', :c, 'x')",
        {"c": f"C{seed.tag()}"},
    )
    assert _update(conn, "org_unit", row, f"parent_id = {other_college}") == 1
    # Colleges have no placement rule.
    assert _update(conn, "org_unit", {"id": p.chain.college_id}, "name = 'Renamed college'") == 1


def _session_of(conn: Connection, term_id: int) -> int:
    return seed.insert(
        conn,
        "INSERT INTO term (parent_term_id, code, name, term_type, academic_year, start_date,"
        " end_date) VALUES (:p, :c, 'Session', 'session', '2025-2026', '2025-08-25', '2025-10-15')",
        {"p": term_id, "c": f"S{seed.tag()}"},
    )


def term_insert(conn: Connection, p: seed.Protected) -> None:
    session = _session_of(conn, p.chain.term_id)  # a session under a term is allowed
    assert "one level" in refused(
        conn,
        "INSERT INTO term (parent_term_id, code, name, term_type, academic_year, start_date,"
        " end_date) VALUES (:p, :c, 'Nested', 'session', '2025-2026', '2025-08-25', '2025-10-15')",
        {"p": session, "c": f"S{seed.tag()}"},
    )


def term_update_parent(conn: Connection, p: seed.Protected) -> None:
    session = _session_of(conn, p.chain.term_id)
    other_session = _session_of(conn, p.chain.term_id)
    assert "one level" in refused(
        conn,
        "UPDATE term SET parent_term_id = :p WHERE id = :id",
        {"p": other_session, "id": session},
    )
    other_term, _ = seed.term(conn)
    assert _update(conn, "term", {"id": session}, f"parent_term_id = {other_term}") == 1


def term_update_sequence(conn: Connection, p: seed.Protected) -> None:
    term_id, seq = seed.term(conn, status="planned")
    assert _update(conn, "term", {"id": term_id}, f"sequence = {seq + 1}") == 1
    for status in ("active", "closed"):
        conn.execute(text("UPDATE term SET status = :s WHERE id = :t"), {"s": status, "t": term_id})
        assert "cannot change" in refused(
            conn, "UPDATE term SET sequence = :s WHERE id = :t", {"s": seq + 2, "t": term_id}
        )


SPECIFIC: dict[str, Callable[[Connection, seed.Protected], None]] = {
    "component_bu_immutable": component_update,
    "component_bi_replacement": component_insert,
    "unit_assessment_bu_finalized": unit_assessment_update,
    "unit_assessment_bd_finalized": unit_assessment_delete,
    "org_unit_bi_parent": org_unit_insert,
    "org_unit_bu_parent": org_unit_update,
    "term_bi_session_parent": term_insert,
    "term_bu_session_parent": term_update_parent,
    "term_bu_sequence": term_update_sequence,
}


@pytest.mark.parametrize(("name", "table"), [(n, t) for n, t, _ in TRIGGERS])
def test_trigger_behaviour(conn: Connection, migrate_engine: Engine, name: str, table: str) -> None:
    p = seed.protected(conn)
    if table == "audit_event":
        (audit_update if name.endswith("_bu_refuse") else audit_delete)(conn, p, migrate_engine)
    elif name in SPECIFIC:
        SPECIFIC[name](conn, p)
    elif name == f"{table}_bu_immutable" and table in IMMUTABLE_COLUMNS:
        version_update(conn, p, table)
    elif name == f"{table}_bu_refuse":
        refuse_all_updates(conn, p, table)
    elif name == f"{table}_bd_refuse":
        refuse_delete(conn, p, table)
    elif name == f"{table}_bd_purge_only":
        purge_only_delete(conn, p, table)
    else:
        pytest.fail(f"trigger {name} has no behaviour test")


def test_every_protected_table_has_a_seeded_row(conn: Connection) -> None:
    """The fixture covers every table that carries an update or delete trigger."""
    tables = {t for n, t, _ in TRIGGERS if "_bu_" in n or "_bd_" in n}
    p = seed.protected(conn)
    assert tables <= set(p.rows)
    for table in tables:
        n = conn.execute(
            text(f"SELECT COUNT(*) FROM {table} WHERE {_where(p.rows[table])}"), p.rows[table]
        ).scalar_one()
        assert n == 1, table


# --- Primary keys (REV-029 I0-004) ------------------------------------------------------------


def _primary_key(conn: Connection, table: str) -> set[str]:
    return set(
        conn.execute(
            text(
                "SELECT column_name FROM information_schema.key_column_usage"
                " WHERE table_schema = DATABASE() AND table_name = :t"
                " AND constraint_name = 'PRIMARY'"
            ),
            {"t": table},
        ).scalars()
    )


def _references_to(conn: Connection, table: str, key: int) -> int:
    """Rows in other tables whose foreign keys point at this row's id."""
    refs = conn.execute(
        text(
            "SELECT table_name, column_name FROM information_schema.key_column_usage"
            " WHERE table_schema = DATABASE() AND referenced_table_name = :t"
            " AND referenced_column_name = 'id'"
        ),
        {"t": table},
    ).all()
    return sum(
        int(conn.execute(text(f"SELECT COUNT(*) FROM {t} WHERE {c} = :k"), {"k": key}).scalar_one())
        for t, c in refs
    )


@pytest.mark.parametrize("table", sorted(IMMUTABLE_COLUMNS))
def test_version_primary_key_is_protected(conn: Connection, table: str) -> None:
    """Every column of a version table's primary key is protected by its trigger."""
    assert _primary_key(conn, table) <= set(IMMUTABLE_COLUMNS[table])


@pytest.mark.parametrize(
    "table", sorted(t for t in IMMUTABLE_COLUMNS if t != "performance_category")
)
def test_version_id_change_refused_on_an_unreferenced_row(conn: Connection, table: str) -> None:
    """A key change is refused by the trigger itself, not only by a referencing foreign key:
    the row has no references, and the new key is a valid, unused value."""
    p = seed.protected(conn)
    c = p.chain
    eff = {"t": c.term_id, "s": c.term_seq, "r": c.revision_no}
    # The seeded rows of these tables are referenced by other seeded rows; use fresh ones.
    fresh = {
        "clo_version": (
            "INSERT INTO clo_version (clo_id, version_no, effective_from_term_id,"
            " effective_from_seq, revision_no, change_class, status, code, description)"
            " VALUES (:clo, 1, :t, :s, :r, 'initial', 'active', 'CLO 2', 'Unreferenced')"
        ),
        "category_set": (
            "INSERT INTO category_set (program_id, version_no, effective_from_term_id,"
            " effective_from_seq, revision_no) VALUES (:p, 2, :t, :s, :r)"
        ),
        "methodology_version": (
            "INSERT INTO methodology_version (code, approved_by_decision, effective_from_term_id,"
            " effective_from_seq, created_at) VALUES (:code, 'D-000', :t, :s, UTC_TIMESTAMP(6))"
        ),
    }
    if table in fresh:
        clo = seed.insert(
            conn,
            "INSERT INTO clo (course_id, created_at) VALUES (:c, UTC_TIMESTAMP(6))",
            {"c": c.course_id},
        )
        params = {**eff, "clo": clo, "p": c.program_id, "code": f"U-{seed.tag()}"}
        row_id = seed.insert(conn, fresh[table], params)
    else:
        row_id = int(p.rows[table]["id"])  # type: ignore[call-overload]
    assert _references_to(conn, table, row_id) == 0
    unused = int(conn.execute(text(f"SELECT MAX(id) + 1000 FROM {table}")).scalar_one())
    msg = refused(
        conn, f"UPDATE {table} SET id = :new WHERE id = :id", {"new": unused, "id": row_id}
    )
    assert IMMUTABLE in msg
