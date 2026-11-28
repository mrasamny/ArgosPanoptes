# Development Response to REV-010 — Methodology Follow-Up Review (METH-003)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-010-METHODOLOGY.md` (review ID METH-003, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/methodology` at `10900ce`, plus the uncommitted methodology specification v0.4 |
| Revised documents | `ASSESSMENT_METHODOLOGY.md` v0.5, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that both METH-002 findings are resolved and reported one Medium finding. It is accepted. No owner decision is required.

## 2. Finding-by-Finding Response

### METH-003-01 — Pooled PLO diagnostic with non-comparable CLO versions (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. MR-36 lets a PLO pool across terms, while MR-37 forbids pooling a CLO across non-comparable versions. MR-39's pooled diagnostic needs each CLO's course-level pooled attainment, which then does not exist. The three possible treatments give different answers, so the rule was not reproducible. In the example below:

| Treatment | Pooled diagnostic |
|---|---:|
| Count each version as a separate CLO | 2.92 |
| Combine the two versions | 3.13 |
| Drop the CLO | 3.75 |

**Correction (new MR-39a).** The rule follows the policy-neutral approach already used in MR-35a. Choosing among the three treatments would be a methodology choice that no approved decision supports.

- **Official PLO attainment** still pools over the period.
- **The diagnostic, its difference and flag, and coverage ("*n* of *m*")** are shown **per term**. Each per-term value is always defined, because a term binds each section to exactly one CLO version (MR-17).
- **The missing pooled value is labelled explicitly:** "Pooled diagnostic not available: CLO *x* was revised during this period and its versions are not comparable."
- **When every contributing CLO's versions are comparable,** the diagnostic and coverage pool normally. *m* counts each CLO once over its comparable versions, including CLOs mapped in only some of the period's terms. This closes a related gap in how *m* is defined over a period.

**Verification (reviewer's criterion).** Two terms; PLO 1 unchanged; CLO A unchanged; CLO B revised between terms without a comparability designation.

| | Official | Diagnostic | Difference | Coverage |
|---|---:|---:|---:|---|
| Fall | 220/60 = 3.67 | (4.00 + 3.00)/2 = 3.50 | 0.17 | 2 of 2 |
| Spring | 180/60 = 3.00 | (3.50 + 2.00)/2 = 2.75 | 0.25 | 2 of 2 |
| Period | 400/120 = 3.33 | Not available (labelled) | — | Not available (labelled) |

The treatment is unique and reproducible, and the omission is explicit.

## 3. Changes Requiring Owner Approval

None beyond approval of the methodology. MR-39a belongs to C-09.

## 4. Validation Performed

- **Arithmetic,** computed exactly:
  - 400/120 = 10/3;
  - 220/60 = 11/3, and 11/3 − 7/2 = 1/6;
  - 180/60 = 3, and 3 − 11/4 = 1/4;
  - the alternative treatments give 35/12, 25/8 and 15/4.
- No application code or tests exist; none were run.

## 5. Readiness for Follow-Up Review

The methodology specification v0.5 is ready for follow-up review of MR-39a.
