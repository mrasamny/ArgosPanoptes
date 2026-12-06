# Increment Report — I-5 Anonymous Evidence

| Field | Value |
|---|---|
| Increment | I-5 Anonymous evidence (implementation plan v1.0 §3) |
| Branch | `impl/i-5-evidence` (from `main` at `1d99e54`) |
| Date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Status | **Approved and merged (D-125)** after REV-035 |

## 1. Work Completed

| Plan item (§3, I-5) | Delivered |
|---|---|
| The anonymous payload schema and its server validation | Schema version 1 (architecture §8.2). Unknown fields are refused, not ignored, and their names are not echoed in errors. Raw scores are exact decimals. Capped and floored counts must agree with the scores. A maximum of 0 or a minimum not below the maximum is refused (AC-17.3). |
| Instruments and components (immutable identity, replacement) | An instrument is identified by its unit and a user-confirmed key, and a component by its key. A component whose level or type changes is retired and replaced (DB-11), never changed in place. A component left out of a replacement is retired. A change of evidence type or group grading creates a new instrument version; a change to name, type or date is made in place. |
| Standardized-CSV adapter and template | One row per score or group of equal scores, or per group of excluded observations. The template and instructions are generated in the browser. The file is checked before parsing: spreadsheet, macro-enabled, archive, binary, non-UTF-8 and files over 2 MB are refused. A malformed or inconsistent file is refused whole, with line numbers and without quoting scores. |
| Manual entry | One instrument at a time, with components entered as a score-frequency table or as individual scores, plus excluded observations by reason (AC-14.6). It produces the same working model as the CSV, so both routes send the same payload apart from the source (AC-13.10). |
| Eligibility declarations | The count is entered in the same submission (AC-14.2). Below the largest component N it is refused, both in the browser and on the server. With no count, or fewer than 5, nothing computed is shown and no scores are kept (AC-14.3, AC-14.7). A changed count creates a new declaration version. It is audited without the count (DB-07). |
| Withheld records | The browser sends only the instrument names. The record keeps the unit, those names, the reason, the user and the date, and no count or score (AC-15.1). |
| Preview and commit | The preview returns, per component, N, exclusions by reason, caps and floors and the normalized distribution, and, per instrument, what would change. Nothing is stored. The commit re-validates under the revision clock. |
| Fingerprints, duplicates, revisions and new administrations | Fingerprint: SHA-256 over the canonical sanitized payload for one unit and instrument. Every payload field is marked included or excluded, and a test fails on an unmarked field. An exact duplicate adds nothing (AC-16.1). A change is classified (score, definition or eligibility correction, or combined) and saved only after an explicit choice: replace, which appends versions to the latest administration, or a separate administration (AC-16.2). |
| Import screens of the workspace | Assessments list (S-03, the instructor's units) and the workspace Evidence step (S-04). The step has the privacy notice, the template, the file chooser, manual entry, the shared check-and-save step (count, withheld statement, preview, revision choice, save) and the saved evidence with each component's distribution. The section page links to its workspace for those allowed to view it. |
| R-02 rules in the adapter library (AC-17.4, I-5 part; D-117) | `r02.ts` classifies an observation by the BR-R02 precedence and tallies a component into anonymous frequencies and exclusion counts. The Canvas adapters (I-11) will use it; the anonymous inputs arrive already tallied. Tested with the R-02 example in the browser, and the resulting payload through the server. |
| Privacy tests | Every server safeguard. AC-13.12 case 3 for both inputs and case 2 for the CSV, seeded with 7.3141. Captured browser requests, browser storage, a harness dump of every table, the backend log and new temporary files are searched (plan §10.2a). |

## 2. Files

- **Backend, new:**
  - `evidence/payload.py`: rules, canonical form, fingerprint, classification and preview;
  - `evidence/service.py`: reads, preview, commit, withheld records;
  - `api/evidence.py`: the payload schema with fingerprint markings, and the endpoints;
  - `tests/api/test_evidence.py` (14 tests).
- **Backend, changed:**
  - `access/policy.py`: `unit.evidence.import` and `assessment.list`;
  - `sections/service.py`: `unit_position`;
  - `api/sections.py`: `can_view_evidence` on a section;
  - `api/errors.py`: unknown field names are not echoed;
  - `db/__init__.py` and `tests/conftest.py`: SQL parameters hidden from exception messages;
  - `errors.py`: `Conflict`;
  - `api/__init__.py`.
- **Frontend, new:** `src/assessments/`:
  - `AssessmentsPage`, `WorkspacePage`, `ManualEntry` and `ReviewImport`;
  - `evidence.ts` (the working model and payload builder), `standardCsv.ts`, `r02.ts` (BR-R02 classification and tally), `decimal.ts` and `data.ts`;
  - styles;
  - `assessments.test.tsx` (13 tests).
- **Frontend, changed:**
  - `App.tsx` (routes), `shell/Layout.tsx` (Assessments header item, help for parameterized routes), `shell/help.ts`;
  - `sections/SectionDetailPage.tsx` (workspace link) and its test;
  - the generated `api/openapi.json` and `api/schema.d.ts`.
- **End-to-end:**
  - `e2e/evidence.spec.ts` (3 tests);
  - `e2e/global-setup.ts` (sections per browser);
  - `playwright.config.ts` (the backend log kept in `.e2e/backend.log`, ignored by git).
- **Tools:**
  - `tools/e2e_section.py`: synthetic sections and instructors for the end-to-end run;
  - `tools/privacy_search.py`: searches the database dump, the backend log and temporary files.
- **Documentation:** this report; `TRACEABILITY_MATRIX.md` §5.6; `PROJECT_STATUS.md`.
- **No migration.** The evidence tables, triggers and constraints have existed since `0001`.

## 3. Requirements Addressed (plan §10.2, I-5 row)

| Criterion | Status at I-5 |
|---|---|
| AC-03.1 | Complete (user interface and API) |
| AC-12.1 – AC-12.5 | Complete |
| AC-13.3, AC-13.7 | Complete |
| AC-13.10 – AC-13.12 | Complete for the standardized CSV and manual entry: the cases plan §10.2a assigns to I-5. The student-row cases are I-11. |
| AC-14.1 – AC-14.7 | Complete |
| AC-15.1 (anonymous import), AC-15.2, AC-15.5 | Complete |
| AC-16.1 – AC-16.3 | Complete |
| AC-17.5 | Complete |
| AC-17.4 | **Complete** with the I-1 engine part (D-117): the R-02 classification and exclusion tally pass in the adapter library, and the tally previews and saves as N 28 with the approved distribution and exclusions |
| *Part:* AC-13.6 | Malformed, oversized and macro-enabled files are refused, with nothing sent or kept. The archive case is I-11. |
| *Part:* AC-15.4 | CSC 499 is withheld with its record, and the other three sections' evidence is retained. PLO 2 = 206/56 and the report wording are I-7. |
| *Part:* AC-16.4 | Evidence versions cannot be updated in place. Correction after finalization is I-8. |
| *Part:* AC-34.1 | Every I-5 action is audited, with identifiers only. |

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **380 passed** (17 new; 3 added after REV-035) |
| Backend: ruff, mypy `--strict`, import-linter | Clean |
| Frontend: Vitest | **53 passed** (14 new; 1 added after REV-035) |
| Frontend: ESLint, `tsc`, production build | Clean. The main bundle is 497.3 kB; the workspace loads on first use (29.4 kB). |
| End-to-end on Chromium, with axe-core on every I-5 screen | **11 passed** (3 new) |
| End-to-end on Firefox | Passed in CI (§10); Firefox does not start on this machine |
| CI | Passed: run 47688287642 (§10) |

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour. Items 1 – 3 interpret the architecture's payload description; **the owner may wish to confirm them** (§8).

1. **What the fingerprint excludes.** Architecture §9 includes "every field that can affect a result, a retention decision or a disclosure" and names transport metadata as the only exclusion. The following are also excluded, because none of them can affect a result, a retention decision or a disclosure:
   - the input route (`file_format`): the same evidence entered by hand and then by file is a duplicate, not a revision;
   - labels and descriptive fields: instrument and component names, instrument type and date, which are updated in place (database design §5.6);
   - the user's choice for a change (`on_change`).

   Instrument and component keys, and the evidence type, are included.
2. **The selection mode is not in the payload.** The mode is chosen in Step 2 (mapping, I-6), so a file cannot carry it. A new instrument starts in total mode, or in items mode when it has only item-level components (UI design §6.1). The mode is kept across reimports, and a mode change in I-6 appends an instrument version (AC-18.2).
3. **Fields for the Canvas adapters wait for I-11.** These are: the attempt policy, declined items, the `counted_gradebook` basis, the single-section attestation and the Canvas file formats. I-5 accepts only `standard_csv` and `manual`, with a declared count. Submissions store a null attempt policy, an empty declined-items list and no attestation.
4. **The declaration belongs to the unit.** A new count must be at least the N of every dataset that stays current after the write (AC-14.4 applied to the whole unit). That includes the unit's other instruments and the earlier administrations of an instrument in the payload. Only the latest administration of an instrument being replaced is superseded, and a separate administration supersedes nothing (corrected after REV-035 I5-001). A preview sent before the user has chosen is checked as a replacement; the save checks the choice actually made.
5. **A withheld notice for a unit that already keeps evidence is refused** (HTTP 409). That situation is the BR-R08 correction, with its confirmation, purge ledger and snapshot reissue, which is I-10. Until then the message directs the user to an Administrator.
6. **Evidence is accepted only while the assessment is a draft:** not started, in progress or returned. Once submitted, finalized or marked not required, evidence is refused. The first saved evidence, or a withheld record, moves *not started* to *in progress* (UI design §6.2), with an assessment event and an audit event.
7. **Replace and administrations.**
   - "Replace" appends new versions to the instrument's latest administration, and only for components whose content changed.
   - "Separate administration" creates datasets with the next administration number for every component in the payload. Components it leaves out are kept.
   - An explicitly declared separate administration is saved even when its scores are identical to the latest saved ones (D-124, REV-035 I5-002). Without the declaration, identical scores remain a duplicate.
   - A component left out of a replacement is retired with all its administrations. The preview lists it under "Removed" before the user confirms.
8. **Who may import.** The unit's instructors (S), and an Administrator, who may correct assessment records (architecture §7, note 1). Every write is audited. Directors read a unit's evidence only when the course's responsible program is in their manage scope (R, BR-R09); they do not import.
9. **The standardized CSV layout.** The integration report says the count is "declared in the template". The UI design (§6.4) asks for it in the form, in the same submission, and the form is what is implemented. A non-numeric score is refused with a pointer to the `non_numeric` exclusion rather than silently excluded, so no observation is lost unnoticed.
10. **Privacy hardening beyond the evidence endpoints**, both global:
    - SQL statement parameters are hidden from exception messages, so an error during an evidence write cannot carry a score into a log (AC-13.7);
    - validation errors name unknown fields only by count, because a field name is part of the request body.
11. **A grade that is not a number** has no place in BR-R02's list. It is classified `non_numeric` after "ungraded" and before "no score", the reason the database already provides (BR-R01: excluded unless an approved conversion exists). In the standardized CSV such a value is refused with a pointer to the `non_numeric` exclusion (item 9).
12. **The proxy capture in the end-to-end cases.** No reverse proxy runs in the development stack. Every request the browser sends is captured by Playwright instead, which includes everything a proxy would see from the browser. AC-13.12's database, log and temporary-file searches run after each case. The "backup" searched is a logical dump taken by the harness (plan §10.2a); I-10 repeats the searches against a backup made by the backup container.

## 6. Assumptions

- A file of anonymous scores is at most 2 MB. A payload holds at most 50 instruments, 200 components per instrument and 5,000 distinct scores per component. The request limit is 2 MB.
- For manual entry and the standardized CSV, the instrument's key is its name and a component's key is its name, compared without regard to case or repeated spaces. Renaming an instrument therefore creates a new instrument. The preview shows it as "New instrument", so the user can see this before saving.

## 7. Known Limitations

- **Mappings are not yet touched by evidence changes.** Retiring a component does not yet append inactive versions of its mappings, and a definition revision does not yet flag affected mappings for review. No component mapping can exist before I-6, which adds both.
- **The correction below 5 students** (BR-R08) is refused until I-10 (clarification 5).
- **Canvas files** are not accepted until each adapter's format is confirmed (I-11, D-112). The workspace says so.
- **AC-13.12 case 2 timing.** The end-to-end case closes the browser immediately after choosing a large file. It shows that nothing is sent while parsing, but it cannot prove that parsing had not finished.
- **A commit in which every instrument is an exact duplicate** still consumes one revision number. No row is stamped with it.

## 8. Outstanding Questions and Actions for the Owner

- **REV-035** (`docs/reviews/REV-035-RESPONSE.md`): I5-001 corrected; I5-002 decided by the owner (D-124) and implemented.

- **Optional confirmation** of clarifications 1 – 3 (§5). They interpret the architecture's payload description and change no requirement.
- No migration and nothing to run.

## 9. Recommended Next Steps

1. **Codex:** independent review of I-5.
2. **Owner:** approve I-5 and its merge into `main`.
3. **Development agent:** I-6 (mapping and the section workspace) once I-5 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47687695701 | `4df87cd`* | Passed | Passed | Passed |
| 47688287642 | `9e819d4` | Passed | Passed | Passed |
| 47702418192 | `28c7eb6` (REV-035 corrections) | Passed | Passed | Passed |

\* The commit before the AC-17.4 classifier and the documentation. Every job of the final commit passed, including the three evidence end-to-end tests with axe on Chromium and Firefox.
