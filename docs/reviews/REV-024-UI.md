# REV-024 — Follow-up review of UI design v0.3

## 1. Review metadata

- Date: 2026-12-01
- Phase: User interface and workflow design
- Reviewed revision: phase/ui-workflow at commit 11c703e497df29646fe478e0df2b2640c79c02b1, including uncommitted UI design v0.3
- Documents: UI design v0.3, REV-023, development response, ADR-014, and relevant approved SRS, architecture, ADR-009, and decisions

## 2. Executive summary

The revisions resolve all three REV-023 findings at the design level. A separate reporting path still needs a privacy rule: contribution analysis remains available to restricted viewers and displays instrument-level detail.

## 3. Summary of findings

Critical: 0 · High: 0 · Medium: 1 · Low: 0 · Advisory: 0

| Original finding | Status | Verification |
|---|---|---|
| UI-001 — Restricted trace | Resolved | §11.4 now stops restricted viewers at course × term and requires the API to omit deeper nodes. |
| UI-002 — Correction messaging | Resolved | §7.5 distinguishes staging receipt, local-only success, and local-write failure states. |
| UI-003 — Director account path | Resolved | Sections now provides visible account-creation and assignment paths with a reduced form. |

## 4. Detailed finding

### UI-004 — Contribution view bypasses the restricted trace depth — Medium, privacy

Requirement: SRS BR-R09, AC-03.2, AC-30.2. References: screen inventory, trace rule, contribution view.

S-10 grants contribution analysis to everyone who can open the program report, including restricted viewers. Its example and rule display instrument names, mapping modes, item counts, observation counts, and instrument shares. The PLO result card also names an instrument and its share. This conflicts with the new §11.4 rule that restricted viewers receive no instrument nodes and stop at course × term. Hiding instruments only in the trace leaves another route to the same detail.

Impact: A cross-program Director or stakeholder could receive detail below their permitted reporting unit.

Recommended correction: Apply the course-specific visibility rule to contribution cards, tables, charts, API responses, and exports. Define what aggregate contribution information remains visible to restricted viewers.

Acceptance criteria: For a mixed-scope program report, a restricted course’s instrument names, identifiers, item counts, and instrument-level shares appear in none of those outputs; full-detail courses retain the analysis required by AC-25.1.

## 5. Validation performed

I independently compared the revised paths with REV-023’s acceptance criteria and the approved role matrix, BR-R09, AC-03.2, and ADR-009. ADR-014 is unchanged and raised no new finding. This was a documentation review; no application tests were run. No repository files were changed.

## 6. Outstanding questions

No new owner policy decision appears necessary. The contribution view needs the same approved visibility rule already specified for the trace.

## 7. Overall recommendation

Recommend revision and follow-up review of UI-004 before Phase 6 approval. The three original findings are closed at the design level; implementation verification remains for later phases.