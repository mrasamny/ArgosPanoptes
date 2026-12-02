"""Triggers of the baseline revision 0001 (database design §6.2, DB-08, DB-11).

Every protected table gets a BEFORE UPDATE and a BEFORE DELETE trigger:

- version tables refuse updates to result-affecting columns (descriptive columns
  may change) and refuse deletes;
- evidence tables refuse updates, and allow deletes only while the purge guard row
  of the current connection exists (transaction-scoped, REV-022 DB-003-01);
- the audit table refuses both (AC-34.2), in addition to the app account's privileges.
"""

from __future__ import annotations

GUARD = "EXISTS (SELECT 1 FROM purge_guard WHERE connection_id = CONNECTION_ID())"


def _signal(message: str) -> str:
    return f"SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '{message}'"


def _unchanged(columns: list[str]) -> str:
    return "\n      AND ".join(f"NEW.{c} <=> OLD.{c}" for c in columns)


TRIGGERS: list[tuple[str, str, str]] = []  # (trigger name, table, DDL)


def trigger(name: str, table: str, timing_event: str, body: str) -> None:
    TRIGGERS.append(
        (name, table, f"CREATE TRIGGER {name} {timing_event} ON {table}\nFOR EACH ROW\n{body}")
    )


def immutable_columns(table: str, columns: list[str]) -> None:
    """Refuse updates to the listed columns (the result-affecting ones)."""
    trigger(
        f"{table}_bu_immutable",
        table,
        "BEFORE UPDATE",
        f"""BEGIN
  IF NOT ({_unchanged(columns)}) THEN
    {_signal(f"{table}: result-affecting columns are immutable")};
  END IF;
END""",
    )


def refuse_update(table: str) -> None:
    trigger(
        f"{table}_bu_refuse",
        table,
        "BEFORE UPDATE",
        f"BEGIN\n  {_signal(f'{table}: rows are immutable')};\nEND",
    )


def refuse_delete(table: str) -> None:
    trigger(
        f"{table}_bd_refuse",
        table,
        "BEFORE DELETE",
        f"BEGIN\n  {_signal(f'{table}: rows cannot be deleted')};\nEND",
    )


def delete_only_in_purge(table: str) -> None:
    trigger(
        f"{table}_bd_purge_only",
        table,
        "BEFORE DELETE",
        f"""BEGIN
  IF NOT {GUARD} THEN
    {_signal(f"{table}: deleted only by the BR-R08 purge")};
  END IF;
END""",
    )


# --- Curriculum, outcome and mapping versions; settings; methodology --------------------
_EFF = ["version_no", "effective_from_term_id", "effective_from_seq", "revision_no"]

# Result-affecting columns of each version table, with its primary key, which manifests and
# other rows reference (REV-029 I0-004). The other columns are descriptive (§5).
IMMUTABLE_COLUMNS: dict[str, list[str]] = {
    "program_course_version": ["id", "program_course_id", *_EFF, "active", "requirement"],
    "clo_version": ["id", "clo_id", *_EFF, "change_class", "comparable_to_previous", "status"],
    "plo_version": ["id", "plo_id", *_EFF, "change_class", "comparable_to_previous", "status"],
    "clo_plo_mapping_version": [
        "id",
        "mapping_id",
        *_EFF,
        "active",
        "confirmation",
        "confirmed_clo_version_id",
    ],
    "plo_outcome_mapping_version": ["id", "mapping_id", *_EFF, "active"],
    "component_clo_mapping_version": ["id", "mapping_id", "version_no", "revision_no", "active"],
    "instrument_version": [
        "id",
        "instrument_id",
        "version_no",
        "revision_no",
        "evidence_type",
        "selection_mode",
        "group_graded",
    ],
    "methodology_version": [
        "id",
        "code",
        "approved_by_decision",
        "effective_from_term_id",
        "effective_from_seq",
        "created_at",
    ],
    "setting_value": [
        "id",
        "setting_key",
        "scope_type",
        "program_id",
        "plo_id",
        "clo_id",
        *_EFF,
        "value",
    ],
    "category_set": ["id", "program_id", *_EFF],
    "performance_category": ["category_set_id", "ordinal", "label", "lower_bound"],
}
for tbl, cols in IMMUTABLE_COLUMNS.items():
    immutable_columns(tbl, cols)
    refuse_delete(tbl)

# Eligibility declarations: immutable; deleted only by the purge (§6.2).
refuse_update("eligibility_declaration")
delete_only_in_purge("eligibility_declaration")

# --- Evidence: immutable; deleted only while the purge guard is present -------------------
for tbl in (
    "evidence_version",
    "score_frequency",
    "exclusion_count",
    "evidence_dataset",
    "evidence_submission",
):
    refuse_update(tbl)
    delete_only_in_purge(tbl)

# --- Identity rows (DB-11) ------------------------------------------------------------------
COMPONENT_FIXED_COLUMNS = [
    "id",
    "instrument_id",
    "reporting_unit_id",
    "course_id",
    "component_key",
    "level",
    "component_type",
    "replaces_component_id",
]

refuse_update("instrument")
refuse_delete("instrument")

trigger(
    "component_bu_immutable",
    "component",
    "BEFORE UPDATE",
    f"""BEGIN
  IF NOT ({_unchanged(COMPONENT_FIXED_COLUMNS)}) THEN
    {_signal("component: only title and retired_at may change")};
  END IF;
  IF NOT (OLD.retired_at <=> NEW.retired_at) AND OLD.retired_at IS NOT NULL THEN
    {_signal("component: retired_at is set once")};
  END IF;
END""",
)
refuse_delete("component")
trigger(
    "component_bi_replacement",
    "component",
    "BEFORE INSERT",
    f"""BEGIN
  IF NEW.replaces_component_id IS NOT NULL AND NOT EXISTS (
      SELECT 1 FROM component c
      WHERE c.id = NEW.replaces_component_id AND c.retired_at IS NOT NULL) THEN
    {_signal("component: a replacement must name a retired component")};
  END IF;
END""",
)

# --- Workflow: a finalized cycle is immutable apart from the reopen columns (set once)
# and the purge clearing the two unit-linked reasons (§5.8, §7.3) ---------------------------
FINALIZED_CYCLE_COLUMNS = [
    "id",
    "reporting_unit_id",
    "cycle_no",
    "status",
    "responsible_instructor_id",
    "submitted_by",
    "submitted_at",
    "finalized_by",
    "finalized_at",
    "finalized_revision_no",
]
trigger(
    "unit_assessment_bu_finalized",
    "unit_assessment",
    "BEFORE UPDATE",
    f"""BEGIN
  IF OLD.status = 'finalized' THEN
    IF NOT ({_unchanged(FINALIZED_CYCLE_COLUMNS)}) THEN
      {_signal("unit_assessment: a finalized cycle is immutable")};
    END IF;
    IF NOT (NEW.status_reason <=> OLD.status_reason)
       AND NOT (NEW.status_reason IS NULL AND {GUARD}) THEN
      {_signal("unit_assessment: status_reason of a finalized cycle is cleared only by the purge")};
    END IF;
    IF (OLD.reopened_by IS NOT NULL AND NOT (NEW.reopened_by <=> OLD.reopened_by))
       OR (OLD.reopened_at IS NOT NULL AND NOT (NEW.reopened_at <=> OLD.reopened_at)) THEN
      {_signal("unit_assessment: reopen columns are set once")};
    END IF;
    IF NOT (NEW.reopen_reason <=> OLD.reopen_reason) AND OLD.reopen_reason IS NOT NULL
       AND NOT (NEW.reopen_reason IS NULL AND {GUARD}) THEN
      {_signal("unit_assessment: reopen_reason is set once; cleared only by the purge")};
    END IF;
  END IF;
END""",
)
trigger(
    "unit_assessment_bd_finalized",
    "unit_assessment",
    "BEFORE DELETE",
    f"""BEGIN
  IF OLD.status = 'finalized' THEN
    {_signal("unit_assessment: a finalized cycle cannot be deleted")};
  END IF;
END""",
)

# --- Snapshots: no updates; deleted only in a BR-R08 reissue (§5.10) ------------------------
refuse_update("program_report_snapshot")
delete_only_in_purge("program_report_snapshot")

# --- Audit: append-only (AC-34.2), also enforced by privileges -------------------------------
refuse_update("audit_event")
refuse_delete("audit_event")

# --- Organization and terms (§5.3) -----------------------------------------------------------
for event in ("INSERT", "UPDATE"):
    trigger(
        f"org_unit_b{event[0].lower()}_parent",
        "org_unit",
        f"BEFORE {event}",
        f"""BEGIN
  IF NEW.unit_type = 'department' AND (NEW.parent_id IS NULL OR NOT EXISTS (
      SELECT 1 FROM org_unit p WHERE p.id = NEW.parent_id AND p.unit_type = 'college')) THEN
    {_signal("org_unit: a department must be placed under a college")};
  END IF;
END""",
    )
    trigger(
        f"term_b{event[0].lower()}_session_parent",
        "term",
        f"BEFORE {event}",
        f"""BEGIN
  IF NEW.parent_term_id IS NOT NULL AND NOT EXISTS (
      SELECT 1 FROM term p WHERE p.id = NEW.parent_term_id AND p.parent_term_id IS NULL) THEN
    {_signal("term: a session belongs to a term, one level only")};
  END IF;
END""",
    )

trigger(
    "term_bu_sequence",
    "term",
    "BEFORE UPDATE",
    f"""BEGIN
  IF NOT (NEW.sequence <=> OLD.sequence) AND OLD.status <> 'planned' THEN
    {_signal("term: sequence cannot change once the term is active or closed")};
  END IF;
END""",
)

# Tables whose rows are versions and must carry an immutability trigger (schema test).
VERSION_TABLES = {
    "program_course_version",
    "clo_version",
    "plo_version",
    "clo_plo_mapping_version",
    "plo_outcome_mapping_version",
    "component_clo_mapping_version",
    "instrument_version",
    "methodology_version",
    "setting_value",
    "category_set",
    "performance_category",
    "eligibility_declaration",
    "evidence_version",
}
