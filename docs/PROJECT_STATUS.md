# Project Status — Academic Program Assessment System

| Field | Value |
|---|---|
| Last updated | 2026-11-24 |
| Current phase | **Phase 1 — Requirements Analysis** (initial review complete) |
| Phase status | Awaiting project owner decisions on the open questions and independent review by Codex |
| Branch | `phase/requirements` (uncommitted changes; no commit has been authorized) |
| Next checkpoint | Owner approval of the requirements review → SRS drafting → Phase 1 approval |

## Phase Overview

Phase numbering follows `CLAUDE.md` (proposed in PD-001).

| Phase | Name | Status |
|---|---|---|
| P1 | Requirements analysis | **In progress.** Review delivered; SRS pending resolution of the open questions. |
| P2 | Assessment methodology design | Not started. Blocked on P1 approval and the Tier B questions. |
| P3 | External integration feasibility | Not started. Institutional requests (Q-28, Q-30) can begin now. |
| P4 | System architecture | Not started |
| P5 | Database design | Not started |
| P6 | User interface and workflow design | Not started |
| P7 | Implementation planning | Not started |
| P8 | Incremental implementation | Not started. No production code is authorized. |
| P9 | Testing, deployment and documentation | Not started |

## Work Completed

### 2026-11-24 — Initial requirements review (task: `prompts/INITIAL_DEVELOPMENT_TASK.md`)

- A full critical review of `docs/PROJECT_SPECIFICATION.md`. It records 100 issues: 9 Critical, 41 High, 39 Medium and 11 Low, plus 9 simplification opportunities.
- Independent verification of every worked example in the specification. All are correct. New counter-examples were added for mapping granularity, grouped components and floating-point threshold errors.
- 40 open questions, in four tiers by when an answer is needed. Each has a recommended answer.
- A preliminary requirements catalogue of 217 entries with provisional IDs (177 M, 21 D, 9 F, 10 X), and a candidate MVP mapping.
- Decision log: 17 baseline decisions recorded and 23 proposed decisions awaiting approval.
- A glossary of the project's terms. Proposed terms are marked.

## Deliverables

| Document | Status |
|---|---|
| `docs/requirements/REQUIREMENTS_REVIEW.md` | Draft v0.1. Ready for independent review. |
| `docs/requirements/OPEN_QUESTIONS.md` | v0.1. All 40 questions open. |
| `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` | Draft v0.1. IDs are provisional. |
| `docs/DECISION_LOG.md` | Baseline recorded; proposals pending |
| `docs/GLOSSARY.md` | v0.1 |
| `docs/PROJECT_STATUS.md` | This document |
| SRS | **Not started.** It will not be finalized until the open questions are resolved (per the task instruction). |

## Most Significant Open Items

1. **Q-02 Small-population policy (Critical).** Distributions for very small sections are effectively individual records. Needs owner direction and DSU privacy-authority input.
2. **Q-05 Mapping granularity as an implicit weight (Critical).** An instructor's choice can shift PLO attainment by more than one point.
3. **Q-06 Overlap rules (Critical).** Overlap emerges per outcome and per program, not at mapping time.
4. **Q-14 Official evidence eligibility (Critical).**
5. **Q-01 Methodology approval authority.** Determines who ratifies the policy answers.
6. **Institutional requests with long lead times:**
   - Q-28: Canvas sandbox and developer-key policy.
   - Q-30: Watermark modules and contact.
   - Q-25: SSO.
   - Q-26: hosting.

## Risks (Summary)

| Risk | Level | Reference |
|---|---|---|
| Re-identification through small-population distributions | Critical | CON-01, SEC-01 |
| Official attainment sensitive to instructors' mapping choices | Critical | METH-01 |
| Undetected overlap inflating outcome evidence | Critical | METH-02 |
| Canvas API access requiring DSU administrator approval | High | TD-01 |
| Watermark capabilities unknown or overlapping | High | TD-05 |
| Methodology policy lacking institutional ratification | High | GOV-04 |
| Identifiable data leaking through transient processing channels | High | SEC-02 |
| Unclear operational ownership and hosting | High | MIS-08, ID-07 |

The full register is in `docs/requirements/REQUIREMENTS_REVIEW.md` §10.

## Recommended Next Steps

1. **Owner:** review the requirements review and answer the Tier A questions (Q-01 – Q-04, Q-11 – Q-13, Q-16 – Q-21, Q-23, Q-31, Q-36, Q-37). Answering the Critical Tier B questions (Q-05, Q-06, Q-14) early would also help.
2. **Owner:** send the institutional requests in parallel (Q-25, Q-26, Q-28, Q-30, and the privacy consultation for Q-02).
3. **Codex:** independent review per `prompts/INITIAL_REVIEW_TASK.md`.
4. **Claude Code (after authorization):** address the review findings, record the decisions, then draft the SRS with user stories, acceptance criteria and a traceability matrix.

## Change History

| Date | Change |
|---|---|
| 2026-11-24 | Initial status document created at the conclusion of the Phase 1 requirements review |
