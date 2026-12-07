# Development Response to REV-040 — I-7 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-040-I-7.md` (2026-12-07; the report's own ID is I7-REV-004) |
| Response date | 2026-12-07 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-7-reports` at `2076920` |
| Revised work | `backend/src/argos/api/reports.py`; `backend/tests/api/test_reports.py`; `I-7-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.8; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I7-005 (High): a discontinued program's report can be combined with visible course results | Accepted | The consistency calculation covers every program report the viewer may read, whatever the program's current status | No (D-129 governs) |

## 2. I7-005 — A discontinued program's report can be combined with visible course results (High)

**Classification: Accepted.**

**Rationale.** The review is correct. `_hidden_courses()` enumerated only programs whose current status is `active`. The program report route and `report.program.view` impose no such restriction, and a discontinued program's report must stay readable for its historical results. After the CS program was discontinued, its report still hid CSC 310 and CSC 320, but the CSC 310 course report no longer counted that program. It therefore showed N 12, mean 3.00, and (206 − 160 − 36)/(56 − 40 − 12) = 2.50 recovered CSC 320. D-129 requires consistency across every report the viewer may read, so no owner ruling is needed.

**Correction** (`api/reports.py`). `_hidden_courses()` now considers every program, whatever its current status, and keeps each one whose report the viewer is authorized to read. This is the same authorization check the program report route applies.

**Not changed.** The report filter bar (`/reports/scope`) still lists active programs only. It is a convenience list: it neither reveals values nor limits what the consistency calculation covers. The other `status = 'active'` conditions in resolution and reporting concern CLO and PLO versions, not program status.

**Verification.** `test_ac_15_4_31_1_31_2_and_22_3_…` now follows the review's scenario as the restricted Director:
1. after finalization, the CS program is discontinued through the program API;
2. its program report still returns the PLO total 3.68 (N 56);
3. the CSC 310 course report still shows "Suppressed to protect a small group", and CSC 320's shows "Suppressed (fewer than 5 observations)".

The extended test fails against `2076920` (CSC 310's card was visible) and passes now.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **403 passed** (1 extended) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend | Unchanged |
| CI | **Passed:** run 47812782574 at `2cb26ee` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

None. The correction applies D-129 as decided.
