## 1. Review Metadata

- Review ID: REV-002, follow-up requirements review
- Date: 2026-11-27
- Reviewed revision: phase/requirements at e2bd1b7665715e6ca9801c0a375d2aae617f6cbc, compared with main at e7afc4816e76dedd370af961e13b65d5af43a8d1. The working tree was clean.
- Scope: The revised Phase 1 documentation, the original review, and Claude Code’s response. I reviewed the specification, status, decisions, glossary, open questions, requirements review, and prioritization catalogue. No application code was reviewed.

## 2. Executive Summary

The revisions resolve six of the seven prior findings. The owner’s answers are recorded; the exclusive instrument mapping rule, zero-score precedence, authentication choices, general export, and overlapping-term model are reflected in the requirements. The small-population finding is partially resolved: the Office of Assessment’s non-retention direction is recorded, but three rules needed to enforce it are inconsistent or incomplete.

## 3. Summary of Findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 3 | 0 | 0 | 0 |

### Prior finding disposition

| Original finding | Status |
|---|---|
| IR-P1-002-01 — decision reconciliation | Resolved |
| IR-P1-002-02 — instrument selection and weighting | Resolved; the unequal weighting is disclosed as an accepted consequence |
| IR-P1-002-03 — small-population privacy | Partially resolved; see findings below |
| IR-P1-002-04 — zero and missing precedence | Resolved |
| IR-P1-002-05 — authentication | Resolved |
| IR-P1-002-06 — Watermark scope | Resolved |
| IR-P1-002-07 — overlapping terms | Resolved |

## 4. Detailed Findings

### REV-002-01 — A correction below the privacy threshold retains earlier evidence

- Severity / category: High / privacy and historical versioning
- Basis: D-064, D-066, D-069 and approved amendment SA-02 require that no assessment evidence be retained for a section with fewer than five students; specification §4.1 prohibits persistent student-linked information.
- References: REQUIREMENTS_REVIEW.md:1283, REQUIREMENTS_REVIEW.md:1292, REQUIREMENTS_PRIORITIZATION.md:198.
- Evidence and impact: The approved rule says a corrected import that reduces a section below k withdraws its evidence from current calculations, while earlier evidence versions remain in history and finalized snapshots remain unaffected. Thus scores can remain stored for a section now known to have fewer than five eligible students. Excluding them from current calculations does not meet the stated non-retention rule.
- Corrective action: Define what happens to earlier distributions, derived statistics, and finalized snapshots when a correction establishes that the section was below k. Resolve the privacy requirement and historical-reproducibility requirement together with the owner and Office of Assessment.
- Acceptance criteria: A synthetic correction from five eligible students to four has an explicit, testable storage and report outcome. No retained score data violates the approved privacy determination.

### REV-002-02 — Raising k cannot be applied using the retained eligibility flag

- Severity / category: High / privacy rule enforceability
- Basis: D-069 permits an Administrator to raise k; the approved rule stores only whether a section met k, not its student count.
- References: REQUIREMENTS_REVIEW.md:1286, REQUIREMENTS_REVIEW.md:1290, DECISION_LOG.md:111.
- Evidence and impact: If k rises from 5 to 10, a stored “met k” flag cannot distinguish a six-student section from a twelve-student section. The rule nevertheless says to suppress retained data from sections below the new value. Original identifiable imports are discarded, so the count cannot simply be reconstructed from them.
- Corrective action: Specify whether an increase applies prospectively or to existing sections, and what permitted information supports the latter. Reconcile that choice with the statement that raising k does not delete retained data.
- Acceptance criteria: With synthetic sections of six and twelve students, a change from k = 5 to k = 10 produces the approved behavior for both, without relying on a count the system does not retain.

### REV-002-03 — Anonymous frequency and manual imports cannot establish the student threshold as specified

- Severity / category: High / import eligibility and privacy
- Basis: D-066 makes the number of students in a section the retention criterion; the MVP requires anonymous frequency CSV and manual frequency entry.
- References: REQUIREMENTS_REVIEW.md:1286, REQUIREMENTS_PRIORITIZATION.md:174, REQUIREMENTS_PRIORITIZATION.md:175.
- Evidence and impact: A score-frequency table supplies observation counts, not a unique count of students in the section. Thirty observations can come from fewer than five students across components. Manual frequency entry has the same limitation. The rule says the student count is computed in memory “during import,” but these accepted input paths may contain no student-level rows from which to compute it. Incorrectly treating observations as students could retain prohibited small-section evidence.
- Corrective action: Define a privacy-threshold verification path for frequency-only and manual entry, such as an authorized section-count attestation or another approved source, without persisting student identifiers. Define what happens when the threshold cannot be established.
- Acceptance criteria: A synthetic frequency file containing 30 observations from four students cannot pass retention validation solely because its observation count is 30.

## 5. Validation Performed

I checked the revised rules and their references against the owner’s Q-01–Q-52 answers, the decision log, catalogue, prior review, and development response. The new examples’ arithmetic is consistent: the privacy example is 206/56 = 3.6786, the zero-precedence example is 101/28 = 3.6071, and the overlapping-term example is 207/57 = 3.6316. I also verified that the instrument example still yields 4.2727 versus 3.25 under the two permitted modes.

No application tests were present or executed. The findings concern requirement-level behavior and can be verified with synthetic data during design and testing.

## 6. Outstanding Questions

The owner and Office of Assessment need to determine how the non-retention rule applies to historical versions after a correction, how a raised k applies to existing evidence, and how frequency-only imports establish section size. These questions concern applying the approved policy; they do not reopen Q-05 or Q-06. OIE methodology ratification and the other institutional actions remain tracked in PROJECT_STATUS.md.

## 7. Overall Recommendation

Recommend revision and follow-up review of the small-population requirements before the SRS is approved. The remaining Phase 1 corrections are focused, but they determine whether the approved privacy rule can be enforced. Approval remains the project owner’s decision.