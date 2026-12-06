# Development Response to REV-031 — I-2 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-031-I-2.md` (2026-12-05; the report's own ID is I2-REV-001) |
| Response date | 2026-12-05 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-2-administration` at `1bdf865` |
| Revised work | `backend/src/argos/curriculum/frameworks.py`; `backend/src/argos/api/reference.py`; `backend/tests/api/test_admin_reference.py`; `frontend/src/admin/TermsPage.tsx`; `frontend/src/admin/admin.test.tsx`; `frontend/e2e/admin.spec.ts`; `frontend/src/api/openapi.json` and `schema.d.ts` (regenerated); `I-2-REPORT.md`; `PROJECT_STATUS.md` |
| Original review report | Not modified. The request named `REV-030-I-2.md`; no such file exists, and `REV-031-I-2.md` is the I-2 review. |

## 1. Summary

**Both findings are accepted.** No owner decision is needed.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I2-001 Existing framework versions can gain outcomes (High) | Accepted | The operation that added an outcome to an existing version is removed, from both the service and the API | No |
| I2-002 Planned term sequence cannot be edited in the screen (Medium) | Accepted | The Terms screen has an Edit action for each term; the sequence field is offered only while the term is planned | No |

## 2. Finding-by-Finding Response

### I2-001 — Existing framework versions can gain outcomes (High)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- DA-05 and database design §5.4 say a changed outcome set is a new framework version.
- `add_outcome()` (`POST /frameworks/versions/{id}/outcomes`) inserted into any existing version without checks. After adoption (I-3), that would make the recorded version's outcome set differ from the one the program adopted.
- Neither the Frameworks screen nor any test called the endpoint, and no approved requirement needs it. AC-09.1 records a version together with its outcomes, which `create_version()` already does.

**Correction.**

- Removed `add_outcome()` from `curriculum/frameworks.py` and its route and schema use from `api/reference.py`.
- With it gone, no operation changes an existing version's outcome set. The module docstring states the rule.
- Correcting an outcome's text stays as it was: allowed in place, with an audit record, only while no PLO has adopted it (DA-05, AC-09.2).
- Regenerated the OpenAPI document and the client types. The route is gone from both.

I removed the operation rather than guarding it, for two reasons:
- A check based on adoption would still let a version gain outcomes before adoption, while it is the version in effect. That conflicts with DA-05's "a changed outcome set is a new framework version", which has no adoption exception.
- Nothing needs the operation.

**Verification.**

`test_admin_reference.py::test_da_05_a_recorded_version_never_gains_an_outcome` covers each of the reviewer's acceptance criteria:
- Adding an outcome to a recorded version is refused (the route no longer exists).
- Recording a new version with the changed outcome set returns 201.
- The original version keeps its single outcome, and its audit history holds only its creation.

A note on the third criterion ("a previously adopted version retains its original outcomes"). PLO adoption arrives in I-3, so I-2 cannot create a real adoption. With no operation that changes an outcome set, the property holds whether or not a version has been adopted. I-3 will add an adoption-specific test when PLO adoption exists.

### I2-002 — Planned term sequence cannot be edited in the delivered screen (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. UI design §10.4 and AC-05.4 say a term's sequence is editable while it is planned. The backend `PATCH /terms/{id}` enforced that, but the screen had no way to call it.

**Correction.** In `frontend/src/admin/TermsPage.tsx`:
- Each term and session row has an **Edit** action. It opens a form with the code, name, academic year, dates and submission deadline. The form replaces the "Add term or session" form while it is open.
- **Sequence** appears as an editable field only for a planned term:
  - for an active or closed term, the form states "Sequence N is fixed because the term is active/closed" and leaves the sequence out of the request;
  - a session has no sequence of its own, so none is shown.
- The save sends the record's version in `If-Match`. A stale save shows the standard conflict guidance ("Someone else changed this record. It has been reloaded; check it and try again."), and the list reloads.
- After a save, the list reloads in sequence order.

**Verification.**
- Component tests in `admin.test.tsx`, one per acceptance criterion:
  - A planned term's sequence change sends `If-Match` with the version and the new sequence, then shows the new order.
  - An active term's form offers no sequence field and leaves the sequence out of the request.
  - A stale edit (412) shows the conflict guidance.
- Backend: `test_ac_05_4_a_planned_term_sequence_can_be_corrected`. A planned term's sequence change returns 200 and is audited; reusing the old version returns 412. The existing lifecycle test already shows that an active term's sequence change returns 422.
- End-to-end on Chromium: the Administrator journey now opens the edit form for the new term, runs axe on it (no violations), changes the sequence and sees it in the table.

## 3. Test Results After the Corrections

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **339 passed** (2 new) |
| `make lint-backend` (ruff, format, `mypy --strict`, import contracts) | Clean |
| Frontend: Vitest | **28 passed** (3 new) |
| Frontend: ESLint, `tsc` | Clean |
| End-to-end on Chromium, with axe | **6 passed** (the admin journey extended) |
| CI | **Passed:** run 47599108777 at `048bcce` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

None. Both corrections bring the code into line with approved DA-05, AC-05.4 and UI design §10.4.

## 5. Readiness

Ready for Codex follow-up review of I2-001 and I2-002.
