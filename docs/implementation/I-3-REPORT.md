# Increment Report — I-3 Curriculum

| Field | Value |
|---|---|
| Increment | I-3 Curriculum (implementation plan v1.0 §3) |
| Branch | `impl/i-3-curriculum` (from `main` at `aad1449`) |
| Date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Status | **Approved by the owner and merged into `main` (D-122)**, after REV-032 and REV-033 (§11). |

## 1. Work Completed

| Plan item (§3, I-3) | Delivered |
|---|---|
| Courses and curriculum inclusions | A course is stored once (subject + number) with the CRS-001 attributes. It is included in programs' curricula through versioned inclusions, each required or elective and effective from a term; ending an inclusion is a new version. Screens S-16 (`/curriculum/courses`, `/curriculum/courses/:course`). |
| Responsible program | Set or cleared by an Administrator only, from the programs whose curriculum includes the course now; audited. Without one the course is *pending assignment*. The responsible program's inclusion cannot end until another is assigned or the assignment is cleared (AC-06.6). |
| PLOs and CLOs with the change dialog and versioning | Creation, and one change dialog for every change: **wording only** (code, title, description corrected in place, audited), **revision** (a new version from a later term, with the comparability declaration and its justification), **replacement** (a new outcome naming its predecessor, which is discontinued) and **discontinuation**. PLOs on S-14 (`/curriculum/programs/:program`); CLOs on the course page. |
| Targets and performance categories | Program, PLO and CLO values of the three measures as term-effective versions on the revision clock; each measure resolves separately (outcome, else program, else institution); an empty value clears a level. Performance categories per program, term-effective, checked for contiguity on 0 – 5. Tabs on S-14. |
| Framework adoption | A Director picks a framework version and ticks outcomes; each becomes a PLO with the framework's code and text and a 1:1 PLO→outcome mapping, with no typing. |
| CLO→PLO and PLO→outcome mappings | Program-specific, effective-dated, history kept. A CLO is mapped only from a course in the program's curriculum at the term, and only between outcomes in effect. Map on S-15 (`/curriculum/programs/:program/map`); outcome mappings on S-14. |
| Needs-confirmation | Revising a CLO flags the mappings of every program except the course's responsible program (every program while the course is pending assignment), whatever unit owns them, "needs confirmation" from the revision's term (D-121; REV-032 I3-002). This includes later scheduled versions (REV-032 I3-003). Flagged mappings do not contribute until confirmed. S-17 (`/curriculum/confirmations`) shows the old and new text side by side, with Confirm or End. |
| Curriculum map and gap analysis | For a term: course–program, course–CLO, CLO–PLO and PLO–framework-outcome relationships (matrix and nested lists), and four gap lists: unmapped PLOs, unmapped CLOs, PLOs without contributing courses, PLOs reached by several paths. |
| Expected evidence | A Director designates the CLOs expected to produce evidence for a term or a period (D-029's minimal model). |
| Bulk course import | The CSV is read in the browser (nothing is uploaded as a file); a validation table, then "Create N valid rows; M will be skipped"; each row applied atomically on the server; results with reasons and a downloadable list of rejected rows; each import audited with its counts. |

Every endpoint declares its action. Program-scoped operations resolve the program from the path, course and CLO operations the course, and the decision is made before the request body is parsed.

## 2. Files

- **Backend, new:**
  - `access/positions.py`: where programs, courses, CLOs and PLOs sit in the organization, resolved at access time;
  - `curriculum/common.py`: effective terms, the version in effect, the audit helper;
  - `curriculum/courses.py`: courses, inclusions, the responsible program, the bulk import;
  - `curriculum/outcomes.py`: CLOs, PLOs, the change dialog, adoption;
  - `curriculum/mappings.py`: mappings, confirmations, expected evidence, the map and the gaps;
  - `api/curriculum.py`.
- **Backend, changed:**
  - `access/model.py` (`CourseResource`), `access/scope.py` (owning-unit scope) and `access/policy.py` (seven curriculum actions);
  - `api/security.py`: resource-scoped decisions also run before parsing;
  - `api/__init__.py`;
  - `errors.py` (`Forbidden`);
  - `settings/service.py`: scoped targets and performance categories.
- **Backend tests:**
  - new: `tests/api/test_curriculum.py` (13 tests);
  - changed: `tests/api/test_admin_reference.py`, where the Administrator-only write test now leaves out curriculum operations, which Directors may use in scope and which are tested in `test_curriculum.py`.
- **Frontend, new:**
  - `src/curriculum/`: six screens, the change dialog, the term picker, the CSV reader, data hooks, styles and `curriculum.test.tsx` (7 tests).
- **Frontend, changed:**
  - `App.tsx` (lazy Curriculum routes), `shell/Layout.tsx` (the Curriculum header item) and `shell/help.ts`;
  - `e2e/admin.spec.ts`: a curriculum journey with axe on each screen;
  - `e2e/global-setup.ts`: an Administrator per journey;
  - the generated `api/openapi.json` and `api/schema.d.ts`.
- **Documentation:** this report; `TRACEABILITY_MATRIX.md` §5.4; `PROJECT_STATUS.md`.
- **No migration.** The approved schema already had every table I-3 uses.

## 3. Requirements Addressed (plan §10.2, I-3 row)

| Criterion | Status at I-3 |
|---|---|
| AC-06.1, AC-06.2, AC-06.4, AC-06.6 | Complete |
| AC-07.2 – AC-07.5 | Complete |
| AC-08.1 – AC-08.3 | Complete |
| AC-09.2, AC-09.4 | Complete |
| AC-10.1, AC-10.2, AC-10.5 | Complete |
| AC-11.8, AC-11.9 | Complete (courses; the section import is I-4) |
| *Part:* AC-06.5 | A pending course can be included in curricula and have CLOs; the course page states that no one can finalize its sections. Sections, evidence, mappings, submissions and the finalize refusal are I-4 to I-8. |
| *Part:* AC-07.1, AC-08.4 | A revision creates a new version; an earlier term still reads the earlier version. The finalized report and section are I-8. |
| *Part:* AC-09.3 | No accreditation-organized calculation or report exists. PLO reports with the framework code are I-7. |
| *Part:* AC-10.3 | The map shows what the curriculum addresses. "Evidence collected" is I-7. |
| *Part:* AC-10.4 | Designation of expected CLOs for a term or period. Coverage reports are I-7. |
| *Part:* AC-34.1 | Every action I-3 adds is audited, each with a test (§10.1, item 8). |

Tests per criterion: `TRACEABILITY_MATRIX.md` §5.4.

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **352 passed** (339 before I-3; 13 new, each covering several criteria) |
| Backend: ruff, mypy `--strict`, import-linter (3 contracts) | Clean |
| Frontend: Vitest component tests | **35 passed** (7 new) |
| Frontend: ESLint, `tsc`, production build | Clean; the main bundle stays under 500 kB (the Curriculum area loads on first use) |
| End-to-end on Chromium, with axe-core on every I-3 screen | **7 passed** (1 new: the curriculum journey) |
| End-to-end on Firefox | Passed in CI (§10) |
| CI | Passed: run 47665711051 (§10) |
| OpenAPI document and generated types | Up to date |

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour. Items 1 and 2 are the owner's rulings D-120 and D-121, made after REV-032.

1. **Who counts as a Director of a course's owning unit ("U", AC-08.1): owner's ruling D-120** (REV-032 I3-001).
   - A Director with manage scope over the department, its college or the institution maintains all of the unit's CLOs.
   - A Director whose grant is for one program maintains a course's CLOs only if the program's unit owns the course **and** the course is in that program's curriculum.
   - Directors of programs in other units (Mathematics, for CSC 201) can map the CLOs but not change them.
2. **Whose mappings a CLO revision flags (AC-08.2): owner's ruling D-121** (REV-032 I3-002). Every program's mappings are flagged except the course's responsible program's, whatever unit owns them. While the course is pending assignment, every program's mappings are flagged. Flags apply from the revision's term wherever the mapping would otherwise count the revised CLO, including later scheduled versions (REV-032 I3-003).
3. **The change dialog for PLOs and CLOs.**
   - A "correction" is wording only. Code, title and description are descriptive (architecture §14; D-032), so it never creates a version.
   - An outcome's other result-affecting field, status, changes only by discontinuation or replacement, each a new version.
   - A revision needs a term later than the latest version. A "comparable" declaration needs a justification. The schema has no column for it, so it is kept as the audit event's reason. That is allowed because the event is not about a reporting unit (DB-07).
4. **A replacement's mappings do not carry over.** The new outcome is mapped anew, so no evidence moves silently from one outcome to another (BR-R14).
5. **Performance categories need no stored initial set.** A program with no recorded set from a term or earlier uses the MR-44 initial set, Exceeds ≥ 4.00 to Below < 2.00. This replaces I-2 report §5 item 10, "I-3 creates the initial MR-44 set": a stored set would need an effective term, and a set stored from any term would leave earlier terms without one. Each result will record the set it used (MR-40).
6. **CLO targets resolve CLO → institution.** AC-08.3 says a CLO target applies in every program that maps the CLO, so it has no program level. PLO targets resolve PLO → program → institution (AC-07.5).
7. **Adopted PLO titles.**
   - The title is the outcome text when it fits in 200 characters. Otherwise it is the start of the text, cut at a word, with an ellipsis. The description always holds the full text.
   - A program adopts an outcome once; other programs may adopt the same outcome.
   - Adopted text can no longer be corrected in the framework (I-2).
8. **Course readers and scope.**
   - Every Administrator, Director and stakeholder reads the course list and course pages. Shared courses belong to other units, and the map names them.
   - Program pages (PLOs, targets, map, confirmations, expected evidence) are read within the reader's scope (D-034).
   - A Director edits a course's attributes if it is in a curriculum they manage (P).
   - Instructors read their courses from I-4, when sections exist.
9. **A Director's new course must be in a curriculum they manage**, and a Director's course row may not name a responsible program (AC-11.8, D-076). Otherwise the Director could create a course they cannot reach again.
10. **Course details fixed or normalized.** A course's owning unit is fixed once created, like a program's (ORG-003 partial). Subjects are stored in capitals.
11. **Bulk import details.**
    - A subject and number repeated in the file reject every row that carries them, rather than guessing which one is right.
    - Curricula are written `PROGRAM:TERM:required` and separated by semicolons; the template shows the form.
    - The browser checks each row's shape and the server checks again; rows the browser rejects are reported with their reasons alongside the server's.
    - An import takes at most 1,000 rows.
12. **Gap analysis definitions** (AC-10.2), for the selected term:
    - *unmapped PLO*: no mapping in effect;
    - *unmapped CLO*: a CLO of a curriculum course with no mapping to the program's PLOs;
    - *PLO without contributing courses*: mapped, but only through mappings needing confirmation or CLOs whose course has left the curriculum;
    - *several paths*: a PLO reached through two or more contributing CLOs (informational; BR-R04 still counts evidence once).
13. **Expected evidence is not versioned** (D-029's minimal model). Removing a designation deletes its row and is audited. Coverage figures are copied into snapshots (I-8).
14. **Changes take effect from a term no earlier than the item's latest change**, for inclusions, mappings, targets and categories. A change that would alter nothing is refused.
15. **Codes are unique among an owner's current outcomes.** A CLO code within its course, and a PLO code within its program, is used by at most one outcome that is not discontinued. This is a service rule; the schema stores codes in versions.
16. **The permission decision before parsing now covers resource-scoped operations** (extends I-2 report §5, item 2). The program or course is resolved from the path in the request hook, so a refused caller gets 403 before any validation.
17. **After a change on the program page, the page returns to the top**, where the result message is. Otherwise the message would be out of view, and the section tabs could sit under the sticky header (SC 2.4.11, SC 2.5.8; found by axe).

## 6. Assumptions

- The CS pilot Director's grant is for the CS program, or for its department (D-120).

## 7. Known Limitations

- **"Evidence collected" and coverage reports** (AC-10.3, AC-10.4) need finalized evidence and arrive with reports in I-7.
- **The change dialog's shared-CLO warning is general.** It says other programs that map the CLO will need to confirm, without naming them. After saving, it reports how many mappings were flagged.
- **Stakeholders have no Curriculum header item.** S-14 to S-17 list Directors and Administrators. Stakeholders can read program curricula through the API within their scope, and through reports from I-7.
- **Firefox end-to-end tests run only in CI**, as before.

## 8. Outstanding Questions and Actions for the Owner

- Clarifications 1 and 2 were ruled on by the owner (D-120, D-121).
- **Nothing to run.** No migration and no new settings.

## 9. Recommended Next Steps

1. **Codex:** follow-up review of REV-032 (`docs/reviews/REV-032-RESPONSE.md`).
2. **Owner:** approve I-3 and its merge into `main`.
3. **Development agent:** I-4 (sections and instructors) once I-3 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47665711051 | `5880630` | Passed | Passed | Passed |

Locally, the Chromium end-to-end suite passed 7 of 7 with no axe violations. An earlier local run was refused at sign-in by the development server's throttle (many sign-ins from one address within 15 minutes, including the deliberate failed-sign-in test). It passed after the window expired; the throttle table was not cleared.

## 11. Revision for REV-032

Codex's review (`docs/reviews/REV-032-I-3.md`) raised four findings. All are accepted; see `docs/reviews/REV-032-RESPONSE.md`.

| Finding | Correction |
|---|---|
| I3-001 (High): a program grant permitted CLO edits across its unit | D-120: a program grant covers only courses its unit owns that are in its curriculum |
| I3-002 (High): same-unit programs were not asked to confirm | D-121: every program except the responsible program confirms |
| I3-003 (High): a scheduled later version could hide a needed confirmation | Flags use the version in effect at the revision's term and every later active, confirmed version; confirming resolves each flag at its term |
| I3-004 (Medium): expected evidence accepted CLOs outside the term's curriculum | New designations must be CLOs in effect, in a course included, at the term (or at one or more terms of a period) |

After the revision:
- backend: 356 passed (4 new, one extended); `make lint-backend` clean;
- frontend: 35 passed; ESLint and `tsc` clean.

The change dialog and help text now say who must confirm.

**REV-033 follow-up (I3-FU-001, Low, accepted).** The §1 "Needs-confirmation" row still described the I-3 rule (programs of other units). It now states D-121, matching §5 item 2, §11, the decision log, the change dialog and the help text. The API description of the CLO change operation was aligned too. See `docs/reviews/REV-033-RESPONSE.md`.

CI run 47669184701 at `2db43eb` passed every job, including end-to-end and accessibility on Chromium and Firefox.
