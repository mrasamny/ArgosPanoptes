## Methodology follow-up review — METH-003

Date: 2026-11-28 · Phase: Phase 2 — Assessment Methodology Design
Reviewed revision: phase/methodology at 10900ce8ffc3589987cf2822493203c7d97df9d4, including uncommitted methodology v0.4 and REV-009-RESPONSE.md. main is at the same commit. I checked the approved SRS, requirements analysis, decisions and prior reviews. REV-009 concerns the methodology specification, rather than an SRS revision.

### Executive summary and finding count

Both METH-002 findings are resolved: MR-35a now handles changed diagnostic and warning thresholds, and MR-28 pools an unmapped instrument’s item-only evidence. Their new examples are arithmetically correct. One multi-term diagnostic case remains undefined.

New findings: 0 Critical · 0 High · 1 Medium · 0 Low · 0 Advisory.

### Detailed finding

METH-003-01 — Pooled PLO diagnostic with non-comparable CLO versions
Medium · Historical comparability and diagnostic validity. Approved requirements analysis says that different CLO versions may legitimately feed the same PLO; comparability is judged for the outcome being reported. MR-36–MR-37 accordingly permit a PLO to pool across terms while prohibiting a course-level CLO result from pooling non-comparable CLO versions. Yet MR-35a and MR-39 call for a pooled PLO diagnostic built from course-level pooled CLO attainments. In that case, a required diagnostic input does not exist. Counting the two CLO versions separately, combining them, or omitting them produces different diagnostics and different “n of m” coverage.

Recommended action: Define how the diagnostic and coverage are reported when a PLO is compatible across terms but a contributing CLO’s versions are not. Preserve the valid pooled official PLO attainment. Verification criterion: Use a two-term example with one revised, non-comparable CLO feeding an unchanged PLO; the methodology must give one reproducible diagnostic treatment and label any omitted pooled diagnostic explicitly.

### Validation and outstanding matters

I independently checked the revised examples: 30 + 28 = 58 item observations, and Example 8’s diagnostic difference is exactly 45/44 = 1.02 for display. The previous five METH-001 findings remain resolved. No application tests were run and no repository files were changed.

C-08, C-09 and C-12 require owner approval with the methodology; OIE ratification follows under D-018. Recommend revision and follow-up review of the comparability case before Phase 2 approval. The recommendation is advisory.