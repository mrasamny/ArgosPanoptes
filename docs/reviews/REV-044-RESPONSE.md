# Development Response to REV-044 — I-9 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-044-I-9.md` (2026-12-08) |
| Response date | 2026-12-08 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-9-findings-export` at `9e79b29` |
| Revised work | `backend/migrations/versions/0004_finding_full_detail_only.py`; `backend/schema/column_catalogue.csv`; `backend/src/argos/reporting/visibility.py` (`possibly_hidden`); `backend/src/argos/api/reports.py` (`possibly_hidden_result`); `backend/src/argos/api/findings.py`; `backend/src/argos/findings/service.py`; `backend/tests/api/test_findings.py`; `frontend/src/findings/FindingsPanel.tsx` and its test; the OpenAPI document and types; `DATABASE_DESIGN.md` v1.2; `DECISION_LOG.md` (D-135); `I-9-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.10; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The review confirms I9-002 resolved and I9-001 and I9-003 partially resolved. It raises two new findings, **both accepted and corrected**.

- **I9-004** needed a policy choice. The owner decided D-135 on 2026-12-08: record, when the finding is written, whether its result could be hidden from a viewer without full detail. This amends the database design to v1.2.
- **I9-005** is corrected within D-134.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I9-004 (High): a later result can expose a finding about an earlier hidden one | Accepted | A course or CLO finding records whether its result could be hidden from anyone without full detail; if so, only full-detail viewers ever see it | **Yes (D-135)** |
| I9-005 (Medium): a matching revision does not establish a period with only some sessions | Accepted | A period with only some of the term's sessions takes no course findings, and no live program findings in a preliminary package | No (D-134 applied) |

Each new test fails against `9e79b29` for the reason the review gives, and passes after the correction.

## 2. Finding-by-Finding Response

### I9-004 — Later official results can expose a finding about an earlier suppressed result (High)

**Classification: Accepted.**

**Rationale.** The list checked visibility against the course result as it is now. A result hidden when the finding was written, such as N 4, can become visible after a correction and refinalization. The finding would then reveal the value it quoted. Recomputing each finding's visibility at its own revision would need past reports for every viewer, which the system cannot rebuild for preliminary results. So the owner chose to record the decision when the finding is written (D-135).

**Correction.**
- **What is recorded.** When a course or CLO finding is written, the server records `full_detail_only` (migration 0004; database design v1.2). It is true when **any** viewer without full detail could have the interpreted result hidden.
- **Why it must cover every viewer.** Which complement a viewer's suppression picks depends on which courses that viewer sees in full. A viewer with full detail of CSC 310 has CSC 201 hidden as the complement of CSC 320. So "could be hidden" is computed over every program report for the scope and every snapshot of the term, whoever can read them (`visibility.possibly_hidden`):
  - every course below 5 observations, and every course sharing a PLO with one of them, directly or through a chain of shared PLOs. This is a superset of what any viewer's D-129 suppression can hide;
  - for a CLO finding, also when the course report hides that CLO from a viewer without full detail; for a course finding, when it hides any CLO.
- **Lists and exports.** A viewer without full detail of the course never receives such a finding, whatever the result becomes later. The current-visibility check also still applies. Full-detail viewers and the author see it, with the note "Shown only to people with full detail of this course".
- **Consequence.** The rule is deliberately conservative. In the AC-15.4 scenario, CSC 201's findings are now for full-detail viewers too, since CSC 201 shares PLO 2 with CSC 320. Two existing tests were updated to expect this, and a course alone under its own PLO shows the visible case.

**Verification.** `test_i9_004_a_finding_on_a_result_once_hidden_stays_hidden_after_refinalization`:
- the official CSC 320 result (N 4) is quoted in an official finding;
- CSC 320 is reopened, corrected to N 6 with a different mean (3.50), and refinalized;
- the restricted viewer now sees 3.50 on the official course report, but not the finding;
- the Director, who has full detail, sees it, marked `full_detail_only`.

Against `9e79b29`, the restricted viewer received the finding.

### I9-005 — A matching revision does not establish that a course finding describes a snapshot with only some sessions (Medium)

**Classification: Accepted.**

**Rationale.** A live course report covers its term with none or all of the term's sessions. A finalized period can contain only some of them. With sessions in the period, the boolean and the latest revision can both match while the pooled evidence differs. This happens when the omitted session's section was finalized before the included one.

**Correction.** A package for a period whose terms are not exactly the term with none or all of its sessions includes **no** course or CLO findings, since no live course report matches it. A preliminary package for such a period also includes no live program or PLO findings, for the same reason. With the term set matched, equal revisions identify the same course results, because every later finalization raises the revision (D-134).

**Verification.** `test_i9_005_no_course_findings_for_a_period_with_only_some_sessions`:
- two sessions; the omitted session's section is finalized first, the included one last;
- an official finding is written on the all-sessions course report;
- the snapshot of the period with one session has no findings in its package.

Against `9e79b29`, the finding was included.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 (migrations from empty, including 0004) | **433 passed** (2 new; 2 updated for D-135) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend: Vitest, ESLint, `tsc` | **76 passed** (1 new); clean |
| End-to-end, Chromium | **15 passed** |
| CI | **Passed:** run 48080714288 at `a1d1958` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

- **D-135**, decided by the owner before implementation: database design amended to v1.2 (`finding.full_detail_only`; migration 0004).

**Cost.** Writing a course or CLO finding now builds every program report for the scope once. Writing a finding is infrequent. This is added to the I-12 load-test note.
