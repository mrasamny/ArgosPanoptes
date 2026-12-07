# Increment Report — I-8 Workflow and Snapshots

| Field | Value |
|---|---|
| Increment | I-8 Workflow and snapshots (implementation plan v1.0 §3) |
| Branch | `impl/i-8-workflow` (from `main` at `53a5f23`) |
| Date | 2026-12-07 |
| Author | Claude Code (development agent) |
| Status | Revised after REV-042; Codex recommends approval; awaiting owner approval |

## 1. Work Completed

| Plan item (§3, I-8) | Delivered |
|---|---|
| Submit, return, finalize, reopen, reassign, not required | `workflow/service.py`, the state machine of AC-27.1: every transition writes an `assessment_event` and an audit event. Reasons and comments stay in the unit's own rows; audit events carry only the change (database design §7.3).<br>• **Submit:** by the section's instructors, or by the person it was reassigned to, with an optional note. Refused while the checklist has a blocking item ("no evidence").<br>• **Return:** a comment is required; the instructor sees its first line on their task list and the full comment on the workspace banner.<br>• **Finalize:** stamps the revision clock (ADR-013), which gives the as-of point official results read.<br>• **Reopen:** a reason is required. Cycle *n* keeps its finalized results (only the reopen columns are set, once, as the trigger allows), and cycle *n* + 1 starts in progress. Official results use cycle *n* until the section is finalized again (D-103 (a)).<br>• **Reassign:** a reason is required; the assessment becomes the assignee's (§5 item 1).<br>• **Not required:** unchanged from I-4.<br>Evidence and mapping writes follow the status: a finalized assessment is refused with a message that reopening is needed (AC-16.4). |
| BR-R15 authority and the Administrator fallback | Rules in `access/policy.py`:<br>• `assessment.submit`: S;<br>• `assessment.return`: R, or an Administrator in the fallback (D-131); nobody while the course is pending assignment;<br>• `assessment.finalize`: R, not the submitter; an Administrator only when no other eligible Director can act; nobody while the course is pending assignment;<br>• `assessment.reopen`: R or an Administrator;<br>• `assessment.reassign`: I or P.<br>Eligible Directors are read at access time: active accounts whose Director grant with manage scope covers the responsible program, directly or through its department, college or the institution (`access/service.managing_directors`).<br>A finalize request for a pending course is refused for every user, with the missing assignment named (AC-06.5). A refused finalize says why (UI design §8.2). |
| Task lists and dashboards | `GET /tasks` (AC-27.7), merged across the caller's roles, for terms not closed:<br>• **instructor:** sections not started, in progress, reopened or returned, with the deadline and an "Overdue" label in words;<br>• **Director:** submitted sections they can finalize, mappings needing confirmation, sections with no instructor;<br>• **Administrator:** sections needing fallback finalization, and courses pending assignment.<br>Home shows the task list, then "Your sections". For Directors it adds progress counts over the sections they see in full detail, pending courses and their program reports (UI design §5.1, §5.2). The progress view (AC-11.5) gains status and course filters. |
| Review queue | `GET /assessments/review` and `/assessments/review`: submitted assessments the caller may return or finalize, across open terms or for one term. A self-submitted row explains why the caller cannot finalize it (AC-27.3), and fallback rows are marked. |
| The Director's review | The workspace, read-only for the Director, adds:<br>• a status banner (returned with the comment, reopened with the reason, submitted with the note, finalized);<br>• a **Review** panel: Return…, Finalize…, Reopen… and Reassign…, each a dialog, with the finalize explanation where the action is absent;<br>• **History** (AC-27.1). |
| Program report finalization, snapshots, manifests and the reproduction check | `workflow/snapshots.py`. A Director with manage scope over the program finalizes the program report for a **period**: one term with none, some or all of its sessions (§5 item 5).<br>**What the snapshot stores** (AC-28.1; architecture §10.4):<br>• the unfiltered report model: exact rationals, names and the program's state as they were (AC-04.2);<br>• a manifest: the terms; the units with their cycle and finalization revision; each pooled evidence version with its maximum, minimum and selection mode; the CLO, component-mapping, instrument, CLO→PLO mapping, PLO and curriculum versions; the expected CLOs; the methodology; and the configured values, exactly (targets, thresholds, category boundaries), per PLO and per CLO node;<br>• the SHA-256 of the content, and a `snapshot_reporting_unit` row per unit.<br>**Reproduction** (AC-28.2) re-runs resolution and the engine with the units pinned at their recorded revisions, the recorded report revision and the recorded expected CLOs. It compares every calculated value with the stored model, and the evidence set with the manifest. **Finalization refuses to store a snapshot that does not reproduce.** `GET /reports/snapshots/{id}/reproduction` runs the check on demand.<br>**Viewing:** the snapshot list states date, methodology and any reissue, and labels a report whose outcome definitions or methodology differ from the newest one (AC-28.3). A snapshot is filtered for its viewer like any report, with D-129 consistency. A trace node whose units read different CLO versions says so. |
| Configured values at the report revision | `reporting/model.configuration` now reads settings, targets and categories at a revision. Official section, course and program reports use the report revision, so a later target or threshold change does not alter a finalized result (AC-24.4). Preliminary reports use the current revision, as before. |

## 2. Files

- **Backend, new:**
  - `workflow/service.py`: transitions, state, history, review queue, tasks;
  - `workflow/snapshots.py`: period scope, preview, manifest, finalization, reproduction, list, read;
  - `api/workflow.py`: seven routes.
- **Backend, changed:**
  - `access/model.py`: `SectionResource.assignee_id`, with `writers` and `readers`, and `AssessmentResource`;
  - `access/policy.py`: eight workflow rules; the evidence, mapping and view rules use `writers` and `readers`;
  - `access/service.py`: `managing_directors`;
  - `sections/service.py`: the assignee in a unit's position;
  - `evidence/service.py`: a reassigned unit is in its assignee's list, and a write to a finalized assessment gets its own message;
  - `resolution/service.py`: `pinned` units; the CLO, mapping and instrument version on each `Reached`; `path_versions`;
  - `reporting/reports.py`:
    - `program_report` takes explicit terms, pinned units, expected CLOs and a revision;
    - the model carries `program_status`, the internal `pinned` and `report_revision`, and `definitions` on trace nodes;
    - configured values are read at the report revision;
  - `reporting/model.py`: `configuration(revision=…)`;
  - `reporting/visibility.py`: removes the internal keys;
  - `api/reports.py`: six snapshot and finalization routes, and `_hidden_courses` over extra models;
  - `api/sections.py`: `full_detail` on progress items;
  - `api/__init__.py`: the blueprint.
- **Backend tests:**
  - new `tests/api/test_workflow.py` (13 tests);
  - `test_admin_reference.py`: workflow and program-report finalization join the Director exemptions of the AC-03.3 sweep.
- **Frontend, new:**
  - `assessments/workflow.ts`;
  - `assessments/WorkflowPanel.tsx` (banner, submit form, review actions and dialogs, history);
  - `assessments/ReviewQueuePage.tsx`;
  - `reports/Finalized.tsx` (finalized reports and the finalize dialog);
  - `reports/SnapshotPage.tsx`;
  - `assessments/workflow.test.tsx` (7 tests).
- **Frontend, changed:**
  - `shell/HomePage.tsx` (task list and dashboard);
  - `assessments/WorkspacePage.tsx`, `ReviewStep.tsx`, `AssessmentsPage.tsx`;
  - `reports/ReportsPage.tsx`: `ProgramBody` is reusable, finalized reports sit under the program report, and the trace states multiple definitions;
  - `reports/data.ts`;
  - `sections/SectionsPage.tsx` (progress filters);
  - `App.tsx` (two routes);
  - CSS;
  - the OpenAPI document and types;
  - two existing tests updated for the new Submit step and the Home request.
- **End-to-end:**
  - `e2e/workflow.spec.ts`;
  - `global-setup.ts` and `tools/e2e_section.py --workflow` (a synthetic program, responsible for the course, with a Director).
- **Documents:** this report; `TRACEABILITY_MATRIX.md` §5.9; `PROJECT_STATUS.md`.

No migration: the schema (database design §5.8, §5.10) and its triggers were created in I-0.

## 3. Requirements Addressed (plan §10.2, I-8 row)

| Criterion | Status at I-8 |
|---|---|
| AC-27.1 – AC-27.3, AC-27.5 – AC-27.8 | Complete |
| AC-28.1 – AC-28.3 | Complete |
| AC-04.2 | Completed here: the snapshot shows the program's name and state recorded at finalization |
| AC-06.5 | Completed here: sections, evidence, mappings and submission while pending; finalization refused for everyone, naming the assignment; Administrator reopening after a return to pending; Administrator tasks; progress view |
| AC-07.1, AC-08.4 | Completed here: a finalized report keeps the earlier versions and unchanged results after a PLO, CLO and mapping revision |
| AC-11.5 | Completed here: every status, the filters, sections not yet finalized |
| AC-16.4 | Completed here: a correction after finalization requires reopening and creates a new version |
| AC-18.2 | Completed here: a mode change is refused once submitted or finalized and allowed when returned |
| AC-22.3, AC-29.1 | Completed here: official results include only finalized assessments, through the real workflow; preliminary and finalized are distinguished |
| AC-24.4 | Completed here: a snapshot keeps the values recorded at finalization; official reports read values at their revision |
| AC-22.4 | Completed: mapping versions are recorded in the manifest |
| AC-27.4 | Part: reopening with a reason creates a new cycle and keeps the finalized one. The BR-R08 exception is I-10. |
| AC-28.4 | Part: snapshots cannot be updated (trigger; tested). Reissue under BR-R08 is I-10. |

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **420 passed** (14 new; 3 added after REV-041, 1 after REV-042) |
| Backend: ruff, mypy `--strict`, import-linter | Clean |
| Frontend: Vitest | **70 passed** (7 new; 2 existing tests updated) |
| Frontend: ESLint, `tsc` | Clean |
| End-to-end, Chromium | **14 passed**, including the new workflow journey with axe on Home, the submit dialog, the submitted workspace, the review queue, the finalize dialog and the history |
| End-to-end, Firefox | Passed in CI (run 47833239019). Firefox does not launch on this workstation. |

**Worked checks in `test_workflow.py`:**

- **AC-27.1/27.2:**
  - the full path, in progress → submitted → returned → submitted → finalized, with five events and five audit records, and no comment text in the audit;
  - a Director and an Administrator cannot submit, and the Director cannot change evidence;
  - the return comment's first line appears on the instructor's task.
- **AC-27.8, BR-R15:**
  - a Mathematics Director cannot return, finalize or reopen a CS-responsible section;
  - a Director through the Computing department can finalize;
  - the Administrator is refused while an eligible Director exists, and may finalize when none does, or when the only one submitted it;
  - a read-only Director is refused;
  - the eligible-Director query includes program and department grants and excludes Mathematics and read-only Directors.
- **AC-28.1/28.2:** the AC-15.4 scenario with CSC 201 and 310 finalized and CSC 320 submitted.
  - The preview names included and not-included sections.
  - The snapshot holds 49/13 (N 52) with a manifest of exact values.
  - After later changes, the stored model and hash are unchanged, an UPDATE is refused, and reproduction reports `reproduces: true`. The changes were: a PLO target, the PLO, the CLO and the mapping revised from Spring, the program renamed and discontinued, and CSC 310 reopened, corrected and refinalized.
  - The snapshot shows the name and state of the time, and the target then.
  - The live report shows 55/13 with the new target.
- **Reproduction detects change:** altering one stored attainment yields exactly `report.plos[0].card.attainment`.

## 5. Decisions and Clarifications (plan §11.3)

1. **Reassignment** (AC-27.6). REQUIREMENTS_REVIEW says that after reassignment "the assessment then becomes theirs to submit". So the assignee alone changes evidence and mappings and submits. The section's instructors keep read access, and the unit appears in the assignee's assessment list and tasks. A finalized assessment is reopened before it can be reassigned, because its cycle is immutable.
2. **Return authority.** Directors of the responsible program (R) return assessments. Under owner decision D-131, an Administrator may also return one whenever the BR-R15 fallback lets them finalize it (architecture v1.2 §7). AC-27.3 restricts finalization only, so a Director who submitted an assessment may still return it.
3. **Eligible Directors** (BR-R15 fallback): active accounts with a Director grant with manage scope covering the responsible program, at any level, other than the submitter. Read-only Directors are not eligible.
4. **Finalize explanations.** Anyone who may read the section and asks to finalize is told why they cannot, including the pending-assignment message, which AC-06.5 requires for every user. A section the caller may not read is refused without detail (AC-03.1).
5. **Periods.** A program report is finalized for an Administrator-defined period. A period that spans more than one term is refused, because multi-term aggregation is post-MVP (MR-35, CAL-012). Until an Administrator defines the period, the page says so.
6. **Several snapshots per period.** A program report may be finalized again, for example after a section is reopened and refinalized. Each snapshot is kept and listed, newest first; none is replaced.
7. **What reproduction compares.** It compares every calculated value. It does not compare names and states: labels, the program's name and state, unit states and withheld-section counts. Those are recorded as they were (AC-04.2) but can change later without any version (for example, a section renumbered, or a withheld record added to an unfinalized section).
8. **The preview** lists section names only to a caller who may finalize; others see counts.
9. **AC-28.3 in the MVP.** Every program report is single-term, so different definitions meet in two places:
   - the snapshot list: a report whose outcome definitions or methodology differ from the newest one is labelled;
   - a trace node whose units were finalized under different CLO versions, which shows the number of versions.

## 6. Assumptions

- Terms marked closed contribute no tasks.
- The review queue shows every open term by default.
- Program report finalization does not take the revision clock (database design §6.3). It runs in one repeatable-read transaction, so the model, the manifest and the reproduction see the same data.

## 7. Known Limitations

- **BR-R08 reissue** (AC-27.4, AC-28.4 exceptions; AC-16.6) is I-10. Snapshot deletion is already refused unless the purge guard is present.
- **Tasks still to come:** findings flagged for review (I-9) and corrections not yet recorded (I-10). There are no email notifications in the MVP (AC-27.7).
- **The Administrator dashboard** shows the task list ("Attention"). The terms, users and audit summaries of UI design §5.3 are reached through Admin, and the Director dashboard's "curriculum health" line through the curriculum map; neither is repeated on Home.
- **Official reports and the report revision.** As in I-7, an official report reads its metadata, and now its configured values, at the latest finalization revision among the term's finalized units. Finalizing a section of another program can therefore make a value revised since then appear in this program's live official report. Snapshots are unaffected: they pin their own revision.
- **Cost.** Finalizing builds the report twice (the model and the reproduction) plus the manifest. Each restricted viewer's live or snapshot read also builds their readable live reports and loads the term's readable snapshots (D-129; REV-041 I8-002). Both go to the I-12 load test (architecture §15: finalization ≤ 30 s).
- **The fallback test** narrows the eligible-Director lookup to the test's own users, because the shared test database keeps institution-wide Directors created by other tests. The query itself is tested unnarrowed in the same test.

## 8. Outstanding Questions and Actions for the Owner

- **REV-041** (`docs/reviews/REV-041-RESPONSE.md`): all three findings corrected; no owner decision needed.
  - Reproduction uses the manifest's recorded scope (I8-001).
  - Suppression covers the viewer's readable snapshots of the term (I8-002).
  - Definitions are compared over complete PLO sets, CLO versions and replacements, and a report combining CLO versions is labelled (I8-003).

- **REV-042** (`docs/reviews/REV-042-RESPONSE.md`): Codex confirmed the REV-041 corrections and recommended approval. Its one Low finding is corrected: a finalized report shows the period name recorded when it was finalized (I8-004).

- **Return during the fallback: decided (D-131).** An Administrator who may finalize as the fallback may also return the assessment for revision. Implemented in `assessment.return`, with the workflow state, review queue and fallback wording updated. Tested in `test_ac_27_8_…` (return in the fallback and refused outside it) and `test_ac_06_5_…` (refused while pending).
- Confirmation of the clarifications in §5, particularly item 1 (reassignment) and item 5 (single-term periods).

## 9. Recommended Next Steps

1. **Owner:** approve I-8 and its merge into `main`.
2. **Development agent:** I-9 (findings and export) once I-8 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47833239019 | `08ffd3e` | Passed | Passed | Passed |
| 47837892875 | `292b271` (REV-041 corrections) | Passed | Passed | Passed |
| 47861094121 | `a6a7788` (REV-042 correction) | Passed | Passed | Passed |
| 47921170231 | `c6cb1e2` (D-131) | Passed | Passed | Passed |
