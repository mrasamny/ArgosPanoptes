# Increment Report — I-4 Sections

| Field | Value |
|---|---|
| Increment | I-4 Sections (implementation plan v1.0 §3) |
| Branch | `impl/i-4-sections` (from `main` at `1035fb4`) |
| Date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Status | **Approved by the owner and merged into `main` (D-123)**, after REV-034 (§11), without a further follow-up review. |

## 1. Work Completed

| Plan item (§3, I-4) | Delivered |
|---|---|
| Sections | A section of a course in a term or session, with a section number kept as text ("01" stays "01"), an optional CRN and Canvas ID, its instructors and its assessment status. Number, CRN and Canvas ID are edited in place and audited; course and term are fixed. Screens S-18 (`/sections`) and the section page (`/sections/:section`). |
| Groups | Sections of one course and term from a combined Canvas shell are grouped. A group is its own reporting unit, and its instructors are its sections' instructors. |
| Instructor assignment | Search existing accounts by name or username, assign or remove. An instructor gains access to their sections only. |
| Director instructor accounts | The reduced form from the assign dialog or the Instructors tab: display name, username, email and the sections to assign. A one-time password is shown once and must be changed at first sign-in. The account has no role, and both actions are audited. |
| "Not required" | A section's or group's assessment can be marked not required, with a reason, which takes it out of completion monitoring. It can be made required again before anything is submitted. |
| Bulk section import | The CSV is read in the browser. Each valid row is created with its instructor assignments; each invalid row is reported with its reason. No account is created, and each import is audited with its counts. |
| Progress view | Required sections and groups by status for the term, those not yet finalized, courses pending assignment, and the units marked not required. |
| Bound versions (AC-11.6) | The section page lists the CLO versions and the CLO→PLO mapping versions in effect at the section's term; a session reads its term's. |

Every section and every group is a **reporting unit** (DB-04). Each is created with its first assessment cycle, `not_started`, which the workflow (I-8) will advance.

## 2. Files

- **Backend, new:**
  - `api/sections.py`;
  - `tests/api/test_sections.py` (6 tests);
  - `tests/api/curriculum_world.py`: the shared synthetic curriculum, moved out of `test_curriculum.py` so both test modules use it.
- **Backend, changed:**
  - `sections/service.py`: section management, groups, "not required", import, progress and bound versions. A section's curriculum programs are now those with an active inclusion, and its responsible program is read directly.
  - `access/policy.py`: the section and instructor actions;
  - `api/common.py`: one shared `Created` schema, so the OpenAPI document has no duplicate schema names;
  - `api/curriculum.py`, `api/reference.py` and `api/__init__.py`.
- **Backend tests, changed:**
  - `tests/api/test_admin_reference.py`: the Administrator-only write test now leaves out section operations, which Directors may use in scope;
  - `tests/api/conftest.py`: registers the shared fixture;
  - `tests/api/test_curriculum.py`;
  - `tests/db/test_audit.py`: the test assumed no other audit event existed for program 42; it now uses an id no real program has.
- **Frontend, new:** `src/sections/` (the sections page with its four tabs, the section page, the instructor dialog, data hooks and `sections.test.tsx` with 4 tests).
- **Frontend, changed:**
  - `App.tsx` (lazy Sections routes; one `AreaOnly` guard for the Curriculum and Sections areas);
  - `shell/Layout.tsx` (the Sections header item) and `shell/help.ts`;
  - `e2e/admin.spec.ts` (a sections journey with axe) and `e2e/global-setup.ts`;
  - the generated `api/openapi.json` and `api/schema.d.ts`.
- **Documentation:** this report; `TRACEABILITY_MATRIX.md` §5.5; `PROJECT_STATUS.md`.
- **No migration.**

## 3. Requirements Addressed (plan §10.2, I-4 row)

| Criterion | Status at I-4 |
|---|---|
| AC-11.1 – AC-11.4, AC-11.6, AC-11.7 | Complete |
| AC-01.2 | Complete |
| AC-11.9 | Complete for courses (I-3) and sections |
| *Part:* AC-11.5 | Required sections by status, and those not yet finalized. Listing by every workflow status and identifying unfinalized sections in use are completed at I-8. |
| *Part:* AC-06.5 | Sections of a course pending assignment can be created, and are identified in the progress view. The finalize refusal is I-8. |
| *Part:* AC-34.1 | Every action I-4 adds is audited, each with a test (§10.1, item 8). |

Tests per criterion: `TRACEABILITY_MATRIX.md` §5.5.

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **362 passed** (6 new), no warnings |
| Backend: ruff, mypy `--strict`, import-linter | Clean |
| Frontend: Vitest | **39 passed** (4 new) |
| Frontend: ESLint, `tsc`, production build | Clean; the main bundle is 495.6 kB (the Sections area loads on first use) |
| End-to-end on Chromium, with axe-core on every I-4 screen | **8 passed** (1 new: the sections journey) |
| End-to-end on Firefox | Passed in CI (§10) |
| CI | Passed: run 47672119697 (§10) |

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour.

1. **Who manages a section ("P").** An Administrator, or a Director with manage scope over a program whose curriculum currently includes the section's course. For a shared course, the Directors of every program including it can manage its sections. Finalization authority stays with the responsible program (R, BR-R15; I-8).
2. **Who reads a section.**
   - Administrators read every section.
   - Directors and stakeholders read the sections of courses in the curricula of programs in their scope, with any access.
   - An instructor reads their own sections; a group's instructors are its sections' instructors.
   - Lists hold only readable sections (architecture §13).
3. **Instructors have no role.** An instructor is an account with section assignments. A Director's new instructor account must be assigned to at least one section the Director manages, or it would be unreachable. The account search shows the display name and username of active accounts only: at least two characters, at most 20 results.
4. **"Not required"** is the unit's assessment status, which architecture §5.1 puts in the sections module even though the status lives in the workflow table.
   - It is allowed before submission, needs a reason, and can be reversed before submission.
   - The reason is unit-linked free text, kept on the unit's own rows (the assessment record and its event). The audit event names the unit but carries no text (database design §7.3).
5. **Every section and group gets a reporting unit and assessment cycle 1, `not_started`, when created.** The workflow states (AC-27.1) arrive in I-8.
6. **Group details.**
   - A group has two or more sections, all of one course and term (also enforced by the database). A section belongs to at most one group.
   - Membership is set when the group is created; changing it is not offered in I-4, because a group's evidence (I-5) is defined by its members.
7. **A section's course and term are fixed**, since its reporting unit and evidence belong to them. Number, CRN and Canvas ID may change; a CRN is unique within a term.
8. **Import details.**
   - Instructors are existing usernames separated by semicolons.
   - A course, term and section number repeated in the file reject every row that carries them.
   - A Director's row for a course outside their scope is rejected.
   - An import takes at most 1,000 rows.
9. **Bound versions (AC-11.6)** list a mapping only on a path that applies at the section's term: the mapping, CLO and PLO are in effect and active, and the program's curriculum includes the course then. A mapping awaiting confirmation is listed with that state (REV-034 I4-001). They are read at the current revision. A finalized section will read them at its finalization revision (I-8, ADR-013).
10. **Removing an instructor is allowed at any time in I-4.** Workflow constraints, such as the responsible instructor and reassignment (AC-27.6), come in I-8.

## 6. Assumptions

- Directors may see the display names and usernames of active staff accounts when assigning instructors (UI design §10.1, "searches existing accounts").

## 7. Known Limitations

- **Sections are not deleted**, and group membership cannot be changed after creation (clarification 6).
- **Instructors have no section list of their own yet.** Their Assessments area, the section workspace, arrives in I-5. Their access is enforced now.
- **An unexplained sign-in error (HTTP 500) was seen once locally** and has not recurred; see §10.

## 8. Outstanding Questions and Actions for the Owner

- None. No migration and nothing to run.

## 9. Recommended Next Steps

1. **Codex:** follow-up review of REV-034 (`docs/reviews/REV-034-RESPONSE.md`).
2. **Owner:** approve I-4 and its merge into `main`.
3. **Development agent:** I-5 (evidence) once I-4 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47672119697 | `c275a01` | Passed | Passed | Passed |

**Local Chromium runs.** The first run with the new sections journey had one failure: an Administrator's sign-in returned an unexpected error (HTTP 500). The development server was the one Playwright starts, whose log is not kept, so the cause was not captured.

To look for it:
- I ran the suite seven more times against a server whose log was captured. Every run passed except those refused by the development throttle (5 failed sign-ins per address per 15 minutes, and the suite fails sign-ins on purpose). The log holds no 500s.
- 80 concurrent sign-ins (16 at a time, a quarter failing) against the test database raised no error, which argues against a lock conflict in the sign-in transaction.
- Three further runs after the throttle window passed 8 of 8 each.

The cause is not established. I recorded it so it can be watched for; nothing in I-4 changes sign-in.

## 11. Revision for REV-034

Codex's review (`docs/reviews/REV-034-I-4.md`) raised one finding, accepted; see `docs/reviews/REV-034-RESPONSE.md`.

| Finding | Correction |
|---|---|
| I4-001 (Medium): the section page could list a mapping whose CLO was discontinued, or whose program no longer included the course, at the section's term | Only applicable paths are listed (mapping, CLO and PLO in effect and active; course in that program's curriculum). A mapping awaiting confirmation is shown as such, and the page says it does not count until confirmed |

After the revision:
- backend: 363 passed (1 new);
- frontend: 39 passed;
- lint and types clean.

CI run 47674933810 at `b83e06f` passed every job, including end-to-end and accessibility on Chromium and Firefox.
