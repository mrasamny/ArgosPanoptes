# Development Response to REV-042 — I-8 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-042-I-8.md` (2026-12-07) |
| Response date | 2026-12-07 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-8-workflow` at `90d5800` |
| Revised work | `backend/src/argos/workflow/snapshots.py`; `backend/tests/api/test_workflow.py`; `I-8-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.9; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The review confirms that I8-001, I8-002 and I8-003 are resolved, and recommends approval subject to one Low finding. **That finding is accepted and corrected.** No owner decision is needed.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I8-004 (Low): a renamed period changes a snapshot's displayed label | Accepted | Snapshot summaries read the period name recorded in the manifest | No |

## 2. Finding-by-Finding Response

### I8-004 — A renamed period changes a historical snapshot's displayed label (Low)

**Classification: Accepted.**

**Rationale.** The snapshot summary joined the `period` table and returned its current name. Periods can be renamed, so a rename changed the heading and list entry of an immutable report, although the manifest kept the original name. The snapshot page states that names are shown as finalized, so the label must come from the snapshot itself.

**Correction** (`snapshots.py`, `_SNAPSHOTS`). The summary's `period` is read from the manifest (`$.period.name`), and the join to `period` is removed. This one query serves the finalized-report list, the snapshot page and the finalize response. `period_id` is unchanged and still identifies the period. Calculated results were never affected.

**Verification.** `test_i8_004_a_renamed_period_keeps_the_finalized_name`: a report is finalized, its period is renamed through the API, and both the list entry and the snapshot page still show the finalized name. Before the correction, the list showed the new name.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **420 passed** (1 new) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend | Unchanged (70 passed) |
| CI | **Passed:** run 47861094121 at `a6a7788` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

None.

The optional clarification remains open: whether an Administrator acting as the BR-R15 fallback may also return an assessment. As the review notes, it does not affect approval.
