# Increment Report — I-6 Mapping and the Section Workspace

| Field | Value |
|---|---|
| Increment | I-6 Mapping and the section workspace (implementation plan v1.0 §3) |
| Branch | `impl/i-6-mapping` (from `main` at `bae5ed1`) |
| Date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Status | **Approved and merged (D-127)** after REV-036 |

## 1. Work Completed

| Plan item (§3, I-6) | Delivered |
|---|---|
| Component→CLO mapping | A mapping is a versioned identity per (component, CLO). Each change appends an active or inactive version stamped with the revision clock; nothing is updated in place. The database already restricts a component to the CLOs of its own course (DB-05); the service also requires the CLO to be active and in effect at the unit's term. One component may map to several CLOs and a CLO may have several components (AC-18.3). Every change is audited with identifiers only. |
| Selection modes (BR-R03) | Total mode allows exactly one total-level component to be mapped; Items mode allows only item-level components. A refusal names the current mode (AC-18.1). A new instrument starts in Total mode when it has a total (I-5). |
| Mode change (AC-18.2, I-6 part) | Requires `confirm: true` from the API, and a confirmation dialog in the browser when mappings would be lost. One transaction appends a new instrument version with the new mode and an inactive version of each of the instrument's mappings; audited. Refused when the instrument has nothing of the new level. Possible only while the assessment is a draft or returned. |
| Copy mappings (US-19) | Lists the course's other units in the same term that the caller may view. A proposal comes first, with what would be added, what is already mapped, what is unmatched and what conflicts with BR-R03. Applying recomputes the proposal under the unit lock. Matching is by instrument and component identity (keys compared as in I-5). Cross-term copying is refused (AC-19.2). |
| The four-step workspace | Evidence, Mapping, Review and Submit are keyboard-operable tabs (React Aria), each showing its completeness ("2 of 3 mapped", "1 to check"). The selected step is kept in the address, so the checklist can link to it. |
| The validation checklist (UI design §6.6) | No evidence (blocking, unless evidence was withheld); instrument not mapped; CLO with no evidence; component with no valid scores; withheld evidence; course pending a responsible program. Also: each mapping made before its component's maximum or minimum changed, until it is kept or removed (architecture §9; per mapping, across administrations, after REV-036 I6-001), and a mapping to a CLO no longer active for the term (REV-036 I6-002). Each step shows its own items; the Submit step collects them all. |
| The section preview (AC-20.1) | **Single-section resolution** (`resolution/service.py`) implements database design §8.1 with the §8.3 "Section CLO" and "Preliminary" variants. It covers one unit's direct instruments, the latest evidence versions, active mappings and CLOs in effect and active at the term, and excludes units under a purge hold. It returns distinct evidence versions, so a dataset reached twice counts once. **The section result model** (`reporting/section.py`) runs the I-1 engine's `outcome_result` per CLO with the institutional settings, the CLO's own targets (BR-R11) and the responsible program's categories. It returns attainment (exact rational and display), N, status, statistics, targets, categories, distribution and contribution by instrument, all labelled preliminary. |
| Retirement removes mappings (I-5 limitation closed) | When a reimport retires a component (left out, or reclassified), an inactive version of each of its mappings is appended in the same transaction (database design §5.6 step 3, DB-11), and the `evidence_saved` audit event lists them. |

## 2. Files

- **Backend, new:**
  - `mapping/service.py`: the grid, `set_mapping`, `set_mode`, copy (sources, proposal, apply) and the checklist;
  - `resolution/service.py`: single-section CLO resolution and engine datasets;
  - `reporting/section.py`: the preliminary section result model;
  - `api/mapping.py`: eight routes and their schemas.
- **Backend, changed:**
  - `evidence/service.py`: `_retire` deactivates mappings; `ACTIVE_MAPPING` and `deactivate_mappings`; the unit status, writable check and assessment start are public for the mapping module;
  - `access/policy.py`: the `unit.mapping.edit` rule;
  - `api/evidence.py`: `can_map` on the unit;
  - `api/__init__.py`: the blueprint.
- **Backend tests:** `tests/api/test_mapping.py` (7 tests); `tests/api/evidence_world.py` holds the `units` fixture shared with `test_evidence.py`; one I-5 audit assertion made precise (see §4).
- **Frontend, new:** `assessments/MappingStep.tsx` (grid, mode switch and dialog, copy dialog); `assessments/ReviewStep.tsx` (review, checklist, submit); `assessments/mapping.test.tsx` (6 tests).
- **Frontend, changed:** `WorkspacePage.tsx` (the four tabs); `data.ts` (hooks); `assessments.module.css`; `shell/help.ts`; the OpenAPI document and generated types.
- **End-to-end:** `e2e/mapping.spec.ts` (the journey); `global-setup.ts` (a separate course for it); `tools/e2e_section.py` (two CLOs on the course).
- **Documents:** this report; `TRACEABILITY_MATRIX.md` §5.7; `PROJECT_STATUS.md`.

No migration: the mapping tables exist since I-0.

## 3. Requirements Addressed (plan §10.2, I-6 row)

| Criterion | Status at I-6 |
|---|---|
| AC-18.1 | Complete |
| AC-18.2 | Part: confirmation, removal of mappings and audit while a draft or returned. The refusal once submitted or finalized is tested against the status as stored; the transitions themselves are I-8. |
| AC-18.3 | Complete |
| AC-19.1 | Complete |
| AC-19.2 | Complete |
| AC-20.1 | Complete: preliminary CLO attainment, N, distribution and contribution by instrument from the I-1 engine |
| BR-R03 consistency query (plan §6.2) | In `test_mapping.py`, run after every mapping scenario |

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **389 passed** (9 new; 2 added after REV-036) |
| Backend: ruff, mypy `--strict`, import-linter | Clean |
| Frontend: Vitest | **60 passed** (7 new; 1 added after REV-036) |
| Frontend: ESLint, `tsc`, production build | Clean |
| End-to-end on Chromium, with axe-core on every new screen and dialog | **12 passed** (1 new) |
| End-to-end on Firefox | Passed in CI (§10) |

The preview test uses hand-computed values. CLO 1 is reached by an exam total (6 × 4.00 and 4 × 3.00) and a quiz question (5 × 5.00 and 5 × 2.50). Its attainment is therefore 73.5/20 = 147/40, shown as 3.68, with 15 of 20 observations at or above 3.00. An indirect instrument mapped to the same CLO is not counted. A CLO whose only evidence has no valid scores is "insufficient evidence", and an unmapped CLO is "not assessed", never 0.

**A pre-existing test made precise.** An I-5 test checked that no audit event contained the text "20", the declared count. When an identifier happened to be 20, it failed. It now checks that no non-identifier value equals 20, which still proves that the count is never audited.

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour.

1. **A copy adds; it never removes.** The target keeps its own mappings, and a copy never changes the mode of an instrument that already has mappings in the target; such an instrument is reported as a conflict. When the target instrument has no mappings, a copy may set its mode to the source's: no mapping is lost, and the change is audited.
2. **Who may copy.** US-19 says "a Director or Instructor", but the approved access matrix (architecture §7, "component→CLO mapping" row) gives mapping to the instructors (S) and to Administrators correcting records only. I followed the matrix, and the owner confirmed it (D-126), with the principle that CLOs belong to the course and no section can add, delete or modify one. The caller must also be allowed to view the source unit in full detail.
3. **"Affected mappings flagged for review"** (architecture §9) is derived, not stored. Each mapping made before a change of its component's maximum or minimum is flagged until it has a newer version: the "Keep" action (audited) or its removal. No schema column exists for the flag, and none was added (revised after REV-036 I6-001).
4. **Submit.** Step 4 shows the checklist. Submission itself is the workflow increment (I-8); the step says it is not yet available.
5. **The preview's categories.** The responsible program's category set is used; while the course is pending assignment, the initial MR-44 set. A section belongs to one course, and the responsible program owns its workflow (AC-06.5).
6. **The mode switch shows only the rows its mode allows** (UI design §6.5), with a note of how many are hidden. The radio buttons change only after the confirmation, so a cancelled dialog leaves the mode as it was.

## 6. Assumptions

- A mapping to a CLO that is later discontinued stays in the history but neither appears in the grid nor counts: the grid and the resolution use CLOs in effect and active at the unit's term.
- A preliminary result reads the current revision. I-8 will bind a finalized unit to its finalization revision.

## 7. Known Limitations

- **No submission yet** (I-8). The refusal after submission and finalization is tested by setting the status directly.
- **The visibility filter** (suppression, trace depth) is I-7. The preview is a full-detail section report, readable only by those allowed full detail of the section (BR-R09: Administrator, Director R, the unit's instructors).
- **Comparison with other sections** (UI design §6.7, AC-29.4) needs course-level resolution and the visibility filter: I-7.
- **Each mapping change consumes a revision number**, as with I-5, including a no-op save.

## 8. Outstanding Questions and Actions for the Owner

- **REV-036** (`docs/reviews/REV-036-RESPONSE.md`): both findings corrected; copy authority decided by the owner (D-126).
- **Optional confirmation** of clarification 1 (§5): copying adds without removing.
- No migration and nothing to run.

## 9. Recommended Next Steps

1. **Codex:** independent review of I-6.
2. **Owner:** approve I-6 and its merge into `main`.
3. **Development agent:** I-7 (resolution and reports) once I-6 is approved.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47706309079 | `566eaab` | Passed | Passed | Passed |
| 47709701439 | `c409cc7` (REV-036 corrections) | Passed | Passed | Passed |
