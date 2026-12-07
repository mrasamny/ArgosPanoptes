# Development Response to REV-039 — I-7 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-039-I-7.md` (2026-12-06; the report's own ID is I7-REV-003) |
| Response date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-7-reports` at `b135b79` |
| Revised work | `backend/src/argos/reporting/visibility.py` (`consistent_hidden`; `program()` and `course()` take the viewer's hidden courses); `backend/src/argos/api/reports.py` (`_hidden_courses`); `backend/tests/api/test_reports.py`; `DECISION_LOG.md` (D-129); `I-7-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.8; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I7-004 Course reports undo program-level complementary suppression (High) | Accepted, after an owner decision | Suppression is consistent per viewer across every report they may read | **Given: D-129** |
| I7-001 – I7-003 | Resolved (per the review) | — | — |

## 2. I7-004 — Course reports undo program-level complementary suppression (High)

**Classification: Accepted, after an owner decision (D-129).**

**Rationale.** The review is correct, and as it notes, the approved rules conflict when the reports are combined:
- AC-31.1 shows the PLO total and requires that only the combined mean of the hidden courses be derivable;
- the access matrix lets a restricted viewer open each course's course × term aggregates.

A read-only CS Director could take CSC 201 and CSC 310 from their course reports and subtract them from the PLO total: (206 − 160 − 36)/(56 − 40 − 12) = 10/4 = 2.50, CSC 320 exactly. This is not the D-128 case, because this viewer is restricted for both courses.

**Owner decision (D-129).** Suppression is **consistent per viewer**. A course hidden in any report the viewer may read for the scope (term, sessions, basis) is hidden in all of them, including its course report, with complements re-checked until stable. The PLO total stays shown (AC-31.1).

**Correction:**

1. **`consistent_hidden()`** (`visibility.py`) takes every unfiltered program report the viewer may read. Each PLO's restricted course units are the disjoint siblings under a visible total.
   - A course below 5 observations in any of them is hidden.
   - Then, until nothing changes, a PLO with exactly one hidden restricted course hides its smallest other restricted course with observations.
   - Full-detail courses are never candidates, since the viewer sees them anyway.
2. **The program report** hides every course in that set: its contribution row, its trace nodes and its diagnostic rows. Those rows also count as unknown for the diagnostic rule of REV-038.
3. **The course report** of a course in that set hides all its CLO cards. Each card is labelled by its own size: "fewer than 5 observations" or "to protect a small group".
4. **The API** (`_hidden_courses`) computes the set for each course or program report request of a restricted viewer, from every program report the viewer may read. Administrators, and full-detail viewers of the requested course, skip it.

**Verification:**
- **`test_ac_15_4_31_1_31_2_and_22_3_…`**, extended to the review's scenario. The restricted Director fetches the program report and the CSC 201, CSC 310 and CSC 320 course reports.
  - CSC 201 is shown (4.00, N 40).
  - CSC 310 is suppressed ("to protect a small group") and CSC 320 is suppressed ("fewer than 5 observations").
  - So only (206 − 160)/(56 − 40) = 46/16 = 2.88, the combined mean AC-31.1 permits, can be derived.
  - An Administrator's CSC 310 course report is unaffected (attainment 3).
- **`test_d_129_consistent_suppression_cascades_across_programs`:**
  - in program A, X (N 4) is hidden and Y (N 12) is its complement;
  - in program B, Y is then alone, so W (N 20) is hidden too;
  - a full-detail course is never chosen;
  - a scope with nothing small hides nothing.

Both tests fail against `b135b79` and pass now.

**A consequence of the owner's choice.** Under D-129, a restricted viewer can see a course suppressed in its own course report even though the course is large, because it is the complement of a small course in a program they read. The suppression is labelled "Suppressed to protect a small group", so the reason is visible.

**Cost.** A restricted viewer's course or program report request now builds every program report that viewer may read for the scope. At pilot scale that is a handful of programs. The I-12 load test measures it against architecture §15.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **403 passed** (1 new, 1 extended) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend | Unchanged: the suppression labels are already displayed |
| CI | **Passed:** run 47739236007 at `becd9b1` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

- **D-129:** given in this session and recorded.
