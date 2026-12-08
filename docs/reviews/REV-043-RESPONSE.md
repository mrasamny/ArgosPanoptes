# Development Response to REV-043 — I-9 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-043-I-9.md` (2026-12-08) |
| Response date | 2026-12-08 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-9-findings-export` at `b790026` |
| Revised work | `backend/migrations/versions/0003_finding_sessions.py`; `backend/schema/column_catalogue.csv`; `backend/src/argos/findings/service.py`; `backend/src/argos/api/findings.py`; `backend/src/argos/reporting/export.py`; `backend/src/argos/workflow/snapshots.py`; `backend/tests/api/test_findings.py`; `frontend/src/findings/data.ts` and its test; `frontend/src/reports/ReportsPage.tsx`; the OpenAPI document and types; `DATABASE_DESIGN.md` v1.1; `DECISION_LOG.md` (D-133, D-134); `I-9-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.10; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**All three findings are accepted and corrected.** The review asked the owner two questions, and the owner answered both on 2026-12-08:

- **D-133:** a finding records whether its report included the term's sessions. This adds a column, amending the database design to v1.1.
- **D-134:** a finalized package includes only the course and CLO findings written on the same official course results it contains.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I9-001 (High): a finding hidden on one basis can be read on the other | Accepted | Findings are listed and exported only with results of the basis and scope they were written on | No |
| I9-002 (High): live findings do not identify the report version | Accepted | The revision recorded is the one the report read at. The sessions setting is recorded, filtered on and shown. | **Yes (D-133)** |
| I9-003 (Medium): a finalized package can include later or preliminary findings | Accepted | Only official findings on the snapshot's own course results are included, each stating its source | **Yes (D-134)** |

Each new test fails against `b790026` and passes after the correction.

## 2. Finding-by-Finding Response

### I9-001 — A finding hidden for one basis can be read through the other (High)

**Classification: Accepted.**

**Rationale.** Course findings were selected by course and term, and visibility was checked only for the requested basis. Official and preliminary results of one course can differ in N and therefore in suppression. A restricted viewer asking for preliminary findings could read an official finding that quotes an official result hidden from them. The export selected course findings in the same way.

**Correction.** A finding is now listed, and exported, only with results of the basis and scope it was written on (`result_status`, term and sessions setting). Each list request carries the report's basis and scope:

- section findings take the section report's basis;
- course findings take the course report's term, sessions and basis;
- program and PLO findings take the program report's.

The existing visibility check then applies to the same basis the finding interprets. A preliminary package takes preliminary course findings only. A finalized package follows I9-003.

**Verification.** `test_i9_001_a_finding_is_never_read_on_another_basis`:
- CSC 320 (N 4) is finalized and suppressed for the restricted viewer;
- an official finding quotes "2.50 over 4 observations";
- CSC 320 is reopened and corrected to N 6, so its preliminary result is shown to that viewer.

The viewer receives the finding neither from the preliminary list, nor from the official list, nor from a preliminary export. The full-detail Director still reads it on the official report. Against `b790026`, the preliminary list returned it.

### I9-002 — Live findings do not reliably identify the report version they interpret (High)

**Classification: Accepted.**

**Rationale.** `as_of_revision_no` held the current revision, but an official report reads at the latest finalization among its units, which can be older. The sessions setting was not recorded, so findings on reports with and without sessions were indistinguishable.

**Correction.**
- **Revision.** `as_of_revision_no` is now the revision the interpreted report read at, computed with the same function the report uses (`reports.report_revision`):
  - for a section or course report, from that report's units on the finding's basis;
  - for a program report, from the program report model;
  - for preliminary results, the current revision, as before.
- **Sessions (D-133).** Migration 0003 adds `finding.with_sessions`. A CHECK makes it set exactly for findings on live course and program reports; it stays NULL for section and snapshot findings, whose scope is the section or the snapshot. The client sends the report's sessions setting, and lists are filtered on it.
- **Display.** The link names the scope, for example "official results for Fall 2025 including its sessions, as finalized up to …", and the return link reopens the same report.
- **Documents.** Database design v1.1 §5.10 records the column and the meaning of `as_of_revision_no`.

**Verification.** `test_i9_002_a_finding_names_the_report_version_and_scope_it_read`:
- the three sections are finalized, then a later PLO is created;
- an official PLO finding records the latest finalization revision, not the later one;
- course findings written with and without sessions are each listed only with their own report and say which;
- a preliminary finding records a later revision.

Against `b790026`, the recorded revision was the current one.

### I9-003 — A finalized package can include findings from later or preliminary course results (Medium)

**Classification: Accepted.**

**Rationale.** A finalized package selected course and CLO findings by term alone, so it could present preliminary findings, or findings on results finalized after the report, beside the report's own.

**Correction (D-134).** A finalized package includes a course or CLO finding only when all of these hold:
- it is official;
- it has the snapshot's sessions setting;
- its recorded revision equals that of the course's official results in the snapshot, the latest finalization revision among the course's units in the manifest (`snapshots.course_revisions`).

Its link states its source, and the Markdown section says "Findings written on the same official course results this report contains." Program and PLO findings remain those recorded on the snapshot itself.

**Verification.** `test_i9_003_a_finalized_package_holds_findings_on_its_own_official_results`:
- the snapshot's package has no findings at first;
- three findings are then written:
  - an official finding on CSC 201's unchanged results;
  - a preliminary finding;
  - an official finding on CSC 310 after it is reopened and refinalized.
- Only the first enters the package, with "official results for …" as its link.

Against `b790026`, all three were included.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 (migrations from empty, including 0003) | **431 passed** (3 new; 2 existing tests list with an explicit basis) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend: Vitest, ESLint, `tsc` | **75 passed**; clean |
| End-to-end, Chromium | **15 passed** |
| CI | **Passed:** run 48071790063 at `66ab8f4` (backend, frontend, end-to-end on Chromium and Firefox). Run 48070108268 at `5f8df84` had failed in the new end-to-end journey: the test selected a program before the Preliminary filter took effect. `66ab8f4` waits for the filter. The backend job of 48071790063 passed on rerun after a chance collision in an I-5 privacy test (`I-9-REPORT.md` §10). |

## 4. Changes Requiring Owner Approval

Both were decided by the owner before implementation:

- **D-133:** database design amended to v1.1 (`finding.with_sessions`; migration 0003).
- **D-134:** which course and CLO findings a finalized package includes.

The report's §5 clarifications still await the owner's confirmation. Item 2 (findings follow the visibility of their result) is now applied on the finding's own basis.
