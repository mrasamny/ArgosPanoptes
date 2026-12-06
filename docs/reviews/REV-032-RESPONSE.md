# Development Response to REV-032 — I-3 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-032-I-3.md` (2026-12-06; the report's own ID is I3-REV-001) |
| Response date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-3-curriculum` at `6313e92` |
| Revised work | `backend/src/argos/access/scope.py`, `access/model.py`, `access/policy.py`; `backend/src/argos/curriculum/outcomes.py`, `curriculum/mappings.py`; `backend/tests/api/test_curriculum.py`; `frontend/src/curriculum/ChangeDialog.tsx`; `frontend/src/shell/help.ts`; `I-3-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.4; `DECISION_LOG.md` (D-120, D-121); `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**All four findings are accepted.** I3-001 and I3-002 needed policy rulings, which the owner gave on 2026-12-06 (D-120, D-121). I3-003 and I3-004 were defects and are corrected.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I3-001 A program grant permits CLO edits across its owning unit (High) | Accepted | D-120: a program grant covers only the CLOs of courses its unit owns **and** its curriculum includes; unit-wide authority needs a department or college grant | Given (D-120) |
| I3-002 Same-unit programs are exempted from confirmation (High) | Accepted | D-121: every program's mapping is flagged except the course's responsible program's (all programs while the course is pending) | Given (D-121) |
| I3-003 A scheduled later mapping can hide the mapping needing confirmation (High) | Accepted | Flagging uses the version in effect at the revision's term and every later active, confirmed version; confirming resolves every flag | No |
| I3-004 Expected evidence accepts a CLO outside the term's curriculum (Medium) | Accepted | A new designation must be a CLO in effect, in a course included at the term (or at one or more terms of a period) | No |

## 2. Finding-by-Finding Response

### I3-001 — A program grant permits CLO edits across its owning unit (High)

**Classification: Accepted.**

**Rationale.** The reviewer is right. Under my reading (I-3 report §5, item 1), a Director whose grant was for one program could change the CLOs of every course its department owns, including courses that program does not teach. That reaches into other programs' definitions.

**Owner's ruling (D-120).** I offered three rules: keep unit-wide authority, the reviewer's "department grant only", or a middle rule. The owner chose the middle rule:
- A Director with a department, college or institution grant maintains every CLO of the unit's courses.
- A Director with a program grant maintains a course's CLOs only if the program's unit owns the course **and** the course is in that program's curriculum.
- Administrators maintain all CLOs.

The CS pilot Director therefore keeps the CSC CLOs taught in CS, and does not reach the unit's other courses.

**Correction.** In `access/scope.py`, `covers_owning_unit()` now also requires the granted program to be one of the course's current curriculum programs. The docstrings in `access/model.py` and `access/policy.py` state the rule.

**Verification.** `test_i3_001_d_120_program_grant_covers_clos_only_in_its_curriculum` covers the three cases the reviewer asked for:
- a CS program Director is refused for a course the same unit owns but outside CS's curriculum;
- the same Director is refused for a course in CS's curriculum that another unit owns;
- the same Director is allowed for CSC 201, which Computing owns and CS includes;
- a Director with a Computing department grant maintains the out-of-curriculum course and is still refused for the other unit's course.

### I3-002 — Same-unit programs are exempted from shared-CLO confirmation (High)

**Classification: Accepted.**

**Rationale.** D-038 says a revised shared CLO flags "other programs'" mappings, with no exception for programs in the same unit. My rule (I-3 report §5, item 2) let a second program in the owning unit keep counting a revised CLO it never reviewed.

**Owner's ruling (D-121).** The mappings of every program except the course's responsible program are flagged; while the course is pending assignment, every program's are. The responsible program is the course's owning program under D-076. The owner chose this over flagging every program, including the responsible one.

**Correction.** `_flag_other_programs()` in `curriculum/outcomes.py` now selects every mapping of the CLO whose program is not the course's responsible program. The change dialog's warning and the help text say who must confirm.

**Verification.** `test_ac_08_1_to_08_4_clos_shared_and_confirmations` now sets CS as responsible and adds IT, a second Computing program, mapping the same CLO. The revision flags MATH and IT, and leaves CS confirmed. IT's spring map shows "needs confirmation".

### I3-003 — A scheduled later mapping can hide the mapping needing confirmation (High)

**Classification: Accepted.**

**Rationale.** Confirmed by tracing the query: flagging looked at the mapping's latest version at any term. A mapping ended from summer was skipped for a spring revision, so spring kept counting the revised CLO unreviewed. The mirror case was a mapping ended from spring and mapped again from summer, bound to the old CLO version. The summer version stayed confirmed against text nobody had reviewed.

**Correction**, in `curriculum/mappings.py`:
- `flag_for_revision()` reads the mapping's timeline: for each term from which a version takes effect, the deciding version. It flags:
  - the version in effect at the revision's term, if active;
  - every later version that is active and confirmed.
- A later version that ends the mapping stays as it is.
- `pending()` lists unresolved flags.
- The confirmations list shows a mapping from its earliest unresolved flag, rather than only when its latest version is flagged.
- Confirming or ending resolves every flag at its own term, so a scheduled end keeps its term.

**Verification.**
- `test_i3_003_a_scheduled_end_does_not_hide_a_needed_confirmation`: the reviewer's case, a mapping active from fall and ended from summer, with the CLO revised from spring.
  - Before confirming: fall confirmed, spring needs confirmation, summer ended.
  - The confirmations list shows the mapping from spring.
  - After confirming: spring confirmed, summer still ended.
- `test_i3_003_a_later_scheduled_mapping_is_flagged_too`: a mapping ended from spring and mapped again from summer.
  - Before confirming: summer needs confirmation.
  - After confirming: summer is confirmed and nothing remains pending.

### I3-004 — Expected-evidence API accepts a CLO outside the selected term's curriculum (Medium)

**Classification: Accepted.**

**Rationale.** The check only required a `program_course` row, so a CLO whose course had left the curriculum, or a CLO not yet in effect, could be designated through the API.

**Correction.** In `curriculum/mappings.py`, a newly designated CLO must be in effect and active at the term, and its course's inclusion in the program's curriculum must be in effect and active then. A session is read at its term's sequence. For a period, the CLO must meet this at one or more of the period's terms, because a period's expected evidence covers all of its terms. Existing designations that are kept are not re-checked; only additions are.

**Verification.** `test_i3_004_expected_evidence_checks_the_term_curriculum`:
- refused for spring after the course's inclusion ended from spring; accepted for fall;
- refused for a period of spring and summer; accepted for a period of fall and spring;
- a CLO not in effect until summer is refused for fall.

## 3. Test Results After the Corrections

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **356 passed** (4 new; one extended) |
| `make lint-backend` (ruff, format, `mypy --strict`, import contracts) | Clean |
| Frontend: Vitest | **35 passed** |
| Frontend: ESLint, `tsc` | Clean |
| CI | **Passed:** run 47669184701 at `2db43eb` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

D-120 and D-121, given by the owner on 2026-12-06. They replace the I-3 report's clarifications 1 and 2. No other approved design changes.

## 5. Readiness

Ready for Codex follow-up review of I3-001 to I3-004.
