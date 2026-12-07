# Development Response to REV-038 — I-7 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-038-I-7.md` (2026-12-06; the report's own ID is I7-REV-002) |
| Response date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-7-reports` at `05e3bac` |
| Revised work | `backend/src/argos/reporting/visibility.py`; `backend/src/argos/reporting/reports.py`; `backend/tests/api/test_reports.py`; `I-7-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.8; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I7-001 (High), partially resolved: a suppressed CLO remains derivable across reports | Accepted | One rule decides which of a course's CLOs a restricted viewer may not see, for both reports; the diagnostic is withheld whenever exactly one of its CLOs is unknown to the viewer across them | No |
| I7-002, I7-003 | Resolved (per the review) | — | — |

## 2. I7-001 — A suppressed CLO remains derivable across reports (High)

**Classification: Accepted.**

**Rationale.** The review is correct. The program filter chose its hidden CLOs by its own rule. The course report hid only CLOs below 5 observations, with no complement. A Director allowed both reports could take a value from the course report and solve the program diagnostic for the hidden one: 3 × 3.00 − 4.00 − 3.00 = 2.00. Each report protected itself, but not the two together.

**Correction** (`visibility.py`, `reports.py`):

1. **One rule, both reports.** `hidden_clos()` decides, from the course-level N of each of a course's CLOs, which ones a restricted viewer may not see:
   - those below 5 observations;
   - when exactly one is below 5, the smallest other CLO with observations as its complement (AC-31.1 applied to CLO cards).
2. **The course report** hides exactly those CLO cards, for restricted viewers and instructors alike.
3. **The program report** carries, internally, each course's CLO N computed exactly as the course report computes it. The filter removes it before serialization.
   - The same CLOs are hidden in the trace and in the diagnostic rows, together with the program's own suppression (small on this PLO's paths, the course's suppression, and the complement among restricted nodes).
4. **The diagnostic.** A CLO is *unknown* to the viewer when neither report shows it. When exactly one assessed diagnostic CLO is unknown, the diagnostic's value, difference and flag are withheld. With two or more unknown, only their combined mean is derivable, the protection AC-31.1 gives.
   - A CLO hidden only as the program's own complement, but shown in its course report, counts as known. The diagnostic therefore cannot rely on that hiding.

**Verification**, with both endpoints fetched as the restricted Director:
- **`test_i7_001_the_diagnostic_never_reveals_a_suppressed_clo`**, extended to the review's scenario:
  - the course report hides CLO 1 (N 4, "fewer than 5 observations") and CLO 2 (N 10, "to protect a small group");
  - the program report hides both in the trace and in the diagnostic rows;
  - the only visible row is the full-detail course's 4.00, and the diagnostic is 3.00;
  - so only the hidden pair's combined mean (2.50) can be derived, never the N 4 CLO's 2.00.
- **`test_i7_001_course_and_program_hide_the_same_clos`:** a restricted course with a small CLO mapped to the PLO and a larger CLO not mapped to it.
  - The course report hides both.
  - In the program report the small CLO is the only unknown diagnostic row, so the diagnostic is withheld.

Both tests fail against `05e3bac` and pass now.

**Unchanged.** D-128 still applies to the PLO total and its pooled distribution, which AC-31.1 requires to be shown.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **402 passed** (1 new, 1 extended) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend | Unchanged: the suppression labels are already displayed |
| CI | **Passed:** run 47737293007 at `b702b41` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

None. The correction applies BR-R09 and AC-31.1 as approved.
