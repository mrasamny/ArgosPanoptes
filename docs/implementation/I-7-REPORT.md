# Increment Report — I-7 Resolution and Reports

| Field | Value |
|---|---|
| Increment | I-7 Resolution and reports (implementation plan v1.0 §3) |
| Branch | `impl/i-7-reports` (from `main` at `e90c16e`) |
| Date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Status | **Approved and merged (D-130)** after REV-037 – REV-040 |

## 1. Work Completed

| Plan item (§3, I-7) | Delivered |
|---|---|
| Distinct-evidence resolution across sections, courses and programs (database design §8) | `resolution/service.py` selects the units of a term, with or without its sessions. **Official** means finalized units read at their finalization revision (BR-R05; D-103 (a): a reopened unit keeps its finalized results). **Preliminary** means each unit's current cycle, read at the current revision; units marked not required are left out. Units under a purge hold are excluded. Per unit, E(CLO) comes from its direct instruments, latest evidence versions and active mappings, with the CLO active at the term. E(PLO) adds the program's own CLO→PLO mappings, which must be active and confirmed, with the PLO active and the course in the curriculum, all at the unit's term and revision. Results are sets of evidence-version identifiers (BR-R04). |
| Section, course and program report models | `reporting/reports.py`, built on `reporting/model.py`; every result comes from one engine call (AC-21.5). **Section** (AC-29.5): per CLO, a result card and exclusions by reason, with the unit's status. **Course** (AC-21.3, AC-29.5, AC-29.6): pooled CLO results with a breakdown by unit, each unit's instruments and observation counts, the "not like-for-like" note, and withheld units. **Program** (AC-30.1): per PLO, the card (attainment, N, datasets, sections, % at or above the threshold, targets, coverage, diagnostic, contributions and indicators), framework outcome codes (AC-09.3), withheld sections (AC-15.4) and the trace (AC-30.2). The program report also lists contributing courses (AC-06.3), the coverage map ("addressed" against "evidence collected" and "expected", AC-10.3, AC-10.4), units with evidence, withheld or never imported (AC-23.3), shared-course evidence (AC-30.3) and a cross-program caution (AC-30.4). |
| The visibility filter (BR-R09) | `reporting/visibility.py`: one function per report kind, applied to the model before serialization, on a deep copy (architecture §11). Full-detail viewers (Administrators, and Directors with manage scope over a course's responsible program) see everything, with small-population badges (AC-31.2). Restricted viewers see course × term as their smallest unit: no section, instrument or dataset nodes or identifiers. A course unit below 5 observations is suppressed, and the smallest other restricted unit is suppressed with it so the first cannot be recovered by subtraction (complementary suppression, AC-31.1). Instrument detail collapses to a course line; the instrument-share warning stays, unattributed; the group-graded flag moves to the course line (UI design §11.5). An instructor sees the course aggregate, their own units, and anonymized other units, under the same suppression (AC-29.4). Each response schema names every field, so nothing unnamed can be serialized. |
| Result card, charts with tables, trace, contribution analysis, coverage | The reports area (`/reports`): one filter bar (term, include its sessions, official or preliminary, program, course, section, PLO and CLO; AC-29.2), kept in the address. The result card (UI design §11.2) states OFFICIAL or PRELIMINARY in text and gives target comparisons in words. The diagnostic is labelled and less prominent than official attainment (AC-24.3), and indicators sit under their own label. Four bar charts (distribution, actual versus target, official versus diagnostic, contributions), each with a caption stating period, methodology, N and meaning, and a data table (AC-29.3). The trace drills from PLO to CLO, course, section, instrument and dataset, to the depth the filtered model allows. The statistical-limitations statement appears on every report (AC-26.5). |
| Access | Rules `report.program.view` (Administrators, Directors and stakeholders of the program; not instructors), `report.course.view` (Administrators; Directors and stakeholders of any program whose curriculum includes the course; the course's instructors that term) and `report.course.full` (BR-R09 full detail). Section reports use the I-5 section rule (full-detail viewers only). `GET /reports/scope` lists what the caller may report on, for the filter bar. |

## 2. Files

- **Backend, new:** `reporting/model.py` (configuration, result card, brief); `reporting/reports.py` (section, course and program models); `reporting/visibility.py` (the filter); `api/reports.py` (four routes and their schemas).
- **Backend, changed:**
  - `resolution/service.py`: generalized to units of a term under a basis, per-unit E(CLO), program paths, frequencies, exclusions and engine datasets;
  - `access/model.py`: `CourseReportResource`;
  - `access/policy.py`: three report rules;
  - `api/__init__.py`: the blueprint;
  - `api/mapping.py`: an I-6 schema renamed (`PreviewTargets`), because its name collided with a curriculum schema in the OpenAPI document.
- **Backend tests:** `tests/api/test_reports.py` (9 tests).
- **Frontend, new:** `reports/ReportsPage.tsx` (filters and the three views); `reports/ResultCardView.tsx` (card, indicators, charts, tables, "How this was calculated"); `reports/charts.tsx`; `reports/data.ts`; `reports/reports.module.css`; `reports/reports.test.tsx` (3 tests).
- **Frontend, changed:** `App.tsx` (`/reports`); `shell/Layout.tsx` (the Reports header item); `shell/help.ts`; the OpenAPI document and types.
- **End-to-end:** `e2e/reports.spec.ts`; `global-setup.ts` (its own synthetic course).
- **Documents:** this report; `TRACEABILITY_MATRIX.md` §5.8; `PROJECT_STATUS.md`.

No migration.

## 3. Requirements Addressed (plan §10.2, I-7 row)

| Criterion | Status at I-7 |
|---|---|
| AC-05.2 | Complete (R-04: 207/57 with sessions, 120/30 without) |
| AC-21.2, AC-21.3, AC-21.5, AC-21.6 | Complete |
| AC-22.1, AC-22.2 | Complete |
| AC-22.4 | Complete for methodology, configured values and evidence versions on every result; mapping versions are recorded in the snapshot manifest at I-8 (see §7) |
| AC-23.1 – AC-23.3 | Complete |
| AC-25.1, AC-25.3, AC-25.4 | Complete |
| AC-29.2 – AC-29.6 | Complete |
| AC-30.1 – AC-30.4 | Complete |
| AC-31.1, AC-31.2 | Complete |
| AC-03.2 | Complete |
| AC-06.3; AC-09.3; AC-10.3; AC-10.4; AC-15.4 (206/56, "1 section withheld"); AC-18.4; AC-18.5; AC-24.1; AC-24.3; AC-26.3 – AC-26.5 | Completed here |
| AC-22.3, AC-29.1 | Part: official results include only finalized units, term-effective mappings and direct evidence; preliminary results are labelled. I-8 completes them with finalization itself. |

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **403 passed** (14 new; 3 added after REV-037, 1 after REV-038, 1 after REV-039; 1 extended after REV-040) |
| Backend: ruff, mypy `--strict`, import-linter | Clean |
| Frontend: Vitest | **63 passed** (3 new) |
| Frontend: ESLint, `tsc`, production build | Clean |
| End-to-end on Chromium, with axe-core on the report and its expanded charts and tables | **13 passed** (1 new) |
| End-to-end on Firefox | Passed in CI (§10) |

**Worked examples, hand-computed.** Each scenario is built through the API, then finalized by setting the stored state; I-8 will provide the real finalization.

| Example | Expected values |
|---|---|
| AC-15.4 / AC-31.1 / AC-31.2 | PLO 2 = 206/56 (103/28), shown 3.68. Three sections and one withheld. A restricted viewer sees CSC 320 suppressed, CSC 310 suppressed as its complement, CSC 201 shown and the total 3.68 (N 56), with no section labels or instrument names anywhere in the response. A full-detail viewer sees CSC 320 at 2.50 (N 4) with the badge. |
| AC-05.2 | 69/19 (3.63) over 57 observations with sessions; 4.00 over 30 without. |
| AC-22.1 / AC-18.4 | 7/2 (3.50) over 40 observations and 2 datasets, not 220/60. |
| AC-24.1 / AC-18.5 / AC-25 (Items mode) | 47/11 (4.27) over 330 observations; diagnostic 13/4 (3.25); difference 1.02. Coverage 2 of 2. The exam has 10 mapped items, 300 observations and a 90.91% share; the capstone is flagged group-graded. |
| AC-18.5 (Total mode) | 13/4 (3.25) over 60 observations; the exam share is 50.00%. |
| AC-21.3 / AC-29.6 | 169/49, pooling the sections, with the "not like-for-like" note. A restricted Director sees course aggregates only. An instructor sees their section, and two anonymized others: one suppressed and its complement. |
| AC-22.2 / AC-30.3 / AC-23.2 / AC-10.3 | CS and Mathematics pool the same evidence versions. The result is "incomplete coverage", 1 of 2 mapped and 1 of 2 expected. The coverage map distinguishes "addressed" from "evidence collected". |

Warning and flag expectations are derived from the thresholds each result records, because the institutional settings are shared by the whole suite. With the defaults, every flag in AC-24.1 and AC-25.2 is raised.

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour.

1. **Report scope is a term, with or without its sessions.** Multi-term periods are post-MVP (CAL-012, MR-35). A session is not a scope on its own: choose its term.
2. **Official before I-8.** Nothing can be finalized until I-8, so official reports are empty ("not assessed") until then; the preliminary view shows current evidence, labelled. The filter defaults to official, as the reports' purpose is official results.
3. **Complementary suppression chooses among restricted units only.** Hiding a unit the viewer already sees in full would protect nothing. **Open question for the owner (§8):** in a mixed view, where a viewer is full-detail for every other course of a PLO and restricted for only one small course, that course's figures can be derived from the PLO total minus the courses the viewer sees. No restricted complement exists to hide, and AC-31.1 requires the PLO total to be shown. **Decided by the owner (D-128): accepted; the total stays visible and the limitation is documented.**
4. **Trace nodes** below course level follow the course's suppression: a CLO-of-course node below 5 observations is suppressed for restricted viewers, with the same complementary rule among restricted nodes.
5. **An instructor's anonymized comparison** (AC-29.4; UI design §6.7) labels other units "Another section", orders them by observation count rather than by result, and applies primary and complementary suppression. With exactly one other unit, its figures equal the course total minus the instructor's own; that is inherent in showing the course aggregate (AC-29.4) and is noted here.
6. **"Sections" on a PLO card** counts the reporting units contributing evidence; withheld sections are counted separately, among courses with a CLO mapped to the PLO.
7. **The diagnostic's CLO list (m)** contains the CLOs the program maps to the PLO at the term (active, confirmed, course in the curriculum), plus any CLO actually reached. Each CLO's pool holds only evidence whose unit's path reaches the PLO (REV-037 I7-002).
8. **The report revision** (REV-037 I7-003). Official reports read their metadata (CLOs, PLOs, curriculum, codes, sharing) at the latest finalization revision among their units, and always report a CLO or PLO the evidence reaches, so a later curriculum edit cannot change an official report. Preliminary reports read the current revision.
9. **The diagnostic and suppression** (REV-037, REV-038 I7-001). One rule decides which of a course's CLOs a restricted viewer may not see (below 5, plus a complement), and the course report, the trace and the diagnostic all apply it. When exactly one assessed diagnostic CLO is unknown to the viewer across the course and program reports, the diagnostic's value, difference and flag are withheld.
10. **Consistent suppression per viewer** (D-129; REV-039 I7-004). A course hidden in any report a restricted viewer may read for the scope is hidden in all of them, including its course report; complements are re-checked across the viewer's program reports until stable. The calculation covers every program report the viewer may read, including those of discontinued programs (REV-040 I7-005).

## 6. Assumptions

- Course codes ("CSC 201") are unique, so contribution shares can be grouped by course code.
- The section report is for full-detail viewers only (the section rule from I-5): its instruments and datasets are below course × term.

## 7. Known Limitations

- **No finalization yet** (I-8). Official results are tested by setting the finalized state directly. Snapshots, manifests (including the mapping versions each result used, AC-22.4) and program-report finalization are I-8.
- **Export** (Markdown and CSV) is I-9. The filter is already the single function those serializers will use.
- **A small restricted course derivable from a PLO total** by a viewer full-detail for every other course (D-128).
- **Report cost for restricted viewers** (D-129): each course or program report request builds every program report the viewer may read for the scope; measured by the I-12 load test.
- **Charts** are horizontal bars in HTML with hover titles, value labels and a table. They have no interactive crosshair, and none is needed for bars.

## 8. Outstanding Questions and Actions for the Owner

- **REV-037** (`docs/reviews/REV-037-RESPONSE.md`): all three findings corrected; no owner decision needed.
- **REV-038** (`docs/reviews/REV-038-RESPONSE.md`): I7-001 completed across reports; no owner decision needed.
- **REV-039** (`docs/reviews/REV-039-RESPONSE.md`): I7-004 corrected under the owner's decision D-129.
- **REV-040** (`docs/reviews/REV-040-RESPONSE.md`): I7-005 corrected; the consistency calculation now includes discontinued programs' reports. No owner decision needed.

- **Clarification 3 (privacy edge case):** decided by the owner (D-128). The PLO total stays visible, and a small restricted course that can be derived from it by a viewer full-detail for every other course is a documented limitation.
- Optional confirmation of clarifications 2 and 5.

## 9. Recommended Next Steps

1. **Codex:** independent review of I-7.
2. **Owner:** approve I-7 and its merge into `main`.
3. **Development agent:** I-8 (workflow and snapshots) once I-7 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47713918310 | `602884b` | Passed | Passed | **Failed:** the reports journey read the section's heading before it had loaded (Firefox) |
| 47714770541 | `ed5abe2` | Passed | Passed | Passed (the journey now waits for the heading) |
| 47735180365 | `cb37552` (REV-037 corrections) | Passed | Passed | Passed |
| 47737293007 | `b702b41` (REV-038 correction) | Passed | Passed | Passed |
| 47739236007 | `becd9b1` (REV-039 correction) | Passed | Passed | Passed |
| 47812782574 | `2cb26ee` (REV-040 correction) | Passed | Passed | Passed |
