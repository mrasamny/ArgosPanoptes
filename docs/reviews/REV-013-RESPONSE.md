# Development Response to REV-013 — Integration Follow-Up Review (INT-002)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-013-INTEGRATION.md` (review ID INT-002, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/integration` at `4f2fe91`, plus the uncommitted feasibility report v0.3 and SRS v1.3 |
| Revised documents | `INTEGRATION_FEASIBILITY.md` v0.4; `SRS.md` v1.4; `TRACEABILITY_MATRIX.md` v1.4; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that INT-001-02, -03, -04 and -06 are resolved, and that -01 and -05 are partially resolved. The remaining gaps were older statements the development agent left in place, and a missing acceptance criterion. Two Medium findings and one Low finding were reported. **All three are accepted.** None needs a new owner decision: each applies D-087 or D-089 consistently.

| Finding | Classification | Correction |
|---|---|---|
| INT-002-01 Classic Quiz row keeps a Gradebook maxima fallback (Medium) | Accepted | Feasibility §4: Classic Quiz and QTI rows |
| INT-002-02 No acceptance criterion for D-089 attempt selection (Medium) | Accepted | SRS AC-13.14; Appendix A IMP-004 |
| INT-002-03 Traceability notes keep the old Phase 3 gate (Low) | Accepted | SRS Appendix A IMP-005; matrix regenerated |

## 2. Finding-by-Finding Response

### INT-002-01 — Classic Quiz matrix retains a prohibited maxima fallback (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. The REV-012 response removed the "Gradebook total plus declared maxima" fallback from §5.1, but missed the same instruction in the §4 Classic Quiz row. A quiz total cannot determine each question's maximum.

**Correction.**

- **Classic Quiz row (§4):**
  - select the graded attempt, or decline question-level import (§5.3, D-089);
  - take question maxima only from a matched definition source, the QTI 1.2 export (provisional, §5.5);
  - exclude and list unmatched questions (AC-13.9);
  - never use the Gradebook total to infer question maxima.
- **QTI row (§4):** now names both quiz engines as provisional definition sources.

**Verification.** The report was searched for any remaining maxima fallback. Every workflow statement (§4, §5.1, §5.5, AC-13.9) now requires a matched definition source.

### INT-002-02 — Approved attempt-selection behavior lacks an SRS acceptance criterion (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. D-089 approved the rule, and the response to REV-012 put it in the report, but no acceptance criterion tested it. As a result, an import could pass US-13 while picking an ambiguous attempt.

**Correction. New AC-13.14** (MR-08, D-089), traced to IMP-004 in Appendix A. It tests:

- **The instructor's policy statement** at upload.
- **The reviewer's case.** Attempts (5, 0) and (0, 5):
  - under "keep highest", question-level import is declined for the whole quiz, with the reason shown;
  - under "keep latest", with attempts numbered 1 and 2, attempt 2, (0, 5), is used.
- **The other declines:** averaged scoring; no stated policy with multiple attempts; "keep latest" without attempt numbers.
- **The overall score** from the gradebook CSV is unaffected and remains usable.
- **Tied attempts with identical question scores** are not ambiguous.

**Applied without a new owner decision.** The criterion adds no behaviour beyond D-089; it only makes D-089 testable. This is the same treatment D-086 received in AC-13.13.

**Tracing to MR-08.** The traceability matrix covers catalogue requirements only. The methodology (M-1.0, approved) has no rule-to-criterion table, and it was not modified. MR-08 is therefore cited in AC-13.14 itself.

### INT-002-03 — Traceability notes retain the old Phase 3 gate (Low)

**Classification: Accepted.**

**Correction.** The SRS Appendix A note for IMP-005 now reads: "Candidate file pairs are identified in Phase 3 and become supported when test-only files show a stable item key (D-087, D-089)". The matrix was regenerated from Appendix A, so both carry the same text. The IMP-004 note already reflected the D-087 gate.

## 3. Changes Requiring Owner Approval

None. The corrections apply the approved decisions D-087 and D-089.

## 4. Validation Performed

- **Traceability matrix.** Regenerated (v1.4): 186 acceptance criteria, US-13 has AC-13.1 – AC-13.14, and there are no coverage gaps. The IMP-004 and IMP-005 rows match SRS Appendix A.
- **Text search.** No remaining "fixed in Phase 3" or Gradebook-maxima wording in the SRS, catalogue, matrix or feasibility report.
- **Cross-references.** All D-, PD- and AC- identifiers in the changed documents resolve.
- **Tied-attempt example.** Re-derived: 5 + 0 = 0 + 5 = 5, with different question vectors.
- **Tests.** No application code or test files exist; no parser or tests were run.

## 5. Readiness for Follow-Up Review

Feasibility report v0.4 and SRS v1.4 are ready for follow-up review of §4 (Classic Quiz and QTI rows), AC-13.14, and Appendix A IMP-004 and IMP-005.
