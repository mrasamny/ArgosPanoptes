## Methodology follow-up review — METH-002

Date: 2026-11-28 · Phase: Phase 2 — Assessment Methodology Design
Reviewed revision: phase/methodology at 10900ce8ffc3589987cf2822493203c7d97df9d4, including uncommitted methodology v0.3 and REV-008-RESPONSE.md. main is at the same commit. I compared the revisions with the approved specification, SRS, catalogue, decisions, and the original review.

### Executive summary

All five METH-001 findings are resolved as reported. Two follow-up gaps remain in the revised rules. The response concerns the methodology specification, although the request calls it the SRS.

New findings: 0 Critical · 0 High · 2 Medium · 0 Low · 0 Advisory.

| ID | Severity / category | Evidence and impact | Correction and verification |
|---|---|---|---|
| METH-002-01 | Medium — multi-term interpretation | New MR-35a handles changes to targets, the observation threshold and categories. MR-40 also makes diagnostic and contribution-warning thresholds term-effective, but MR-35a gives no rule for a pooled diagnostic flag or contribution warning when those thresholds differ across terms. One pooled difference or share could be flagged under one term’s setting and unflagged under another’s. | Extend the per-term-or-no-single-comparison rule to diagnostic and contribution warnings, or define another explicit policy. Verify a period whose diagnostic threshold changes from 0.50 to 1.10 while its pooled diagnostic difference is 1.02. |
| METH-002-02 | Medium — instrument distribution | Revised MR-28 shows each item separately when an unmapped instrument has item components and no total; it produces no instrument-level pooled distribution. Approved STA-004 and specification §5.15.1 require the ability to generate an instrument-level pooled distribution under a defined selection rule. The multiple-total case is now correctly kept separate, but the item-only case has no such ambiguity. | Pool the item distributions for this case and label the result “unmapped,” or explicitly reconcile the exception with STA-004. Verify that an item-only instrument reports both its component distributions and one instrument-level distribution without duplicating observations. |

### Prior findings and validation

METH-001-01 through METH-001-05 are resolved: grouped evidence is reported once as a group; changed targets receive per-term comparisons; multiple unmapped totals stay separate; section and CLO shares are marked post-MVP; and singleton type-7 quantiles are defined. I independently checked the new group example: 115/30 = 3.83, with shares 10/30 and 20/30. The changed-threshold example pools to 70/20 = 3.50; a singleton value of 2.50 has quartiles of 2.50 and population SD 0. No application tests were run and no repository files were changed.

### Outstanding matters and recommendation
C-08 and C-09 still require owner approval with the methodology specification; OIE ratification follows