# Increment Report — I-9 Findings and Export

| Field | Value |
|---|---|
| Increment | I-9 Findings and export (implementation plan v1.0 §3) |
| Branch | `impl/i-9-findings-export` (from `main` at `ff9aed1`) |
| Date | 2026-12-08 |
| Author | Claude Code (development agent) |
| Status | Revised after REV-044; ready for follow-up review |

## 1. Work Completed

| Plan item (§3, I-9) | Delivered |
|---|---|
| Findings at every level, with their links | `findings/service.py` and `api/findings.py` (`/findings`). A finding interprets one result: a section's CLO, a course, a CLO, a PLO or the program (AC-32.1).<br>**Link (AC-32.2; database design §5.10):**<br>• on a finalized program report, the snapshot and its period;<br>• on any other result, its scope with the term and whether the report included its sessions (D-133), the basis read (`result_status`: preliminary or finalized), and the revision that report read at: for official results, the latest finalization among its units (REV-043 I9-002).<br>A finding is listed and exported only with results of its own basis and scope (REV-043 I9-001).<br>The link is fixed when the finding is written. Rewriting the text keeps it, and a newer snapshot of the period starts without findings.<br>**Who writes** (architecture §7; new rules in `access/policy.py`):<br>• `finding.section.write`: the section's instructors, or its assignee (S);<br>• `finding.course.write`: a Director with manage scope over a program whose curriculum includes the course, or over its responsible program (P);<br>• `finding.program.write`: a Director with manage scope over the program (P).<br>Administrators, read-only Directors and stakeholders read findings, but do not write them. Only the author edits a finding, and only while they still hold write authority there. Requests use If-Match, and a stale version gets 412.<br>**Who reads:** whoever may read the report the result is on. A restricted viewer is not shown findings on a course or CLO result hidden from them (BR-R09, D-129), because a finding can quote the result it interprets (§5 item 2). A course or CLO finding also records, when written, whether its result could be hidden from **any** viewer without full detail. If so, only full-detail viewers of the course ever see it (D-135; REV-044 I9-004).<br>**Audit:** creation and rewriting are audited with the scope and the "needs review" change. The text is never audited (database design §5.11). |
| Warnings and indicators | The panel warns against student names, IDs or information about individual students, and against quoting the statistics of individual small sections (AC-32.4; database design §7.3). Indicators stay on the result card, under "Indicators (rule-based, not findings)". Findings sit apart on their own button (AC-32.3). |
| `needs_review` | A finding flagged by a correction under the small-population rule shows the fixed notice in place of its text, with "Needs your review … Please rewrite it" (D-103 – D-105). It comes first on "Your findings", and the author's task list gains "*n* findings need review after a correction". Rewriting clears the flag. The purge that sets it is I-10, so the tests set the flag directly. |
| Findings screens | • **The Findings button** on every result card (section CLO, course CLO, PLO) and on the course and program (UI design §12), showing the count. Its panel says what a new finding will be linked to, lists the findings with author, date and link, and offers Edit or Rewrite to the author.<br>• **`/findings`:** "Your findings", needing-review first, each linked to its report.<br>• **Home:** "Recent findings you wrote", with a link to all of them (UI design §5.1). |
| General export (R-06; AC-33.1 – AC-33.3, AC-31.4) | `reporting/export.py` (serializers) and `GET /exports/programs/{id}?snapshot=` or `?period=` (a ZIP), with `…/summary` for the dialog.<br>**Sources:**<br>• a finalized report (snapshot);<br>• the program's current preliminary results for a period (UI design §13).<br>**Contents:**<br>• the Markdown report with the R-06 items: program, period and terms, report version and status, generation date, methodology and eligibility rules. For each PLO: targets; attainment with its exact value, N, datasets and sections; % ≥ threshold; coverage; the diagnostic and its difference; contributing courses and CLOs with course-level attainment; contribution by course and by instrument with selection mode; indicators; and findings. Then the shared-course notice, the statistical-limitations statement, and program, course and CLO findings;<br>• five CSV files: PLO results, course-level CLO results, contributions, pooled distributions and findings.<br>**Visibility:** the package is built from the report **as the requester receives it**, the filtered model serialized by the API schema. The live and snapshot paths share one function with the report screens (`snapshot_view`, `period_view`). A restricted course appears only as a course line: no sections, no instruments (UI design §13). Findings on results hidden from the requester are left out.<br>**Labels:** "PRELIMINARY …" and "Contains small-population detail — restricted distribution" appear in the Markdown header, and as the first two columns of every CSV row (AC-33.2, AC-31.4). The restricted label is applied when the filtered report shows any small-population result.<br>**Formula neutralization:** every CSV cell beginning with `=`, `+`, `-`, `@`, a tab or a carriage return gets a leading apostrophe (AC-33.3). Free text in the Markdown is quoted, so a finding cannot become a heading or a table.<br>**The dialog** ("Export…" on the program report and on a finalized report) offers the term's finalized reports and periods. Before download, it states whether the package is preliminary and whether it carries the restricted-distribution label, and that the viewer's visibility applies. Watermark packaging and PDF are not in the MVP (AC-33.4; D-047, D-088). |

## 2. Files

**Backend (new):**
- `backend/src/argos/findings/service.py`: targets, writing, reading, needs-review count.
- `backend/src/argos/reporting/export.py`: Markdown and CSV serializers, neutralization, labels, ZIP.
- `backend/src/argos/api/findings.py`: `/findings`, `/findings/units|courses|programs|snapshots/{id}`, `/findings/mine`, `PATCH /findings/{id}`, `/exports/programs/{id}` and `/summary`.
- `backend/tests/api/test_findings.py`: 8 tests.

**Backend (changed):**
- `access/policy.py`: `finding.section.write`, `finding.course.write`, `finding.program.write`, `report.program.export`.
- `api/reports.py`: `viewer_for`, `course_resource` and `hidden_courses` made public. `snapshot_view`, which the snapshot route and the export share, and `period_view`.
- `api/workflow.py`: the `findings_review` task.
- `api/__init__.py`: the findings blueprint.
- `workflow/snapshots.py`: `list_program`, `term_names`, `slug`.
- `tests/api/test_admin_reference.py`: findings are an instructor and Director action in the AC-03.3 sweep.
- `tests/db/test_audit.py`: the free-text audit test no longer uses an ID that real findings now take.

**Frontend (new):**
- `src/findings/data.ts`, `FindingsPanel.tsx`, `FindingsPage.tsx`, `findings.module.css` and `findings.test.tsx` (5 tests).
- `src/reports/ExportDialog.tsx`.

**Frontend (changed):**
- `ReportsPage.tsx`: Findings buttons on section, course and program cards; Export on the program report.
- `ResultCardView.tsx`: a findings slot, kept apart from the indicators.
- `SnapshotPage.tsx`: findings on the finalized report; Export.
- `HomePage.tsx`: recent findings and the review task.
- `App.tsx`: `/findings`.
- `ui/TextField.tsx`: a multiline option.
- `reports.module.css`.
- The OpenAPI document and types.

**End-to-end:**
- `frontend/e2e/findings.spec.ts` is new.
- `global-setup.ts` gains `E2E_FINDINGS_*`.
- `tools/e2e_section.py` gains `--findings`, which adds a PLO, a CLO→PLO mapping and a period.

**Documents:**
- This report.
- `docs/requirements/TRACEABILITY_MATRIX.md` §5.10.
- `docs/PROJECT_STATUS.md`.

**Migration 0003** adds `finding.with_sessions` (D-133; database design v1.1), and **migration 0004** adds `finding.full_detail_only` (D-135; database design v1.2), each with `schema/column_catalogue.csv`.

## 3. Requirements Addressed (plan §10.2, I-9 row)

| Criterion | Status at I-9 |
|---|---|
| AC-32.1 | Complete |
| AC-32.2 | Complete: the link is recorded and shown, and survives later revisions, rewrites and newer snapshots |
| AC-32.3 | Complete |
| AC-32.4 | Complete |
| AC-33.1 – AC-33.3 | Complete |
| AC-33.4 | Complete: no Watermark packaging or PDF |
| AC-31.4 | Complete |
| AC-27.7 | Findings tasks added; corrections not yet recorded remain I-10 |
| AC-34.1 | Part: finding creation and rewriting |

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **433 passed** (13 new: 3 after REV-043, 2 after REV-044; 2 existing tests updated) |
| Backend: ruff, mypy `--strict`, import-linter | Clean |
| Frontend: Vitest | **76 passed** (6 new) |
| Frontend: ESLint, `tsc` | Clean |
| End-to-end, Chromium | **15 passed** (also after REV-043 and REV-044), including the new journey. axe checks the Findings panel, the Export dialog and "Your findings". |
| End-to-end, Firefox | Passed in CI (run 48053625224). Firefox does not launch on this workstation. |

**Worked checks in `test_findings.py`** (the AC-15.4 scenario: CSC 201 N 40 at 4.00, CSC 310 N 12 at 3.00, CSC 320 N 4 at 2.50, CSC 499 withheld; PLO 2 = 206/56 = 3.68):

- **AC-32.1:**
  - the instructor writes on their section's CLO, and is refused at course and PLO level;
  - the CS Director writes at course, CLO, PLO and program level, but not on a section's CLO;
  - the Mathematics Director writes on the shared course, but not on CS's PLO;
  - the read-only Director and the Administrator read, but are refused writes;
  - invalid targets, empty or over-long text and a missing basis are refused;
  - another user cannot edit the author's finding.
- **AC-32.2:**
  - a live PLO finding keeps its basis and revision after new evidence, finalization and a snapshot;
  - a finding on the snapshot records the snapshot, the period and "finalized";
  - a newer snapshot of the period starts without findings, and the older keeps its own;
  - a rewrite keeps the link, and a stale version gets 412;
  - a PLO not in the snapshot is refused;
  - the audit has three records and none of the texts.
- **D-103 – D-105:** a flagged finding shows the notice, comes first and creates the task. Rewriting clears both.
- **BR-R09 on findings:** the read-only Director sees no findings on CSC 310 or CSC 320, and sees CSC 201's. The manage Director sees all of them.
- **The preliminary package:**
  - six files, labelled preliminary and restricted-distribution in every CSV row and in the Markdown;
  - PLO 2 at 3.68 with N 56;
  - CSC 320 at 2.50, N 4, with the small-population mark;
  - the distribution totals 56;
  - instrument rows are present;
  - a finding beginning with `=` is exported as `'=…`;
  - a finding beginning with `#` stays inside a block quote;
  - an instructor gets 403.
- **AC-31.4, the restricted package:**
  - CSC 310 and CSC 320 are suppressed with no values;
  - there are no instrument rows, and "Exam" appears nowhere;
  - the CSC 320 finding is left out;
  - PLO 2 is still shown at 3.68, N 56 (AC-31.1);
  - there is no restricted-distribution label.
- **The finalized package:** labelled "Finalized report of …", with only the snapshot's PLO finding. Another program's URL is refused, and a request with no source gets 422.

## 5. Decisions and Clarifications (plan §11.3)

1. **The "period" level** (AC-32.1, "program and period"). Program and PLO findings on the live report are for a term. On a finalized report they are for its period and snapshot. A snapshot's findings are shown with that snapshot, and live findings with the live report.
2. **Findings follow the visibility of their result.** A restricted viewer is not shown course or CLO findings whose result is hidden from them, and the panel does not offer to add one there. The rule is the course report's own (the same scope, basis and D-129 consistency). The export applies the same rule. The SRS does not say this; without it, a finding quoting a suppressed course's mean would undo the suppression.
3. **Editing.** Only the author edits a finding, and only while they still hold write authority. There is no delete: the UI design shows Edit only, and the purge (I-10) is the only path that removes findings.
4. **Basis and scope** (REV-043 I9-001, I9-002; D-133). A finding is shown with the report it was written on: the same basis, term and sessions setting. A finding on preliminary results is therefore not shown on the official report, and the reverse. "Your findings" lists all of the author's findings.
5. **Course findings in a finalized package** (D-134): only official ones with the snapshot's sessions setting, written on the same course results the snapshot contains. A period with only some of the term's sessions matches no live course report, so its packages carry no course findings. A preliminary package for such a period carries no live program findings either (REV-044 I9-005).
5a. **Findings on results that could be hidden** (D-135): see §1. The rule covers every viewer, so it is conservative. In the AC-15.4 scenario, CSC 201's findings are for full-detail viewers as well, because CSC 201 shares PLO 2 with CSC 320.
6. **Export sources.** A finalized report, or the current preliminary results for an Administrator-defined period (UI design §13). An official live report that has not been finalized is not a source. The package is "per program and period" (AC-33.1), and the official record of a period is its snapshot.
7. **Labels in CSV files.** They are the first two columns of every row (`report_status`, `distribution`), so each file still parses as a table and states its status when read on its own (AC-33.2: "inside every file").
8. **Neutralization of negative numbers.** AC-33.3 makes no exception for `-`. A negative value, such as a diagnostic difference, is therefore exported as text with a leading apostrophe. Exempting plain numbers is possible, but `-1+2` must still be neutralized. We kept the literal rule.
9. **Findings in the export.** R-06 lists program, PLO, course and CLO findings, so section findings are not exported. Course and CLO findings are those for the report's courses and term that the requester may see.
10. **Exports are not audited.** AC-34.1 and spec §5.21 do not list them. Each export is in the request log, without its contents.

## 6. Assumptions

- A section finding uses the basis of the section report it was written on.
- The export folder and file name use the program code, the period name, the source and the date, for example `CS_Fall-2025_preliminary_20251214.zip`.
- The CSV files are UTF-8 with a byte-order mark, so spreadsheets read "≥" and "—" correctly.

## 7. Known Limitations

- **Viewing a result as of a finding's revision.** A live finding records the revision and basis it read (AC-32.2), and the panel and export state them. A finding on a finalized report opens that report. For a live finding there is no screen that recomputes the result at that revision. The data supports it, because versions are append-only (database design §5.10).
- **Input for I-10 (the purge).** Course and CLO findings store the report's term, the base term. The D-104 query in database design §7.2 matches `f.term_id = :term` with the unit's term. For a section in a session, I-10 must therefore also match the session's parent term. This changes no approved design; it is noted so that I-10 implements the query to its stated intent.
- **A chance collision in an I-5 privacy test.** `test_privacy_server_safeguards_and_seeded_value` searches every table for the seeded score `7.3141`, which can occur inside a microsecond timestamp. It failed once in CI for that reason (§10). Choosing a seed that cannot appear in a timestamp would remove the risk; it is left unchanged here, since it is outside I-9.
- **Cost.** Writing a course or CLO finding builds every program report for the scope once, to record `full_detail_only` (D-135).
- A restricted viewer's course findings list builds that course report's suppression, the same work as opening the course report. An export builds the report once, like the report screen. Both go to the I-12 load test.

## 8. Outstanding Questions and Actions for the Owner

- **REV-044** (`docs/reviews/REV-044-RESPONSE.md`): both new findings are corrected. The owner decided D-135 (database design v1.2, migration 0004).
- **REV-043** (`docs/reviews/REV-043-RESPONSE.md`): all three findings are corrected. The owner decided D-133 (sessions recorded on findings; database design v1.1, migration 0003) and D-134 (which course findings a finalized package includes).

- Confirmation of the clarifications in §5, particularly item 2 (findings follow the visibility of their result) and item 8 (negative numbers neutralized as text).

## 9. Recommended Next Steps

1. **Codex:** follow-up review of REV-044 (`docs/reviews/REV-044-RESPONSE.md`).
2. **Owner:** approve I-9 and its merge into `main`.
3. **Development agent:** I-10 (purge protocol and operations) once I-9 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 48053625224 | `aa253e8` | Passed | Passed | Passed |
| 48070108268 | `5f8df84` (REV-043 corrections) | Passed | Passed | Failed: the new journey selected a program before the Preliminary filter took effect |
| 48071790063 | `66ab8f4` (the journey waits for the filter) | Passed on rerun* | Passed | Passed |
| 48080714288 | `a1d1958` (REV-044 corrections) | Passed | Passed | Passed |

\* The first attempt failed `test_privacy_server_safeguards_and_seeded_value` (I-5): the seeded score `7.3141` occurred by chance inside a microsecond timestamp in `user_session` (for example `…:57.314123`). The rerun passed. This is a weakness of that test, not of I-9. A seed that cannot occur in a timestamp or hash would remove it; it is listed under Known Limitations.
