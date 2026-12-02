# Development Response to REV-029 — I-0 Follow-Up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-029-I-0.md` (2026-12-02; the report's own ID is I0-REV-003) |
| Response date | 2026-12-02 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-0-foundations` at `7b23f70` |
| Revised work | `backend/migrations/triggers_0001.py`; `backend/tests/db/test_triggers.py`; `I-0-REPORT.md` §12; `TRACEABILITY_MATRIX.md` §5.1; `PROJECT_STATUS.md` |
| Original review reports | Not modified. The owner renamed `REV-028-I-O.md` to `REV-028-I-0.md`, with the content unchanged; this commit records the rename. |

## 1. Summary

**The finding is accepted.** No owner decision is needed.

REV-029 says I0-004 was first raised in an intermediate review, I0-REV-002. That report is not in the repository and I have not seen it, so this is the first response to I0-004. The finding is clear enough to act on without it.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I0-004 Version primary keys remain editable (Medium) | Accepted | `id` is protected by every version table's immutability trigger, and tests attempt a key change on unreferenced rows | No |

## 2. Finding-by-Finding Response

### I0-004 — Version primary keys remain editable (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- The column lists of the ten version tables with an `id` key omitted `id`, and `test_triggers.py` deliberately excluded `id` when it compared the remaining columns with the descriptive list. That exclusion was my error.
- The app account holds UPDATE on these tables. A foreign key refuses a key change only when another row references the version. A snapshot manifest references versions inside JSON, which no foreign key protects. A renumbered version would therefore silently break reproduction (AC-28.2) and contradict DB-01, under which a version is never updated in place.

The other trigger families were checked for the same gap; none has it:
- the refuse-all triggers cover every column;
- `component` and finalized `unit_assessment` already list `id`;
- `performance_category`'s composite key (`category_set_id`, `ordinal`) was already protected.

**Correction.**

- `backend/migrations/triggers_0001.py`: `id` added to the protected columns of `program_course_version`, `clo_version`, `plo_version`, `clo_plo_mapping_version`, `plo_outcome_mapping_version`, `component_clo_mapping_version`, `instrument_version`, `methodology_version`, `setting_value` and `category_set`.
- **This amends baseline migration `0001` rather than adding `0003`.** I-0 is unmerged and no database has been deployed; CI and the tests build the schema from empty. A corrective migration would put a known defect into the permanent history for no benefit. Forward-only applies once a migration has reached `main`.
- **Your local development database needs a reset.** It was migrated before this change and keeps the old triggers until rebuilt (`make db-reset`; its data is synthetic). I did not run it, because it is a destructive operation.
- **Design conformance.** Database design §6.2 allows updates only to the descriptive columns listed in §5, and `id` is not one of them, so the correction brings the code into line with the approved design. The §6.2 example trigger omits `id`; it is described there as representative. This is recorded as a clarification in the increment report (plan §11.3), not as a design change.

**Verification (`backend/tests/db/test_triggers.py`, against the migrated MySQL 8.4 schema, as the app account).**

| Test | What it shows |
|---|---|
| `test_trigger_behaviour[<table>_bu_immutable]` | `id` is now one of the protected columns, each changed on its own and refused. The descriptive-column comparison no longer excludes `id`. |
| `test_version_primary_key_is_protected` (11 tables) | Every column of each version table's primary key, read from `information_schema`, is protected |
| `test_version_id_change_refused_on_an_unreferenced_row` (10 tables) | On a row that no foreign key references (checked from `information_schema`), changing `id` to a valid, unused value is refused with the trigger's own message. Fresh rows are used for `clo_version`, `category_set` and `methodology_version`, whose seeded rows are referenced. |
| Mutation check | Dropping `id` from `category_set`'s list fails all three tests for that table |

**Results.**
- Backend: 154 passed (72 trigger tests, previously 51).
- ruff, mypy `--strict`, import-linter: clean.
- The frontend is unchanged.

## 3. Owner Decisions Needed

None. One action: run `make db-reset` before using your local development database again.

## 4. Ready for Follow-Up Review

Yes. `impl/i-0-foundations`, at the commit that adds this response.
