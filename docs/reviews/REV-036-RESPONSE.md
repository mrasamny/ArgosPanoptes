# Development Response to REV-036 — I-6 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-036-I-6.md` (2026-12-06; the report's own ID is I6-REV-001) |
| Response date | 2026-12-06 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-6-mapping` at `7d5aefc` |
| Revised work | `backend/src/argos/mapping/service.py`; `backend/src/argos/api/mapping.py`; `backend/src/argos/evidence/service.py` (`ACTIVE_MAPPING` carries the revision); `backend/tests/api/test_mapping.py`; `frontend/src/assessments/MappingStep.tsx`; `frontend/src/assessments/mapping.test.tsx`; `assessments.module.css`; the OpenAPI document and types; `DECISION_LOG.md` (D-126); `I-6-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.7; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**Both findings are accepted and corrected.** The review's outstanding question about copy authority was answered by the owner (D-126).

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I6-001 Definition-review warnings can disappear or never appear (Medium) | Accepted | Changes detected across administrations; each mapping flagged until it is itself kept or removed | No |
| I6-002 A discontinued CLO's active mapping is hidden from the grid (Medium) | Accepted | Such mappings are shown, flagged and removable; they count in no result | No |
| Outstanding question: copy authority vs US-19 | Answered | The access table governs; CLOs are the course's | **Given: D-126** |

## 2. Finding-by-Finding Response

### I6-001 — Definition-review warnings can disappear or never appear (Medium)

**Classification: Accepted.**

**Rationale.** Both gaps are real:
- the check compared a version only with the previous version of the same dataset, so the first version of a new administration with a different maximum was never compared;
- the flag was cleared by the latest change to *any* mapping of the component, so reviewing or changing one CLO's mapping hid the flag on the others.

**Correction.**
- **Detection.** A definition change is an evidence version whose maximum or minimum differs from the definition it follows. For a later version of a dataset, that is its previous version. For the first version of a later administration, it is the latest version written before it for an earlier administration.
- **Per mapping.** A mapping is flagged when a definition change of its component is later than the mapping's own latest version. Each mapping clears only by its own new version: unticking it, or the new **"Keep … mapped to CLO n"** action. That action appends an active version, records the review, and is audited (`component_mapping_reviewed`). Other mappings of the component stay flagged.
- **API and screens.** The grid returns `review_clo_ids` per component, replacing the single `definition_changed` flag. The row shows a "Keep" button for each flagged CLO. The checklist names the CLOs still to check.
- A rescore that keeps the maximum and minimum raises no flag.

**Verification.** `test_i6_001_definition_changes_flag_each_mapping_until_reviewed`:
- a component mapped to CLO 1 and CLO 2 gets a new administration with maximum 8 instead of 10, and both mappings are flagged;
- keeping CLO 1 leaves CLO 2 flagged, and the checklist names CLO 2;
- the review is audited;
- a later rescore with the same maximum flags nothing;
- keeping a mapping that is not active is refused.

Vitest checks that the "Keep" button sends only that mapping.

### I6-002 — A discontinued CLO's active mapping is hidden from the grid (Medium)

**Classification: Accepted.**

**Rationale.** The grid showed only CLOs active at the unit's term. An active mapping to a CLO discontinued from that term was therefore invisible. In Total mode it still blocked mapping another total, with no way to remove it.

**Correction.**
- The grid response adds `other_clos`: CLOs not active at the term that still have an active mapping in the unit.
- The grid shows them as extra columns marked "(not active this term)". Their boxes can be unticked, never ticked.
- The checklist warns: "Rubric: Score is mapped to CLO 1, which is not active for this term. The mapping does not count; remove it."
- Removing it appends an inactive version, so the history is kept.
- Such mappings already counted in no result, because resolution requires a CLO active at the term. They still count for the one-total rule until removed, so the database consistency query stays true.

**Verification.** `test_i6_002_a_mapping_to_a_discontinued_clo_can_be_removed` follows the review's steps:
1. map total A (Score) to CLO 1 in a spring section;
2. discontinue CLO 1 from spring;
3. check that the grid lists CLO 1 under `other_clos`, the checklist warns, and the preview omits CLO 1;
4. check that mapping total B (Scaled) is still refused;
5. remove A's mapping in the workspace, then map B to CLO 2, which now succeeds;
6. check that re-mapping to the inactive CLO is refused.

Vitest checks the column, its enabled ticked box and the untick request.

### Outstanding question — copy authority and US-19

**Owner decision (D-126).**
- The approved access table governs. Mapping, including copying mappings, belongs to the section's instructors, and to Administrators making audited corrections. US-19's "Director or Instructor" wording is superseded.
- The owner also stated the governing principle: **CLOs belong to the course. Every section of a course inherits the course's CLOs, and a section cannot add, delete or modify a CLO.**

This is already enforced:
- only Administrators and Directors over the course's owning unit can manage CLOs (`clo.manage`, AC-08.1);
- the mapping grid lists the course's CLOs;
- the database refuses a mapping to another course's CLO (DB-05).

A new assertion in `test_access_to_mapping_and_preview` proves the principle from the section side. A section's own instructor is refused (403) when creating a CLO for the course or discontinuing one.

The other optional item, that a copy adds without removing (I-6 report §5 item 1), is unchanged as built and was not ruled on.

## 3. Test Results After the Corrections

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **389 passed** (2 new; 1 extended) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend: Vitest | **60 passed** (1 new) |
| Frontend: ESLint, `tsc`, production build | Clean |
| End-to-end on Chromium | **12 passed** |
| CI | **Passed:** run 47709701439 at `c409cc7` (backend, frontend, end-to-end on Chromium and Firefox) |

**A related accessibility fix.** The accessible names of the grid's row headers lost a space ("Total(max 100)"), so screen readers ran the words together. The spacing is now outside the styled text.

## 4. Changes Requiring Owner Approval

- **D-126:** given in this session and recorded.
- I6-001 and I6-002 need no approval: they implement architecture §9 and UI design §6.5 as approved.
