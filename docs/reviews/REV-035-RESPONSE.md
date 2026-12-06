# Development Response to REV-035 — I-5 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-035-I-5.md` (2026-12-06; the report's own ID is I5-REV-001) |
| Response date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-5-evidence` at `5459a12` |
| Revised work | `backend/src/argos/evidence/service.py` (`_check_unit_count`); `backend/src/argos/evidence/payload.py` (`classify`); `backend/tests/api/test_evidence.py`; `frontend/src/assessments/ReviewImport.tsx`; `frontend/src/assessments/assessments.test.tsx`; `DECISION_LOG.md` (D-124); `I-5-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.6; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**Both findings are accepted.** I5-002 needed an owner ruling, which the owner gave (D-124).

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I5-001 A new administration can leave retained N above the declaration (High) | Accepted | The count is checked against every dataset that stays current after the write | No |
| I5-002 Identical scores cannot be recorded as a declared administration (Medium) | Accepted after clarification | An explicit separate-administration declaration overrides the duplicate check | **Given: D-124** |

## 2. Finding-by-Finding Response

### I5-001 — A new administration can leave retained N above the unit's declaration (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. `_check_unit_count()` skipped every saved dataset of any instrument named in the payload. The assumption was that the payload supersedes that instrument's evidence. That holds only for the latest administration and only under "replace":
- a separate administration supersedes nothing, so administration 1 stays current;
- "replace" appends versions to the latest administration only, so earlier administrations stay current too.

In the review's example (administration 1 with N 8, then administration 2 with N 6 and a count of 6), the unit's latest declaration would fall below a retained N. That breaks AC-14.4 at unit level.

**Correction.** `_check_unit_count()` now skips a saved dataset only when both of the following hold:
- it belongs to the **latest administration** of an instrument in the payload;
- that instrument's choice is **not** "separate administration".

Every other current dataset of the unit must have an N no greater than the count. This includes the unit's other instruments and the earlier administrations of the same instrument. When there is more than one administration, the message names the administration, for example "…the 8 scores already saved for Total (administration 1)."

- A preview sent before the user has chosen is checked as a replacement, the default choice.
- The save checks the choice actually made. If the user then picks "separate administration", the save is refused with the same message and nothing is written.
- No data is corrected silently. Lowering a retained N needs a replacement of that administration, under the normal replace workflow.

**Verification.**
- `test_i5_001_earlier_administrations_bound_the_declaration`:
  - the review's 8-then-6 example is refused (422) on save and on a preview that carries the choice;
  - no version and no declaration is written;
  - an undecided preview and a replacement of the only administration are accepted;
  - with two administrations, a new administration below the retained N is refused.
- `test_i5_001_replacing_the_latest_keeps_earlier_administrations_binding`: replacing administration 2 with N 6 and a count of 6 is refused while administration 1 keeps N 8.

Both fail against the previous check.

### I5-002 — Identical scores cannot be recorded as an explicitly distinct administration (Medium)

**Classification: Accepted, after the owner's clarification (D-124).**

**Rationale.** The documents conflict. Architecture §9 and AC-16.1 make an identical fingerprint a duplicate. AC-16.2 and the requirements review (AMB-14) say only the user can tell a second administration from a re-upload, because the system has no student identifiers. As implemented, a genuine second administration whose distribution happened to match the first could not be recorded, and later observation counts would omit it. The precedence is a policy question, so it went to the owner.

**Owner decision (D-124).** An explicit declaration of a separate administration overrides the duplicate check. A re-import without the declaration is still a duplicate and adds nothing.

**Correction.**
- **Server:**
  - when the fingerprint matches and the instrument's choice is `new_administration`, `classify()` returns `new_administration` instead of `duplicate`;
  - the commit then saves the next administration, using the path already used for declared administrations;
  - the submission row and the `evidence_saved` audit event record `new_administration`.
- **Browser:**
  - the preview of an exact match still says "This matches what is already saved. Nothing will change.";
  - it now also offers an unticked checkbox: "This is a separate administration with the same scores (the assessment was given twice)";
  - the declaration is sent only when the box is ticked.
- No API schema change: `classification` was already a string, and the database ENUM already has `new_administration`.

**Verification.**
- `test_i5_002_declared_administration_with_identical_scores`:
  - without the declaration, the preview and the save report a duplicate and add no submission;
  - with it, the scores are saved as administration 2 with the same N, and the submission and audit event are classified `new_administration`;
  - repeating the file without the declaration is again a duplicate.
- Vitest, "offers a declared separate administration for an exact match …": the box starts unticked, and `on_change: "new_administration"` is sent only when it is ticked at save.

## 3. Test Results After the Corrections

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **380 passed** (3 new) |
| Backend: ruff, ruff format, mypy, import-linter | Clean |
| Frontend: Vitest | **53 passed** (1 new) |
| Frontend: ESLint, `tsc`, production build | Clean |
| End-to-end on Chromium | **11 passed** |
| OpenAPI document | Regenerated; unchanged |
| CI | **Passed:** run 47702418192 at `28c7eb6` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

- **D-124 (I5-002):** decided by the owner in this session, and recorded in the decision log.
- I5-001 needs no approval: it applies AC-14.4 as approved.
- The I-5 report's optional confirmations (§5, items 1–3) are still open, as the review notes.
