## 1. Review Metadata

- Review ID: IR-P1-002, revised review of the initial requirements analysis
- Date: 2026-11-27
- Phase: Requirements analysis
- Reviewed revision: phase/requirements at 5fea74ce3a97f45beabe00e3a94c6d86b46367a7, against main at e7afc4816e76dedd370af961e13b65d5af43a8d1. I also reviewed the current, uncommitted owner responses in OPEN_QUESTIONS.md.
- Files reviewed: AGENTS.md, PROJECT_SPECIFICATION.md, PROJECT_STATUS.md, DECISION_LOG.md, GLOSSARY.md, the three files under docs/requirements, and the original review.
- Scope: Documentation and requirements relative to main, evaluated with the answers in OPEN_QUESTIONS.md treated as the owner’s direction. No repository files were changed.

## 2. Executive Summary

Claude Code’s analysis identifies the central assessment, privacy, history, and integration risks. The owner has answered Q-05 and Q-06: an instrument uses either its total or its questions for CLO mapping, with no parent/child mapping rule. The owner has also clarified that a general findings export remains in scope while Watermark-specific packaging is deferred. My earlier review incorrectly treated those decisions as awaiting another answer.

The remaining work is to carry the answers through the decision log, catalogue, glossary, and status document. Two substantive consequences also need precise requirements: choosing question-level evidence can still change observation weighting, and the accepted small-population policy needs institutional privacy review.

## 3. Summary of Findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 3 | 4 | 0 | 0 |

## 4. Detailed Findings

### IR-P1-002-01 — Owner answers are absent from the decision and requirements records

- Severity / category: High / governance and traceability
- Basis: The owner has final decision authority; Phase 1 requires decisions and requirements traceability.
- References: OPEN_QUESTIONS.md:333, DECISION_LOG.md:45, PROJECT_STATUS.md:3.
- Evidence and impact: All 40 answer cells contain owner direction, yet their status remains “Open,” the decision log still calls the proposals “Proposed,” and the status document says owner answers are awaited. The catalogue consequently retains requirements that conflict with amendments or rejections.
- Corrective action: Record the owner’s answers and any required institutional ratification separately. Update affected requirements, glossary terms, proposed decisions, and status. Record the date and authority for approved decisions.
- Acceptance criteria: Each question has a consistent answer and status across these documents. Matters still requiring DSU input are marked as such without presenting the owner’s answer as missing.

### IR-P1-002-02 — Instrument-level exclusivity does not remove observation-weighting sensitivity

- Severity / category: High / assessment validity risk
- Basis: Specification §§5.14.10–5.14.12; owner answers Q-05 and Q-06.
- References: OPEN_QUESTIONS.md:337, REQUIREMENTS_REVIEW.md:599, DECISION_LOG.md:55.
- Evidence and impact: The owner’s rule prevents mapping an exam total and its questions. It does not make those two permitted choices equivalent. With 30 exam takers, ten questions averaging 4.5 supply 300 observations; the exam total supplies 30. Combined with 30 capstone observations averaging 2.0, the resulting PLO scores are 4.27 and 3.25, respectively. The decision log still proposes a cross-CLO parent/child overlap rule that the owner rejected.
- Corrective action: Replace PD-005/PD-006 and the affected catalogue and glossary text with the exclusive instrument-selection rule. Retain the weighting example as a documented consequence of that rule. Specify the selection unit for an instrument, validation behavior, and how contribution reports disclose the resulting observation counts.
- Acceptance criteria: A mixed total-and-question mapping is rejected; question-level evidence remains distinct and deduplicated across repeated outcome paths; the example above is reported correctly and its unequal instrument contributions are visible.

### IR-P1-002-03 — Small-population storage still needs the stated privacy authority’s determination

- Severity / category: High / privacy risk
- Basis: Specification §4.1; owner acceptance of Q-02, which itself calls for DSU privacy-authority confirmation.
- References: OPEN_QUESTIONS.md:47, REQUIREMENTS_REVIEW.md:181.
- Evidence and impact: The accepted approach stores all evidence and suppresses some small-population displays. For a section with one student, the stored distribution still reveals that student’s score. Aggregate subtraction can also expose a small section. Claude Code identifies these risks; the owner’s acceptance establishes a direction, while the recommended institutional privacy confirmation remains outstanding.
- Corrective action: Document the approved exception to the specification’s privacy wording and obtain the DSU determination. Define access and suppression behavior for reports and exports, including aggregate differencing.
- Acceptance criteria: The privacy authority has reviewed the policy; synthetic one-student and small-section cases demonstrate the approved storage, access, and export rules.

### IR-P1-002-04 — The zero and missing-data rules need precedence

- Severity / category: Medium / calculation correctness
- Basis: Specification §5.14.13; owner answer Q-10.
- References: OPEN_QUESTIONS.md:342, REQUIREMENTS_REVIEW.md:568.
- Evidence and impact: The owner directs that an auto-assigned zero count as a real zero, while missing observations are excluded. The draft review instead recommends excluding non-submissions. A Canvas record can carry both a missing indication and an assigned numeric zero, so the current text does not say which instruction takes precedence.
- Corrective action: Reflect the owner’s rule in BR-01, PD-010, and IMP-010. Define treatment of a numeric auto-zero, a missing record with no numeric grade, and a source that cannot identify how a zero was assigned.
- Acceptance criteria: Import examples yield an unambiguous valid-observation count and pooled distribution for each case; a counted zero remains a zero rather than disappearing as missing data.

### IR-P1-002-05 — Authentication requirements conflict with Q-25

- Severity / category: Medium / security requirements
- Basis: Specification §6.1; owner answer Q-25.
- References: OPEN_QUESTIONS.md:357, REQUIREMENTS_PRIORITIZATION.md:77.
- Evidence and impact: Q-25 directs support for local-password and OAuth authentication while DSU trust arrangements remain uncertain. USR-008 requires institutional SSO, and the review recommends avoiding local passwords. Those statements no longer describe the authorized direction.
- Corrective action: Update the authentication requirement and identify the security rules needed for the two permitted methods, including account linking, administrator MFA, password recovery, and disabling an access path.
- Acceptance criteria: The catalogue describes both permitted methods and does not assume DSU SSO registration has been granted.

### IR-P1-002-06 — Watermark-specific packaging remains in the candidate MVP

- Severity / category: Medium / scope and prioritization
- Basis: Specification §5.19; owner answer Q-30.
- References: OPEN_QUESTIONS.md:362, REQUIREMENTS_PRIORITIZATION.md:297.
- Evidence and impact: The current Q-30 answer explicitly defers Watermark-specific packaging and retains a general findings export. EXP-003 still marks a Watermark-ready package mandatory in the MVP. EXP-001/EXP-002 provide a basis for the general export.
- Corrective action: Move Watermark-specific packaging to a later, feasibility-dependent scope while retaining a usable results and findings export in the MVP.
- Acceptance criteria: The MVP requirements specify the general export’s contents and do not depend on knowledge of DSU’s licensed Watermark modules.

### IR-P1-002-07 — Overlapping DSU terms need an explicit period-selection rule

- Severity / category: Medium / historical aggregation
- Basis: Specification §§5.3 and 5.14.14; owner answer Q-13.
- References: OPEN_QUESTIONS.md:345, GLOSSARY.md:11.
- Evidence and impact: Q-13 establishes that accelerated sessions can overlap a 16-week semester. The glossary’s “consecutive terms” cycle definition and the proposed date-plus-sequence ordering do not yet explain membership in an academic year or reporting period. A date-range selection could include the semester and sessions together.
- Corrective action: Define term identity, session relationships, period membership, and term-effective mapping selection without assuming nonoverlapping dates.
- Acceptance criteria: A synthetic report selecting the Fall semester and its accelerated sessions counts each evidence dataset once and applies its intended term-effective mappings.

## 5. Validation Performed

I reviewed the branch documentation against main, the current owner responses, and the prior review. I independently checked the 28-observation distribution (112/28 = 4.00), the exclusive total-versus-questions example (3.25 versus 4.2727), grouped-component results (3.00 versus 3.75), and the floating-point threshold example. These are arithmetic checks, not executed application tests.

No application tests were executed or claimed to pass. Canvas artifact availability and DSU privacy and identity-provider arrangements were not independently tested. Only synthetic numerical scenarios were used.

## 6. Outstanding Questions

These are details needed to apply the owner’s answers, not requests to answer Q-05, Q-06, or Q-30 again:

- What source-field precedence identifies a counted auto-zero when a record also carries a “missing” flag?
- How will DSU’s privacy authority classify and govern stored distributions from very small sections?
- Which concrete Canvas file formats support the pilot’s New Quizzes, Classic Quizzes, and rubrics at the required component level? The owner has identified their use; Phase 3 still needs to verify available data.

## 7. Overall Recommendation

Recommend revision and follow-up review. Apply the owner’s answers throughout the Phase 1 documents, specify the remaining operational rules, and obtain the identified institutional determinations before approving the affected requirements. Only the project owner may approve the phase.