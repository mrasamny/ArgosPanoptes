## Methodology follow-up review — METH-004

Date: 2026-11-28 · Phase: Phase 2 — Assessment Methodology Design
Reviewed revision: phase/methodology at 10900ce8ffc3589987cf2822493203c7d97df9d4, including uncommitted methodology v0.5 and REV-010-RESPONSE.md. main is at the same commit. I checked the approved SRS, requirements analysis, decisions and prior methodology reviews. REV-010 revises the methodology, despite the request’s reference to the SRS.

### Executive summary

METH-003-01 is resolved. MR-39a preserves pooled official PLO attainment and gives a defined, labelled per-term diagnostic when a contributing CLO’s versions are non-comparable. Its worked example is correct. One general rule still needs a wording correction to acknowledge that exception.

Findings: 0 Critical · 0 High · 0 Medium · 1 Low · 0 Advisory.

### Detailed finding

METH-004-01 — General pooling rule contradicts its diagnostic exception
Low · Methodology consistency. MR-35a says the diagnostic value is always pooled over a multi-term period. New MR-39a correctly says no pooled diagnostic is given when a contributing CLO’s versions are non-comparable. A reader implementing MR-35a alone could calculate the value MR-39a prohibits.

Recommended correction: Qualify MR-35a’s pooling sentence with “when available under MR-39a.” Verification: Both rules state that official attainment pools in this case while the diagnostic and coverage are shown by term.

### Validation and outstanding matters

I independently checked MR-39a’s example: pooled official attainment is 400/120 = 3.33; Fall’s diagnostic difference is 1/6 = 0.17 and Spring’s is 1/4 = 0.25. The three rejected pooled diagnostic treatments yield 35/12, 25/8 and 15/4, as stated. No application tests were run and no repository files were changed.

D await owner approval with the methodology; OIE ratification follows under D-018. Recommend approval subject to the specified minor wording correction. Only the project owner may approve Phase 2.