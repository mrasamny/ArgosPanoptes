# Development Response to REV-037 — I-7 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-037-I-7.md` (2026-12-06; the report's own ID is I7-REV-001) |
| Response date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-7-reports` at `9184f37` |
| Revised work | `backend/src/argos/reporting/reports.py`; `backend/src/argos/reporting/visibility.py`; `backend/src/argos/api/reports.py` (the diagnostic schema); `backend/tests/api/test_reports.py`; `frontend/src/reports/ResultCardView.tsx`; the OpenAPI document and types; `I-7-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.8; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**All three findings are accepted and corrected.** No owner decision is needed. D-128 is unchanged.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I7-001 The diagnostic reveals a suppressed CLO result (High) | Accepted | One hidden-CLO set for the trace and the diagnostic; the diagnostic is withheld when a single hidden CLO could be derived from it | No |
| I7-002 The PLO diagnostic can use evidence that does not reach the PLO (High) | Accepted | The diagnostic's CLO pools and "evidence collected" use only evidence whose own unit's path reaches the PLO | No |
| I7-003 A later discontinuation can erase a finalized CLO from official reports (High) | Accepted | Report metadata is read at the report revision; a CLO or PLO the read evidence reaches is always reported | No |

Each new test fails against the reviewed code and passes after the correction.

## 2. Finding-by-Finding Response

### I7-001 — Privacy: the diagnostic reveals a suppressed CLO result (High)

**Classification: Accepted.**

**Rationale.** The diagnostic is the unweighted mean of its CLO rows. Hiding one row's value while showing the mean and the other rows lets anyone recover it. The reviewer's example: with two CLOs, a visible 4.00 and a diagnostic of 3.00, the hidden CLO is 2 × 3.00 − 4.00 = 2.00. Rows were also suppressed independently of the trace, so the two could hide different complements.

**Correction** (`visibility.py`):
- The hidden CLO set is computed once per PLO, over the restricted CLO nodes:
  - nodes of a suppressed course;
  - nodes below 5 observations;
  - when exactly one node would be hidden, the smallest other restricted node with observations, as its complement.
- The same CLOs are hidden in the trace and in the diagnostic rows, with the same reasons.
- When exactly one *assessed* CLO is hidden, so no restricted complement exists, the diagnostic's value, difference and flag are withheld as well and labelled "Suppressed to protect a small group". The screen shows that label.
- With two or more hidden CLOs, only their combined mean can be derived, the same protection AC-31.1 gives courses.

**Verification.** `test_i7_001_the_diagnostic_never_reveals_a_suppressed_clo`. A CS Director is full-detail for CSC 201 (4.00, N 10) and restricted for a Mathematics-responsible course in CS's curriculum (2.00, N 4).
- **One hidden CLO:** the restricted CLO's row and trace node are suppressed, and the diagnostic's value, difference and flag are withheld. The full-detail viewer still sees the diagnostic 3.00.
- **Two hidden CLOs:** after a second restricted CLO is added, both rows are hidden and the diagnostic is shown.

**Relation to D-128.** In this mixed view, the PLO total and its pooled distribution remain visible, as AC-31.1 requires. A viewer full-detail for every other course can therefore still subtract them, which is the limitation the owner accepted in D-128. The correction closes the separate disclosure through the diagnostic, which the reviewer identified.

### I7-002 — The PLO diagnostic can use evidence that does not reach the PLO (High)

**Classification: Accepted.**

**Rationale.** Official PLO evidence was path-checked per unit at its own revision, but the diagnostic's CLO pools and the coverage map's "evidence collected" pooled every unit's evidence for the CLO. A unit finalized before the CLO→PLO mapping existed was therefore excluded from the official result yet included in the diagnostic.

**Correction** (`reports.py`). Each PLO's CLO pools are built inside the PLO loop, only from evidence whose unit's path reaches that PLO. The diagnostic, its difference and flag, coverage and "evidence collected" now use exactly the evidence of the official result.

**Verification.** `test_i7_002_the_diagnostic_uses_only_evidence_that_reaches_the_plo` follows the reviewer's example:
1. section 02 (mean 1.00) is finalized before the mapping;
2. the mapping is added;
3. section 01 (mean 5.00) is finalized after it.

Official attainment is 5, the diagnostic 5 (difference 0.00) and the CLO's N 10, with coverage 1 of 1. The reviewed code reported a diagnostic of 3.

### I7-003 — Later discontinuation can erase a finalized CLO from official reports (High)

**Classification: Accepted.**

**Rationale.** Evidence was read at each unit's finalization revision, but the reports read CLOs, PLOs, the curriculum, outcome codes and sharing at the current revision. A same-term discontinuation after finalization therefore removed the official result.

**Correction** (`reports.py`):
- **The report revision.** For official results, a report's metadata is read at the latest finalization revision among its contributing units; for preliminary results, at the current revision. This covers CLOs, PLOs, the program's curriculum, mapped CLOs, framework outcome codes and shared-course programs.
- **Reached outcomes stay.** A CLO or PLO that the read evidence reaches is reported even if its version at the report revision is not active.
- **Unit selection.** A program report keeps a unit when the program reaches it at that unit's own revision, or when its course is in the curriculum at the report revision. A later curriculum change therefore cannot drop a finalized unit either.

**Verification.** `test_i7_003_a_later_discontinuation_does_not_change_an_official_report`:
- a unit is finalized;
- its CLO and the PLO are then discontinued from the same term;
- the official section, course and program reports return the same results before and after (CLO 1 = 4, PLO 1 = 4);
- the preliminary course report follows the curriculum as it now is.

## 3. Test Results After the Corrections

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **401 passed** (3 new) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend: Vitest | **63 passed** |
| Frontend: ESLint, `tsc`, production build | Clean |
| End-to-end on Chromium | **13 passed**. On a first run, the I-5 privacy case AC-13.12 case 3 was reported flaky and passed on retry; it is unrelated to these changes, and a second full run passed without retries. |
| CI | **Passed:** run 47735180365 at `cb37552` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

None. The corrections apply BR-R09, BR-R05 and MR-39 as approved. D-128 is unchanged.
