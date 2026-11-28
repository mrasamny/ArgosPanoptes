## Assessment methodology review — METH-001

Date: 2026-11-28 · Phase: Phase 2 — Assessment Methodology Design
Reviewed revision: phase/methodology at commit 10900ce8ffc3589987cf2822493203c7d97df9d4, including the uncommitted methodology specification v0.2. main is at the same commit. I reviewed the approved specification, SRS v1.1, requirements catalogue and analysis, decisions through D-082, glossary, project status, and relevant prior reviews and responses.

### Executive summary

The document addresses all 17 required Phase 2 evaluation topics and all 12 required example types. The calculations I independently checked are correct. Four rules need clarification before approval because they leave reported statistics ambiguous or exceed the approved MVP reporting scope.

Findings: 0 Critical · 0 High · 4 Medium · 1 Low · 0 Advisory.

### Detailed findings

METH-001-01 — Grouped-section evidence has no valid per-section attribution
Medium · Assessment reporting. D-021 permits evidence that cannot be split to belong to a same-course section group. MR-25 treats that evidence as one group dataset, but MR-41, MR-42 and MR-45 call for exclusive section shares and per-section instruments and observation counts. For a two-section group with one dataset of N=10, neither section’s N or share can be recovered. Assigning N=10 to both would turn 10 course observations into 20 displayed section observations. Action: Specify that inseparable group evidence is reported as a labelled group unit, with no fabricated member-section counts or shares. Verify: A two-section group contributes N=10 once, and its displayed contribution totals remain consistent with the course result.

METH-001-02 — Multi-term target comparisons are undefined when settings change
Medium · Statistical interpretation. MR-36 permits pooling terms with the same outcome and methodology version. MR-38 and MR-40 make targets effective by term without changing that version. If ten observations of 3.50 have a threshold of 3.00 in Fall and ten have a threshold of 4.00 in Spring, the pooled attainment is 3.50, but its “% at or above threshold” is 100% or 0% depending on which threshold is applied. Action: Define how a multi-term report handles differing thresholds, targets and category sets, or display their comparisons separately while still pooling attainment. Verify: This two-term case produces an explicitly labelled, reproducible result with no unexplained single percentage.

METH-001-03 — Unmapped instrument distribution is ambiguous with two totals
Medium · Evidence selection. The new MR-28 selects “its total-level component” for an unmapped instrument. Approved CMP-004 and SRS AC-12.2 allow an assignment score and a rubric total as distinct total-level components of one instrument. They can have different distributions. Action: Define a deterministic choice or require an explicit designation; state what is shown when neither is selected. Verify: An unmapped assignment with both totals yields one clearly identified instrument distribution and never silently pools or arbitrarily chooses them. MR-28 is itself listed for approval with this document.

METH-001-04 — Contribution rules appear to expand MVP scope
Medium · Requirements compliance. MR-41–MR-42 and §4.12 require section shares and CLO coverage-share charts for each outcome without a release qualifier. Approved CAL-022 limits MVP shares to datasets, instruments, courses and the D-082 dichotomous share; AC-25.1 likewise specifies instrument and course shares. Action: Mark section and CLO share calculations and charts as post-MVP, or seek owner approval to add them to the MVP. Verify: The methodology’s MVP reporting obligations match the approved catalogue and SRS.

METH-001-05 — Type-7 quartiles need a singleton rule
Low · Numerical completeness. A retained section can have one valid observation on a component. MR-29–MR-30 require quartiles, but the written interpolation formula refers to the next observation when N=1, which does not exist. Action: State the singleton case explicitly. Verify: For a one-observation distribution at 2.50, Q1, median and Q3 are 2.50 and population SD is 0.

### Validation performed

I independently recalculated Examples 2, 3, 4, 7, 9, 10, 11 and 12 using exact fractions where applicable. Example 12’s pooled distribution has N=88, T=953/3, mean 953/264 = 3.61, type-7 Q1/median/Q3 of 3.00/3.75/5.00, population SD 1.35, and 70/88 = 79.55% at or above 3.00. Example 9’s population SD is 1.45; Example 11’s exact 3.825 rounds half-up to 3.83. No application tests were present or run. No repository files were changed.

### Outstanding questions and recommendation

The proposed instrument-selection rule (C-08) and multi-term compatibility rule (C-09) need the clarifications above before owner approval. OIE ratification remains a separate pending step under D-018.

Recommend revision and follow-up review. The recommendation is advisory; only the project owner approves Phase 2.