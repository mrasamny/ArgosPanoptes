# REV-026 — Implementation plan v0.2

## 1. Review metadata

- Date: 2026-12-01
- Phase: Implementation planning
- Reviewed revision: phase/implementation-plan at commit d7de3b5a9f8f91234e22fafd8b884290bc0509ac, including uncommitted IMPLEMENTATION_PLAN.md v0.2
- Basis: Project specification; approved SRS, methodology, integration feasibility, architecture, database and UI designs; decisions D-112 and D-113; and the Canvas test-file checklist

## 2. Executive summary

The plan maps all sixteen required MVP functions to increments and handles the Canvas-file dependency in line with D-112. Its per-increment acceptance gates have two timing conflicts: they require completed behavior or tests that the plan assigns to later increments.

## 3. Summary of findings

Critical: 0 · High: 0 · Medium: 2 · Low: 0 · Advisory: 0

## 4. Detailed findings

### PLAN-001 — I-5 privacy acceptance requires the later Canvas adapter — Medium

Requirements: SRS AC-13.10–AC-13.12; D-112. References: I-5 and I-11 scope, increment acceptance table.

I-5 is assigned full acceptance of AC-13.11 and AC-13.12. Those criteria include browser processing of student rows and a seeded, four-student gradebook file. The Gradebook adapter is assigned to I-11 and cannot be built until its layout is confirmed with test-only files. I-5 therefore cannot pass those complete criteria under the plan’s rule that each increment’s assigned criteria pass before approval.

Impact: I-5 either fails its approval gate or is approved with an unstated exception to a privacy test.

Correction: Specify the I-5 privacy cases for standardized CSV and manual entry, and place the gradebook-specific AC-13.10–AC-13.12 cases at I-11’s adapter gate. Keep the shared server safeguards tested in I-5.

Verify: Each increment has executable, explicit acceptance cases; every confirmed Canvas adapter passes its student-row privacy cases before approval.

### PLAN-002 — I-6 requires a preview endpoint delivered by I-7 — Medium

Requirement: SRS AC-20.1. References: I-6/I-7 scope, dependency explanation, acceptance gate.

I-6 promises the four-step workspace and assigns itself AC-20.1, which requires preliminary CLO attainment, distribution, N, and contributions. Yet the plan says its preview tab is wired to I-7’s section-report endpoint when I-7 provides it. I-6 cannot meet its own acceptance criterion at its stated approval point.

Impact: The increment review cannot verify the complete instructor path it is asked to approve.

Correction: Either deliver the necessary section-preview report capability in I-6, or explicitly make AC-20.1 and the completed preview an I-7 gate. If I-6 and I-7 are reviewed together, state that as the planned approval boundary.

Verify: At the stated gate, a synthetic section’s preview displays all AC-20.1 values using the official calculation engine.

## 5. Validation performed

I checked the sixteen MVP items, increment dependencies, test and deployment gates, and the relevant SRS criteria against the approved designs and D-112/D-113. This was a documentation review. No application tests were run and no repository files were changed.

## 6. Outstanding questions

None requiring a new owner policy decision. Both findings concern where already-approved acceptance criteria are completed and verified.

## 7. Overall recommendation

Recommend revision and follow-up review of the two increment gates before Phase 7 approval. The recommendation is advisory; approval remains with the project owner.