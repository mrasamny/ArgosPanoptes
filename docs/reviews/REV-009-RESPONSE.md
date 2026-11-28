# Development Response to REV-009 — Methodology Follow-Up Review (METH-002)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-009-METHODOLOGY.md` (review ID METH-002, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/methodology` at `10900ce`, plus the uncommitted methodology specification v0.3 |
| Revised documents | `ASSESSMENT_METHODOLOGY.md` v0.4, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that all five METH-001 findings are resolved, and reported two Medium follow-up findings. Both are accepted. Neither requires an owner decision.

## 2. Finding-by-Finding Response

### METH-002-01 — Pooled diagnostic and warning flags when thresholds change (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. MR-35a (v0.3) covered targets, the observation threshold and categories. MR-40, however, makes every configured value term-effective, including the diagnostic-difference, low-N and contribution-warning thresholds. The development agent covered only part of the set it had itself defined.

**Correction (MR-35a, extended).**

- **Every configured value is covered.** Attainment, *N*, the distribution, the diagnostic value and the shares are always pooled.
- **Each comparison is treated separately.** A table lists every comparison and the values it uses:
  - if those values are identical across the period's terms, the comparison is made once on the pooled figures;
  - if any differs, it is shown per term under each term's own values, labelled "Settings changed during this period", with no pooled verdict.
- **Comparisons whose values did not change** are still made on the pooled figures.

This is the same policy-neutral approach the owner received for targets in REV-008, applied consistently.

**Verification (reviewer's case).** The pooled difference is 1.02, and the diagnostic threshold changes from 0.50 (Fall) to 1.10 (Spring):

- the pooled official, diagnostic and 1.02 difference are shown without a flag;
- each term's own values and flag are shown under its threshold, with the label;
- the report never states "flagged" or "not flagged" for the 1.02.

### METH-002-02 — Unmapped item-only instrument has no instrument-level distribution (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. In v0.3, the development agent extended the separation needed for *several totals* to the item-only case, where no ambiguity exists. That left STA-004 and spec §5.15.1 unmet for such instruments. With no total-level component present, pooling the items cannot count any observation twice.

**Correction (MR-28).** An unmapped instrument with no total-level component has one instrument-level distribution, the pool of **all** its item-level components, labelled "unmapped". Each item's own distribution remains available at component level. The several-totals case stays separate, as the reviewer agreed.

**Verification.** Items Q1 (*N* 30) and Q2 (*N* 28) give component distributions of *N* 30 and *N* 28, and one instrument distribution of *N* 58 = 30 + 28, with no observation duplicated.

## 3. Changes Requiring Owner Approval

None beyond approval of the methodology. MR-28 and MR-35a belong to C-08 and C-09, which are approved with the document.

## 4. Validation Performed

- 30 + 28 = 58, and the diagnostic case uses Example 8's exact values (47/11 − 13/4 = 45/44, which is 1.02).
- All identifiers cited in the specification resolve.
- No application code or tests exist; none were run.

## 5. Readiness for Follow-Up Review

The methodology specification v0.4 is ready for follow-up review of MR-28 and MR-35a.
