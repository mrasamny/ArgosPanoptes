# Follow-up review — feasibility v0.3 and SRS v1.3

## 1. Review metadata

Review ID: INT-002 · Date: 2026-11-28 · Phase: Phase 3, external integration feasibility
Reviewed revision: phase/integration at 4f2fe91afe729d0cd7b44948ebdb4e2541431ac9, including uncommitted documents. main remains at that commit as the approved baseline.

I reviewed the feasibility report, SRS, REV-012, the development response, and the applicable project specification, status, decisions, glossary, requirements, traceability, methodology, and open questions.

## 2. Executive summary

The revision substantially addresses REV-012. D-089 approves the conservative attempt rule; the report now treats quiz file pairs as provisional, makes rubric export conditional on Enhanced Rubrics, and defers format confirmation under D-087. Two earlier findings remain partially resolved because older statements still contradict the revised rules. The SRS also lacks an acceptance criterion for the approved attempt-selection behavior.

## 3. Summary of findings

0 Critical · 0 High · 2 Medium · 1 Low · 0 Advisory

| Earlier finding | Follow-up status |
|---|---|
| INT-001-01 — New Quizzes pairing | Partially resolved: the new pairing rule is sound as a provisional rule, but the Classic Quiz matrix row retains a conflicting maxima fallback. |
| INT-001-02 — Graded attempt | Resolved: the approved rule declines ambiguous question-level imports for the whole quiz. |
| INT-001-03 — Rubric availability | Resolved: availability and fallback are conditional on Enhanced Rubrics. |
| INT-001-04 — Mixed-section attribution | Resolved: D-089 approves the audited provenance attestation and section-group rule. |
| INT-001-05 — Phase 3 completion language | Partially resolved: the criteria changed, but two traceability notes still say pairs are fixed in Phase 3. |
| INT-001-06 — “Files in” summary | Resolved. |

## 4. Detailed findings

### INT-002-01 — Classic Quiz matrix retains a prohibited maxima fallback

Medium · Assessment correctness · MR-01, IMP-005, AC-13.9

The Classic Quiz capability row still permits pairing with “the Gradebook for question maxima if absent.” The revised §5.5 rule and approved AC-13.9 forbid inferring an unmatched item’s maximum. A quiz total cannot determine each question’s maximum.

Impact: The matrix could direct implementation toward incorrect normalization. Correction: Remove the Gradebook maxima fallback from the matrix and state the provisional QTI pairing and unmatched-item treatment there. Verification: Every workflow description agrees that item maxima require a matched, verified definition source.

### INT-002-02 — Approved attempt-selection behavior lacks an SRS acceptance criterion

Medium · Requirements traceability · D-089, MR-08, IMP-004

The report specifies the approved rule, but the US-13 criteria do not test the instructor’s policy declaration, tied highest attempts, whole-quiz decline, or continued use of an eligible overall score. D-089 is recorded in the decision log, but it is not traced to an acceptance test in the SRS.

Impact: An import could pass the listed criteria while choosing question scores from an ambiguous attempt. Correction: Add a criterion for the D-089 cases and trace it to IMP-004 and MR-08. Verification: Synthetic (5, 0) and (0, 5) tied attempts decline question-level import under “keep highest”; “keep latest” with numbered attempts selects the later attempt; the overall score remains independently usable.

### INT-002-03 — Traceability notes retain the old Phase 3 gate

Low · Documentation consistency · D-087, D-089, AC-13.9

The SRS Appendix A IMP-005 row and traceability matrix still say supported pairs are “fixed in Phase 3.” Revised AC-13.9 says candidate pairs are identified then and become supported after test-only files establish a stable key.

Correction and verification: Update both notes to the D-087/D-089 gate; confirm the matrix matches the SRS.

## 5. Validation performed

I checked each REV-012 finding against the response and revised text, D-089 against the SRS amendment, and the quiz and rubric conditions against official Instructure guidance. The New Quizzes Item Analysis guide (https://community.instructure.com/en/instructure/kb/articles/580197-new-quizzes-quiz-and-item-analysis) confirms the item exclusions that justify provisional pairing; Instructure’s Enhanced Rubrics overview (https://community.instructure.com/en/discussion/664713/enhanced-rubrics-product-overview) supports the conditional rollout. I rechecked the tied-attempt example mathematically. No representative files or application code were available, so no parser or application tests were run. No repository files were changed.

## 6. Outstanding questions

D-087 test files must still establish stable item keys, maxima coverage, attempt fields, section attribution, and DSU’s Enhanced Rubrics state before the relevant formats become supported. These are recorded completion gates, not additional Phase 3 defects.

## 7. Overall recommendation

Recommend revision and follow-up review of the three targeted corrections. The integration direction is credible, but the contradictory maxima instruction and missing acceptance test should be closed before Phase 3 approval. Only the project owner may approve the phase.