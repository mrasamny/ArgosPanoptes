# Requirements Review — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/REQUIREMENTS_REVIEW.md` |
| Version | 0.9 (Response to follow-up review REV-004) |
| Date | 2026-11-24 (v0.1); 2026-11-27 (v0.2 – v0.9) |
| Phase | Phase 1 — Requirements Analysis |
| Author | Claude Code (development agent) |
| Source reviewed | `docs/PROJECT_SPECIFICATION.md` at commit `e7afc48` (branch `phase/requirements`) |
| Status | All owner questions (Q-01 – Q-56) answered. The Office of Assessment's backup determination received (D-074). Other institutional actions outstanding. Ready for follow-up review. |

Related documents:

- `docs/requirements/OPEN_QUESTIONS.md`: questions requiring project owner or institutional answers (`Q-xx`).
- `docs/requirements/REQUIREMENTS_PRIORITIZATION.md`: the preliminary requirements catalogue with identifiers and priority classes.
- `docs/DECISION_LOG.md`: baseline principles, owner decisions and proposals.
- `docs/GLOSSARY.md`: definitions of the terms used here.

### Revision 0.2 (2026-11-27)

The owner answered Q-01 – Q-40. The independent review `docs/reviews/REV-001-REQUIREMENTS.md` (IR-P1-002) asked for those answers to be applied consistently. Version 0.2 makes the following changes:

- Each affected issue now carries an **"Owner decision (v0.2)"** note, and the issue register (§10) has a resolution column.
- Recommendations that the owner rejected or amended are marked as superseded. They are not deleted, so that the reasoning remains traceable.
- A new §13 defines the operational rules needed to apply the owner's answers (R-01 – R-07). It includes synthetic worked examples.
- A new issue, METH-15 (group-graded rubrics), arises from the owner's answer to Q-29.

The v0.1 analysis below is otherwise unchanged. The development response to the review is in `docs/reviews/REV-001-RESPONSE.md`.

### Revision 0.3 (2026-11-27)

The owner answered the follow-up questions Q-41 – Q-48 (D-058 – D-065):

- Q-41, Q-42, Q-43, Q-46 and Q-48 accept the recommendations as written. R-01 – R-07 and the METH-15 recommendation are approved.
- Q-44 and Q-45 supply facts: about 50 CS sections per term; the owner operates the system; RPO 4 months, RTO 1 week; about 20 users and 60 sections per term.
- Q-47 reports DSU's privacy determination: **no data is retained when *k* < 5**. This reverses the "store all evidence" part of Q-02 and withdraws the proposed amendment SA-01. The new §13.3.1 proposes how to apply the determination, and Q-49 – Q-51 ask the owner to confirm it.

Each affected issue carries an **"Owner decision (v0.3)"** note where the v0.2 note no longer holds.

### Revision 0.4 (2026-11-27)

The owner answered Q-49 – Q-51 (D-066 – D-068):

- The threshold *k* counts **students in the section**, not observations. A section with 10 students and 4 observations is retained.
- A record of withheld evidence is kept.
- The determination was made by the Office of Assessment.

§13.3.1 is rewritten accordingly, with a new worked example. Q-52 asked the owner to confirm the details that follow from these answers; the owner accepted them as written (D-069).

### Revision 0.5 (2026-11-27)

Follow-up review `docs/reviews/REV-002-REQUIREMENTS.md` found three enforceability gaps in the small-population rule:

- corrections that bring a section below *k*;
- raising *k*;
- establishing the student count for anonymous imports.

The new §13.3.2 proposes rules for each (PD-033 – PD-035), with synthetic examples. Q-53 – Q-55 ask for the owner's decision. The development response is in `docs/reviews/REV-002-RESPONSE.md`.

### Revision 0.6 (2026-11-27)

The owner approved the REV-002 proposals:

- Q-53: Option A, purge (D-070);
- Q-54: fix *k* at 5 and store each retained section's student count (D-071);
- Q-55: an audited student-count declaration for anonymous imports (D-072).

§13.3.2 is now approved. It supersedes §13.3.1 items 1 (count storage), 2 and 4.

### Revision 0.7 (2026-11-27)

Follow-up review `docs/reviews/REV-003-REQUIREMENTS.md` found that the administrative-enrollment-count path in §13.3.2 part C is undefined and could count ineligible students. The new §13.3.2 part D proposes removing it (PD-036). Q-56 asks for the owner's decision. The response is in `docs/reviews/REV-003-RESPONSE.md`.

### Revision 0.8 (2026-11-27)

The owner accepted Q-56 (D-073). The administrative-count path is removed. For anonymous imports, retention eligibility now comes only from the importer's audited declaration of eligible students.

### Revision 0.9 (2026-11-27)

Follow-up review `docs/reviews/REV-004-REQUIREMENTS.md` found superseded correction wording still active in §13.3.1 and PRV-011. The superseded items in §13.3.1 (items 1, 2 and 4, and criteria (e) and (f)) are now struck through, with the approved D-070 and D-071 rules stated inline. PRV-011 is corrected. No decision changed. The response is in `docs/reviews/REV-004-RESPONSE.md`.

---

## 1. Purpose and Scope

This document critically reviews the project specification. It identifies:

- missing, ambiguous and conflicting requirements;
- unresolved business rules;
- concerns with the assessment methodology;
- technical and institutional dependencies;
- security and privacy risks;
- opportunities for simplification.

It is an input to the Software Requirements Specification (SRS). It is **not** the SRS. As instructed, the SRS will not be finalized until the open questions have been discussed and resolved.

This review does not design the architecture, database or user interface. Where an issue has architectural or database consequences, the review states the *requirement-level* implication and defers the design to the appropriate phase.

### 1.1 Method

1. I read the full specification (2,266 lines) and the agent instructions (`CLAUDE.md`, `AGENTS.md`).
2. I extracted the requirements and assigned preliminary identifiers (see `REQUIREMENTS_PRIORITIZATION.md`).
3. I examined each section for completeness, internal consistency, testability and feasibility.
4. I traced each assessment principle through every aggregation level (component → section CLO → course CLO → PLO → accreditation outcome → multi-term) to find edge cases.
5. I independently recomputed every worked numerical example in the specification (Section 9).
6. I built new numerical counter-examples where a concern depends on arithmetic (Section 5.4).

### 1.2 Issue Identifiers

| Prefix | Category |
|---|---|
| GOV | Governance and process inconsistencies |
| CON | Conflicting requirements |
| AMB | Ambiguous requirements |
| MIS | Missing requirements |
| BR | Unresolved business rules |
| METH | Assessment methodology concerns |
| TD | Technical dependencies |
| ID | Institutional dependencies |
| SEC | Security and privacy risks |
| SIMP | Opportunities for simplification |

### 1.3 Priority Definitions

| Priority | Meaning |
|---|---|
| **Critical** | Affects privacy compliance, the correctness of official attainment results, or the core evidence model. It must be resolved before the phase in which it is assigned can be approved. |
| **High** | Materially shapes the design of the assigned phase. Resolve it before that phase begins or as its first activity. |
| **Medium** | Should be resolved. A workable default exists and is recommended. |
| **Low** | A clarification or minor gap with limited impact. |

### 1.4 Resolution Phases

The phase numbering follows the approval checkpoints in `CLAUDE.md`. GOV-01 explains how it differs from the specification's §7.

| Code | Phase |
|---|---|
| P1 | Requirements analysis |
| P2 | Assessment methodology design |
| P3 | External integration feasibility |
| P4 | System architecture |
| P5 | Database design |
| P6 | User interface and workflow design |
| P7 | Implementation planning |
| P8 | Incremental implementation |
| P9 | Testing, deployment and documentation |

---

## 2. Executive Summary

The specification is unusually thorough and internally coherent on its central concern: an anonymous, observation-weighted, deduplicated attainment calculation. Its mathematical core is sound. Every worked example checks out (Section 9). Its privacy intent is clear and conservative. The separation between evidence and mappings is the right foundation.

The most significant concerns are listed below. Each would affect correctness, privacy or core design if left unresolved.

1. **Small populations defeat anonymity (CON-01, SEC-01). Critical.** The specification forbids records linking scores to the same student. But when a section has one student, every stored distribution *is* that student's record. With two or three students, distributions across components can often be partly linked. A minimum-population policy is required. It likely needs consultation with DSU's privacy or FERPA authority.
2. **Mapping granularity silently becomes a weighting decision made by instructors (METH-01, CON-03). Critical.** Consider an examination mapped as 10 separate questions instead of 1 overall score. It contributes 10 times the observations. In the worked example in METH-01, this choice alone moves a PLO from 3.25 to 4.27. The specification prohibits "arbitrary weighting controls for individual instructors," but the default methodology creates exactly such a control implicitly.
3. **Overlap rules must be evaluated per outcome, not per mapping (METH-02). Critical.** A parent score (overall exam) and its child (Question 5) may be mapped to *different* CLOs, which is legitimate. Both CLOs may then map to the same PLO in one program but not in another. The overlap therefore emerges only at aggregation time, differs between programs, and is invisible to the instructor who created the mappings.
4. **Grouped components are ambiguous (METH-03). High.** "Sum the group per student, then normalize" and "pool the individual questions" produce different means (3.00 vs 3.75 in the METH-03 example). They also produce different observation counts. The first requires transient per-student linkage that many source files do not provide.
5. **Exact arithmetic is needed (METH-06). High.** Under binary floating point, 0.44/0.55 × 5 evaluates to 3.9999999999999996. An observation that exactly meets a 4.00 threshold would be classified as below it. Threshold counts and pooled-mean agreement require exact (rational or fixed-decimal) arithmetic.
6. **The normalization formula assumes a ratio scale starting at zero (METH-04). High.** A 4-level rubric scored 1–4 cannot produce a normalized score below 1.25. Pass/fail, complete/incomplete and letter-grade data have no defined normalization.
7. **Canvas data quality rules are unspecified (BR-01 to BR-10). High.** Missing submissions may be auto-zeroed by Canvas policy and are indistinguishable from real zeros in a gradebook CSV. Late penalties reduce scores for non-learning reasons. Canvas's built-in "Test Student" appears in exports. Each of these directly affects official attainment.
8. **Evidence that is not tied to a course section is excluded (CON-02). High.** Exit examinations, capstone portfolios scored by committees, and internship evaluations are common program-level evidence, especially for ABET. "Assessment must occur at the course-section level" excludes them.
9. **Key scoping definitions are missing (AMB-01, AMB-02, AMB-11, MIS-03).** The specification does not define what an assessment period or cycle is, which evidence is eligible for an official PLO result, or whether accreditation or institutional outcomes aggregate across programs. Without an expected-evidence (assessment plan) model, the required distinction between "not assessed" and "not scheduled" cannot be made.
10. **Key institutional dependencies are unconfirmed (ID-01 to ID-07).** These are: who approves the methodology as academic policy; Canvas developer-key approval; SSO; hosting; Watermark module and capabilities; and faculty-governance policy on the visibility of section-level, instructor-identifiable results.

**Overall assessment.** The requirements are a strong basis for an SRS. However, 40 open questions remain (`OPEN_QUESTIONS.md`). Seventeen of them (Tier A, including the minimum-N policy, Q-02) must be answered before the SRS is finalized. The remaining Critical methodology questions (Q-05, Q-06 and Q-14) must be answered before Phase 2 can be approved. No issue found requires abandoning any fundamental principle in `CLAUDE.md`. Several principles need precise operational definitions, which this review recommends.

### 2.1 Issue Counts

| Category | Critical | High | Medium | Low | Total |
|---|---:|---:|---:|---:|---:|
| GOV — Governance | 0 | 2 | 1 | 1 | 4 |
| CON — Conflicts | 2 | 2 | 4 | 1 | 9 |
| AMB — Ambiguities | 1 | 6 | 6 | 1 | 14 |
| MIS — Missing | 0 | 5 | 6 | 5 | 16 |
| BR — Business rules¹ | 2 | 9 | 6 | 1 | 18 |
| METH — Methodology | 2 | 6 | 6 | 1 | 15 |
| TD — Technical deps. | 0 | 4 | 4 | 0 | 8 |
| ID — Institutional deps. | 1 | 4 | 2 | 0 | 7 |
| SEC — Security/privacy | 1 | 4 | 4 | 1 | 10 |
| SIMP — Simplification | — | — | — | — | 9 |
| **Total (excluding SIMP)** | **9** | **42** | **39** | **11** | **101** |

¹ BR-12 and BR-13 are business-rule views of METH-02 and CON-01. They are counted in both categories, so the total contains two cross-referenced entries.

The complete register is in Section 10.

---

## 3. Governance and Process Inconsistencies

### GOV-01 — Phase numbering differs between `CLAUDE.md` and the specification

- **Priority:** Low | **Resolve in:** P1 | **Question:** Q-37

> **Owner decision (v0.2):** Accepted (Q-37). The `CLAUDE.md` numbering is authoritative.

The specification's §7 defines 8 phases, with architecture and database design combined in Phase 4. `CLAUDE.md` defines 9 approval checkpoints, with architecture (4) and database (5) separate and implementation planning as 7. Phase numbers in reviews and status reports will therefore be ambiguous.

**Recommendation.** Use the `CLAUDE.md` numbering as authoritative, because it governs the approval checkpoints. Record the mapping in the decision log. Architecture and database design may be reviewed together if the owner prefers, but they keep separate approval records.

### GOV-02 — The specification's "initial deliverables" exceed the Phase 1 task boundary

- **Priority:** Medium | **Resolve in:** P1 | **Question:** Q-37

> **Owner decision (v0.2):** Accepted (Q-37).

§8 asks the "initial response" to include a methodology evaluation, an anonymous data model, a conceptual domain model, Canvas and Watermark feasibility, a preliminary architecture and technology stack, and an MVP recommendation. The Phase 1 task prohibits beginning architecture or database design. `CLAUDE.md` requires stopping at each phase.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Produce all §8 deliverables now as "preliminary" | Matches §8 literally; gives an early full picture | Violates the task boundary; risks anchoring later phases on unreviewed design |
| B. Address §8 items only as requirement-level implications now, and produce the formal deliverables in their phases | Respects the phase gates; each deliverable gets its own review | The owner waits longer for the architecture and stack recommendation |

**Recommendation.** Option B. This review covers §8.1, §8.2, §8.10, §8.11 and §8.12 in full. It covers §8.3 (methodology), §8.4 (storage model), §8.6 and §8.7 (integration) and §8.9 (MVP) only as concerns, hypotheses and requirement implications. §8.5 (domain model) and §8.8 (architecture) are deferred entirely.

### GOV-03 — The proof-of-concept data source conflicts with the synthetic-data rule

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-28

> **Owner decision (v0.2):** Accepted (Q-28). The request for a sandbox with fabricated students is still to be made to DSU.

§5.11.1 calls for a Canvas proof of concept "using authorized, representative data." `CLAUDE.md` and §7 require synthetic assessment data and forbid identifiable student information in development examples. Real Canvas course data would necessarily pass identifiable data through development tooling.

**Recommendation.** Conduct the proof of concept in a Canvas sandbox or test course populated with fabricated student accounts and synthetic submissions. This needs DSU Canvas administration to provision it (ID-01). If real data is ever needed to confirm format fidelity, that requires a separate, explicit, documented authorization and handling procedure.

### GOV-04 — Who approves the methodology as academic policy?

- **Priority:** High | **Resolve in:** P1 | **Question:** Q-01

> **Owner decision (v0.2):** Accepted (Q-01). The owner decides; the Office of Institutional Effectiveness (OIE) ratifies methodology and academic policy decisions.

`CLAUDE.md` prohibits the development agent from making academic policy decisions. Many open items are academic policy rather than engineering:

- how to treat extra credit, missing submissions, late penalties and rubric scales;
- attainment targets;
- minimum-N suppression;
- whether indirect evidence counts.

It is not stated whether the project owner decides these alone, or whether DSU's Office of Institutional Effectiveness (or its equivalent assessment office), an assessment committee or program faculty must ratify them. A methodology that differs from institutional expectations could be rejected after implementation.

**Recommendation.** The owner should identify the approving authority for methodology and policy items, and whether institutional ratification is required before Phase 2 is approved. The `DECISION_LOG.md` entry for each policy decision should then record that authority.

---

## 4. Conflicting Requirements

### CON-01 — Small populations versus "no records linking scores to the same student"

- **Priority:** Critical | **Resolve in:** P1 (policy), P2 (rules), P4/P5 (enforcement) | **Spec:** §4.1, §5.13, §6.1 | **Questions:** Q-02, Q-18

> **Owner decision (v0.2):** Accepted (Q-02). The determination by DSU's privacy authority is **still outstanding** (Q-47). The proposed operational rules for access, suppression, differencing and exports are in §13.3 (R-03).
>
> **Owner decision (v0.3):** DSU's privacy determination (Q-47, D-064) is that **no data is retained when *k* < 5**. This is Option B below. Its disadvantages (loss of small-section evidence, possible bias in PLO results) become accepted, documented consequences. The application of the rule is proposed in §13.3.1 (Q-49 – Q-51).
>
> **Owner decision (v0.4):** *k* counts students per section (Q-49, D-066). This is Option B applied per section: a section with fewer than 5 students retains nothing, while a section with 5 or more students retains all its evidence, including datasets with fewer than 5 observations. Option A's display suppression then protects those datasets. A record of withheld evidence is kept (Q-50, D-067). Details: §13.3.1, confirmed in Q-52 (D-069).

**Issue.** §4.1 forbids "records linking assessment scores across components, instruments, courses, or academic terms to the same student." When a section has exactly one valid observation per component (for example, an independent study or a thesis section), every component distribution is that student's score. Together, the stored distributions form a complete per-student score record, attributable through the section, term and instructor. With N = 2 or 3, distributions can often be partly linked, especially with extreme scores (if one score is 0 on every component, they almost certainly belong to the same student).

**Why it matters.** This is the one place where the evidence model contradicts the privacy model by construction. The distributions are, in substance, education records about identifiable individuals: anyone who knows the roster can identify the student. Under FERPA, the relevant question is whether information is "personally identifiable," which includes information that, alone or combined, would allow a reasonable person to identify the student. Small-cell data can meet that test. This review does not offer a legal determination. It flags the need for one.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Store all evidence regardless of N. Suppress display of distributions and statistics below a threshold *k* for anyone other than the section's own instructor. | Preserves calculation accuracy and complete aggregation; the instructor already knows the scores | The data at rest is still effectively student-level for tiny N; it relies on access control; differencing attacks remain possible (program total minus the other sections) |
| B. Refuse to store evidence for datasets with N < *k* | Strongest privacy | Loses evidence from small programs and graduate courses, biasing PLO results; small programs may have *all* sections below *k* |
| C. Store small-N evidence only in pooled form (merge sections or components before storing) | Reduces linkability | Breaks the component × section × version evidence identity, deduplication and traceability, which are core principles |
| D. Option A, plus classify the database as containing FERPA-protected data for security purposes (encryption at rest, access logging, retention), plus a minimum-N rule for *reporting outside the owning program* | Honest risk posture; preserves accuracy; aligns controls with actual sensitivity | More operational controls; needs institutional sign-off |

**Recommendation.** Option D, subject to review by DSU's FERPA or privacy authority:

- Store all evidence.
- Suppress distributions and fine-grained statistics below a configurable *k* (a candidate default is 5, to be approved) for users other than the section's instructor and authorized program reviewers.
- Show aggregate attainment with a "small population" flag.
- Treat the database as sensitive regardless of the absence of identifiers.

The specification's wording "must not contain records linking…" should be amended to state the small-N exception explicitly and the controls that mitigate it. Requires owner approval because it modifies a fundamental principle.

### CON-02 — "Assessment must occur at the course-section level" versus program-level evidence and combined sections

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.9, §5.10 | **Questions:** Q-03, Q-04

> **Owner decision (v0.2):** Accepted (Q-03, Q-04).

**Issue.** Programs commonly assess PLOs with evidence that does not belong to a single section:

- nationally normed exit examinations (for example, ETS Major Field Tests);
- capstone portfolios scored by a faculty committee;
- internship or co-op supervisor evaluations;
- senior exit surveys (indirect evidence).

Separately, Canvas courses often combine several sections (or cross-listed courses) in one shell. The gradebook CSV includes a section column, but other exports may not.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Section-only, as specified. Out-of-section evidence is excluded. | Simplest; matches the specification | Programs must keep parallel assessment records elsewhere; PLO attainment omits important evidence; contradicts the reduced-workload objective |
| B. Introduce a generic "assessment context" (a section, a section group, or a program-level administration within a term) to which evidence belongs | Captures real practice; the evidence model is unchanged (evidence still has one context) | More complexity in authorization and workflow (who "owns" a program-level administration); scope expansion needing approval |
| C. Section-only for MVP. Design evidence identity so that a later context type can be added without redesign. | Keeps the MVP small; avoids a costly migration later | Programs relying on exit exams are under-served initially |

**Recommendation.** Option C. For combined Canvas shells, require evidence to be split by section during transient import processing when the source provides section membership. Where it does not, allow evidence to be attributed to an explicitly declared **section group** (a set of sections of the same course in the same term) and report it as such (see BR-15). Requires owner decision.

### CON-03 — Implicit instructor weighting versus "no arbitrary weighting controls for instructors"

- **Priority:** Critical | **Resolve in:** P2 | **Spec:** §5.14.10, §5.14.11, §5.12 | **Question:** Q-05

> **Owner decision (v0.2):** The recommendation was **rejected** (Q-05). The owner adopted the exclusive instrument-selection rule instead. See METH-01 and §13.2 (R-01).

Explained in full under METH-01. Under observation-weighted aggregation, the instructor's choice of mapping granularity determines the weight of their evidence (whole instrument, groups, or individual questions). This is an implicit, unconstrained weighting control. It conflicts with §5.14.11's prohibition and with the consistency objective in §3 item 9.

### CON-04 — Director cannot modify instructor evidence versus operational reality

- **Priority:** Medium | **Resolve in:** P2 (policy), P6 (workflow) | **Spec:** §5.2.2, §5.16 | **Question:** Q-20

> **Owner decision (v0.2):** Accepted (Q-20). Self-submitted assessments are finalized by a different authorized person.

**Issue.** Several realistic cases have no defined path:

- An adjunct instructor leaves before submitting.
- An instructor is on leave.
- A section was taught but nobody performed the import.

Separately, a Director who also teaches a section would review and finalize their own submission. This defeats the purpose of review.

**Recommendation.**

- Allow a Director or Administrator to **reassign** a section's assessment to another instructor, or to themselves, with an audited reason. The assessment then becomes theirs to submit. The prohibition on editing another person's submitted evidence is preserved.
- When the submitter is also the finalizer, require finalization by a different authorized person (another Director with scope, or an Administrator), or allow self-finalization with an explicit audited attestation.

Requires owner decision on which.

### CON-05 — "Minimize instructor workload" versus "exact score-frequency distributions required"

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §3, §5.11.3, §5.13 | **Question:** Q-23

> **Owner decision (v0.2):** Accepted (Q-23).

Some instructors will have only a mean and a count, or a percentage meeting a threshold, from external sources or legacy spreadsheets. Accepting such "summary-only" evidence would break the principle that official attainment equals the mean of the pooled distribution, because no distribution exists.

**Recommendation.** Do not accept summary-only evidence for official attainment. If it is needed for legacy or historical data, store it as a separate, explicitly labelled class of evidence. It is excluded from official calculations and pooled distributions, and reported separately. Requires owner decision.

### CON-06 — Client-side sanitization preference versus server-side validation and API import

- **Priority:** Medium | **Resolve in:** P3/P4 | **Spec:** §5.11.4 | **Question:** Q-24

> **Owner decision (v0.2):** Accepted (Q-24).

**Issue.** Client-side (browser) sanitization means identifiable data never reaches the server. However:

1. The server cannot independently validate what was discarded, such as section membership, attempt selection or excused flags.
2. Group scores requiring per-student linkage must then be computed in the browser.
3. Direct Canvas API import is inherently server-side, because the server holds the token, unless the browser calls Canvas directly. Whether Canvas permits that cross-origin call is a Phase 3 question.
4. Parsing QTI/ZIP/XLSX in the browser increases front-end complexity.

**Recommendation.** Treat the "prefer client-side" clause as a preference, not a mandate. Adopt one canonical, well-tested sanitization pipeline. Phase 4 decides where it runs, after the Phase 3 findings, using these criteria: the privacy leakage surface (SEC-02), testability, and parity across import paths.

### CON-07 — Cross-program visibility versus instructor-identifiable results

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.2.2, §5.17 | **Questions:** Q-18, Q-36

> **Owner decision (v0.2):** Accepted (Q-18).

**Issue.** §5.2.2 lets a Director see results from any course in their curriculum, including courses owned by other units. §5.17 supports filtering by instructor. Section-level results identify the instructor, so a Director in another department could compare named colleagues' section attainment. Many institutions have policies, sometimes in collective bargaining agreements, that program assessment data must not be used for individual faculty evaluation.

**Recommendation.**

- By default, cross-program Directors see course-level aggregates only, not section- or instructor-level results.
- The owning-program Director sees section-level results.
- The owner should confirm institutional policy on using assessment results in faculty evaluation, and whether that policy requires a disclaimer or access restriction.

### CON-08 — The MVP list omits capabilities the likely pilot programs need

- **Priority:** Medium | **Resolve in:** P1 (direction), P7 (final) | **Spec:** §7 Phase 6, §2.1 | **Question:** Q-31

> **Owner decision (v0.2):** Answered (Q-31). Computer Science pilots the system. It uses the ABET outcomes as its PLOs, is not yet accredited, and plans to seek accreditation within three years. The resulting MVP interpretation is in §13.8 (R-07). **v0.3:** R-07 approved (Q-43, D-060).

The specification's MVP list (16 items) omits:

- accreditation outcome attainment and reports;
- multi-term aggregation;
- PLO/CLO versioning beyond preserving finalized records.

Yet ABET-accredited programs (Computer Science, Engineering) are the specification's leading example and plausible pilots. ABET reporting is organized around Student Outcomes, usually over multi-year cycles.

**Recommendation.** If the pilot programs are ABET-accredited, include accreditation outcome mapping and single-framework attainment in the MVP. This is inexpensive because it reuses the same aggregation over a wider eligibility query (SIMP-03). Defer multi-term aggregation to the release immediately after the MVP. Confirm the pilot programs.

### CON-09 — Term codes are not an ordering, but effective dating requires ordering

- **Priority:** Low | **Resolve in:** P2/P5 | **Spec:** §5.3

> **Owner decision (v0.2):** Superseded by the owner's term-model direction (Q-13). See §13.5 (R-04).

**Issue.** §5.3 correctly forbids deriving chronology from term codes, but effective-dated entities require an ordering of terms. Summer sub-sessions may overlap other terms.

**Recommendation.** Order terms by start date with an explicit, Administrator-maintained sequence number as a tiebreaker. Define "effective from term X" as applying to all terms whose sequence is ≥ X's sequence.

---

## 5. Ambiguities, Missing Requirements, Business Rules and Methodology Concerns

### 5.1 Ambiguous Requirements

#### AMB-01 — Assessment period, assessment cycle and academic year are undefined

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.3, §5.14.14, §5.17 | **Question:** Q-13

> **Owner decision (v0.2):** Amended (Q-13). DSU uses a mixture of semesters, overlapping accelerated sessions and other structures. Administrators define terms, codes and durations. See §13.5 (R-04).

"Assessment cycle" appears in reporting filters and multi-term aggregation but is never defined. The following are also unclear:

- whether an academic year runs Fall–Summer (as the term-code examples suggest: 202601 = Fall 2025, 202614 = Summer 2026);
- whether winter and summer sub-sessions are separate terms;
- whether a cycle is a fixed multi-year rotation (for example, each PLO assessed once every three years) or an arbitrary range.

**Recommendation.**

- *Academic year*: an Administrator-maintained attribute of each term.
- *Assessment period*: any set of terms used for a calculation.
- *Assessment cycle*: a named, Administrator- or Director-defined set of consecutive terms for a program.

A full PLO rotation schedule belongs to the assessment-plan question (MIS-03).

#### AMB-02 — Which evidence is eligible for an official PLO result?

- **Priority:** Critical | **Resolve in:** P2 | **Spec:** §5.14.6, §5.17 | **Question:** Q-14

> **Owner decision (v0.2):** Accepted (Q-14).

Undefined eligibility criteria include:

1. Only finalized section assessments, or also submitted ones?
2. Elective courses, or only required ones?
3. A course that was in the curriculum for only part of the period?
4. Sections of graduate courses cross-listed with undergraduate courses?
5. Evidence classified as indirect (MIS-02)?

Each choice changes official attainment.

**Recommendation.** An official result includes only evidence that meets *all* of these conditions:

- It belongs to a **finalized** section assessment.
- Its course was associated with the program in the **section's term**, whether required or elective. Electives should be included but labelled in contribution analysis.
- It is mapped through CLO→PLO mappings **effective in the section's term**.
- It is classified as **direct** evidence.

Preliminary reports may include submitted (not yet finalized) evidence and must be labelled as preliminary. Requires owner approval.

#### AMB-03 — "Comparability" of revised outcomes is undefined

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.4, §5.14.5, §5.14.14, §5.20 | **Question:** Q-15

> **Owner decision (v0.2):** Accepted (Q-15).

The specification requires that results from different outcome versions not be combined "unless their comparability has been established". It distinguishes a minor correction, a revision, a replacement and a discontinuation. It does not say:

- who establishes comparability;
- whether a minor correction creates a new version at all;
- how comparability affects trends.

It also leaves an important clarification implicit. **Different CLO versions may legitimately feed the same PLO.** The PLO aggregates over mappings, not over CLO identity. The comparability rule therefore applies to the outcome *being reported*: a CLO trend across CLO versions, or a PLO across PLO versions.

**Recommendation.**

| Change type | New version? | Comparable? | Who decides |
|---|---|---|---|
| Correction (typo, formatting) | No. The record is edited in place with an audit entry. | Yes | Director (audited) |
| Revision (meaning refined) | Yes | Yes only if the Director marks it "comparable", with justification | Director, visible to Administrator |
| Replacement | A new outcome, with a "replaces" link | No | Director |
| Discontinuation | Ends the effective period | n/a | Director |

#### AMB-04 — Which mapping version applies in multi-term aggregation?

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.8, §5.14.14 | **Question:** Q-15

> **Owner decision (v0.2):** Accepted (Q-15). For terms with overlapping sessions, "the section's term" is resolved by R-04.

When a CLO→PLO mapping changes between terms within a reporting period, the mapping could be applied per term (as it was effective) or as currently effective.

**Recommendation.** Always apply the mapping that was effective in each section's term. Report a period that spans a mapping change with a "mapping changed during period" notice. Retrospective application of current mappings is a separate, non-official retrospective analysis (§5.20).

#### AMB-05 — The equal-weighted CLO diagnostic is underspecified

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.11 | **Question:** Q-22

> **Owner decision (v0.2):** Accepted (Q-22).

Unresolved points:

- Over a multi-term period, is "CLO attainment" the CLO's pooled multi-term value, or does each term count separately?
- Does a CLO with very few observations (for example, N = 3) count equally?
- Do CLOs mapped to the PLO but with no evidence count?
- Which versions apply?

**Recommendation.**

- Use each CLO's pooled attainment over the whole period, at course level.
- Count only CLOs with at least one valid observation.
- Report "*n* of *m* mapped CLOs assessed" alongside the diagnostic.
- Display each CLO's N.
- Show a "low-N CLO" marker where N is below a configurable threshold. Do not exclude such CLOs.

#### AMB-06 — What is "an assessment" for workflow purposes?

- **Priority:** Medium | **Resolve in:** P2/P6 | **Spec:** §5.16 | **Question:** Q-04

> **Owner decision (v0.2):** Accepted (Q-04).

The workflow statuses attach to "course-section assessments," but the specification does not say:

- whether there is exactly one assessment per section per term;
- how co-instructors share it;
- how a section group (combined shell) is submitted;
- whether a section can be marked "not required".

**Recommendation.** One assessment record per section (or declared section group) per term. Any assigned instructor may edit it. One submission covers all assigned instructors. A Director may mark a section "assessment not required" with a reason, which interacts with MIS-03.

#### AMB-07 — The scope semantics of the Director role and of read-only stakeholders are undefined

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.2 | **Question:** Q-17

> **Owner decision (v0.2):** Accepted (Q-17).

A Director may hold scope over "multiple programs, departments, or a college." The specification does not say whether department scope confers authority over all programs in the department, or how deans, provost staff, Office of Institutional Effectiveness staff and accreditation liaisons see reports. §4.6 discourages new roles.

**Recommendation.**

- Keep three roles.
- Model scope as (role, scope type, scope entity, access level), where access level is *manage* or *read-only*. Department or college scope applies to all programs under that unit at the time of access.
- Deans and OIE staff become Directors with read-only scope, or Administrators with read-only scope, rather than a new role.

#### AMB-08 — Target ownership and precedence

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.2.1, §5.2.2, §5.4, §5.7, §5.15.2 | **Question:** Q-22

> **Owner decision (v0.2):** Accepted (Q-22).

Targets appear in several places:

- Administrator-configured thresholds;
- program-specific targets set by Directors "where authorized";
- PLO targets;
- CLO targets.

The precedence among them is not defined. A shared course's CLO target is set by the owning program, but another program might reasonably want its own. The three measures (mean target, observation threshold, target percentage) need distinct storage, versioning and approval.

**Recommendation.**

- Precedence: institutional default → program default → outcome-specific.
- A CLO target applies to the CLO in every program. Programs that need different expectations set them on their PLOs.
- Targets are versioned by effective term.

#### AMB-09 — Instrument-level distribution "selection rule"

- **Priority:** Low | **Resolve in:** P2 | **Spec:** §5.15.1

§5.15.1 requires instrument-level pooled distributions "using a clearly defined evidence selection rule" without stating the rule.

**Recommendation.** Use the instrument's overall-score component if it exists. Otherwise pool its leaf components. Never pool a parent with its own children.

#### AMB-10 — "Reproduce a finalized report": retrieval or recomputation?

- **Priority:** High | **Resolve in:** P4 | **Spec:** §4.2, §5.14.15, §5.17.7 | **Question:** Q-38

> **Owner decision (v0.2):** Accepted (Q-38).

The specification can be read two ways:

- "Reproduce" means retrieving a stored snapshot.
- "Reproduce" means recomputing from preserved inputs and getting the same answer.

The second requires every past methodology version's code to remain executable.

**Recommendation.** Do both:

1. Persist an immutable snapshot of each finalized result, together with a manifest of its inputs (evidence versions, mapping versions, methodology version, targets).
2. Require that recomputation from the manifest reproduces the snapshot for every methodology version still supported, verified by automated tests.

The snapshot is authoritative if a past methodology version is ever retired.

#### AMB-11 — Do accreditation and institutional frameworks aggregate across programs?

- **Priority:** High | **Resolve in:** P1 | **Spec:** §2.1, §5.5, §5.14.9 | **Question:** Q-16

> **Owner decision (v0.2):** Accepted (Q-16).

ABET-style accreditation is per program. However, §2.1 mentions "institutional assessment frameworks." Institutional learning outcomes and general education assessment naturally aggregate across many programs, and across courses that belong to no major program. Cross-program aggregation needs deduplication *across programs*. The same evidence may reach an institutional outcome through two programs' PLOs.

**Recommendation.** Calculate accreditation outcome attainment within one program's context only for the MVP. Treat institutional and general-education aggregation as a future enhancement. Even so, the engine's eligibility model must not assume a single program, so the enhancement remains a query change rather than a redesign. Owner to confirm whether general education assessment is in scope at all.

#### AMB-12 — Statistical conventions

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.15 | **Question:** Q-40

> **Owner decision (v0.2):** Accepted (Q-40).

These conventions are required but unspecified:

- population versus sample standard deviation;
- the quantile method (there are at least nine common definitions);
- boundary inclusivity for categories and thresholds;
- rounding (half-up versus half-even);
- display precision.

**Recommendation (to be formalized in Phase 2).**

- Population standard deviation, labelled as describing the observations rather than estimating a population parameter (see METH-07).
- A single documented quantile definition (Hyndman–Fan type 7 is the most widely used default) applied to the exact frequency distribution.
- Thresholds use "≥", inclusive.
- Presentation rounds half-up to two decimal places.

#### AMB-13 — "Approved numerical tolerance" is undefined

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §7 Phase 8 | **Question:** Q-40

> **Owner decision (v0.2):** Accepted (Q-40).

**Recommendation.** With exact arithmetic (METH-06), the tolerance for agreement between the pooled-distribution mean and official attainment is **zero**. A non-zero tolerance (for example, 1 × 10⁻⁹) applies only to floating-point visualization or statistics such as standard deviation.

#### AMB-14 — Who classifies a reimport?

- **Priority:** Medium | **Resolve in:** P2/P6 | **Spec:** §5.11.6

The specification lists five reimport cases: duplicate, revised scores, revised definition, new instrument, and separate administration. It does not say whether the system infers the case or the user declares it. Without student identifiers, the system cannot distinguish "revised scores" from "a different administration with similar scores."

**Recommendation.**

- The system detects *exact duplicates* automatically. Same source artifact, same section and an identical sanitized canonical representation means "no change, nothing stored."
- The system *proposes* "revised scores" or "revised definition" when the same source artifact differs.
- The user must *declare* "separate administration" or "new instrument."

### 5.2 Missing Requirements

| ID | Missing requirement | Priority | Phase | Recommendation | Q |
|---|---|---|---|---|---|
| MIS-01 | **Authentication method.** No identity provider or password policy is specified. | High | P3/P4 | *Superseded by Q-25:* support both local password accounts and an external OAuth 2.0/OIDC provider (for example, a self-hosted Authentik). Do not assume a DSU SSO trust. Require MFA for Administrators. Proposed security rules: §13.6 (R-05). | Q-25 |
| MIS-02 | **Direct versus indirect evidence.** Accreditors distinguish direct evidence (student work) from indirect evidence (surveys, self-assessments). Graded Canvas surveys usually award completion points, not achievement. | High | P1/P2 | Add an evidence classification attribute. Exclude indirect evidence from official attainment by default and report it separately. | Q-11 |
| MIS-03 | **Assessment plan or expected evidence.** Without it, "not assessed" cannot be distinguished from "not scheduled" (the specification asks for an evaluation of this). | High | P1 | See the detailed analysis below. | Q-12 |
| MIS-04 | **Program-level report finalization.** Section assessments are finalized, but there is no defined act that finalizes a *program* report for a period. Findings must attach to "report versions" (§5.18), which presupposes one. | High | P2/P4 | Add a Director action, "finalize program assessment report for period", which creates an immutable snapshot (AMB-10). Findings attach to it. | Q-19 |
| MIS-05 | **Bulk provisioning.** University-wide deployment implies hundreds of sections per term. Entering them one at a time is impractical. | Medium | P6/P7 | CSV bulk import of courses, sections and instructor assignments, without SIS integration. | Q-34 |
| MIS-06 | **Notifications.** Deadlines, "returned for revision" and "ready for review" have no notification mechanism. | Low | P6 | MVP: in-app task lists. Email: desirable. | Q-35 |
| MIS-07 | **Data retention.** No retention period is stated for evidence, findings, audit logs or deactivated users. | Medium | P4 | Align with the DSU records retention schedule. Accreditation cycles (for example, 6 years for ABET) suggest a minimum of 10 years for evidence and results. | Q-33 |
| MIS-08 | **Deployment, operations and support.** Hosting, availability, RPO/RTO, operational ownership and budget are unstated. | High | P4 | *Partly answered (Q-26):* an existing server in DSU's cloud tenancy. Operational ownership, RPO/RTO and scale remain open (Q-45). *Answered (Q-45, D-062):* the owner operates and supports the system; RPO 4 months; RTO 1 week. | Q-26 |
| MIS-09 | **Co-instructor concurrency.** Two instructors may edit the same section's assessment at the same time. | Low | P6 | Optimistic concurrency with conflict notice. | — |
| MIS-10 | **In-app guidance and training material** for infrequent users. | Low | P6/P9 | Contextual help. The documentation requirement in §7 Phase 8 covers the rest. | — |
| MIS-11 | **Supported browsers and devices.** | Low | P6 | Current versions of the major evergreen browsers. Mobile layouts for read-only views only. | — |
| MIS-12 | **Instructor access to their own course's aggregates.** Can an instructor see course-level results across other sections? | Medium | P6 | Yes, anonymized by section (no instructor names). | Q-36 |
| MIS-13 | **Mapping reuse across terms when Canvas identifiers change.** Canvas course copy creates new assignment IDs. §6.2 requires reusable mapping configurations. | Medium | P2/P6 | "Mapping templates" matched by instrument name and structure, confirmed by the instructor. | — |
| MIS-14 | **Legacy historical data.** Programs have prior years of assessment data, which ABET reviews look back on. | Medium | P7 | Defer. If needed, import as historical summary evidence (CON-05). | Q-32 |
| MIS-15 | **Performance targets.** There are no numeric response-time, volume or concurrency targets. | Medium | P4 | Owner to provide expected scale: programs, sections per term and users. *Answered (Q-45, D-062):* about 20 users and 60 sections per term. | Q-26 |
| MIS-16 | **API consumers.** "Well-documented backend API" is required, but its consumers (the front end only, or external systems?) are unstated. | Low | P4 | The API is internal for the front end, with OpenAPI documentation. There are no external consumers in the MVP. | — |

#### MIS-03 — Assessment plan or expected evidence model (detailed analysis)

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.14.13 | **Question:** Q-12

> **Owner decision (v0.2):** Accepted (Q-12).

**Why it matters.** Several mandatory reports depend on knowing what *should* have been assessed:

- coverage;
- "missing assessment evidence";
- "sections not assessed versus not submitted";
- "PLOs with insufficient coverage".

Without an expected-evidence model, every unassessed mapped CLO looks like a failure. Under a rotating plan, most CLOs are intentionally unassessed in any given term.

| Option | Advantages | Disadvantages |
|---|---|---|
| A. No plan. Coverage = assessed CLOs ÷ all mapped CLOs. | Simplest; no new entity | Misleading under rotation schedules; "missing" warnings become noise |
| B. Minimal expected-evidence designation: per program and term (or cycle), a list of (course, CLO) pairs that are expected to be assessed, plus a per-section "assessment required" flag | Solves the stated distinction at low cost; little workflow | Directors must maintain it each term (this can be copied forward) |
| C. A full assessment-plan module (PLO rotation schedules, methods, responsible faculty, targets, timelines) | Rich; mirrors accreditation self-study plans | Duplicates Watermark's planning functions; contradicts the "do not replace Watermark" scope |

**Recommendation.** Option B. It answers the specification's question with the least scope. Option C should be explicitly out of scope. Requires owner approval because it adds an entity not in the specification.

### 5.3 Unresolved Business Rules

These rules directly change the observation set and therefore the official attainment. Phase 2 will formalize them. Here, each is stated with a recommended default for the owner's direction. All require owner (or delegated academic authority) approval under GOV-04.

| ID | Situation | Why it matters | Recommended default | Priority | Q |
|---|---|---|---|---|---|
| BR-01 | **Missing submissions**, including Canvas "missing submission" policies that auto-assign a grade (often 0) | An auto-assigned zero is indistinguishable from an earned zero in a gradebook CSV, which lowers attainment for non-learning reasons | *Superseded by Q-10 (amended):* an auto-assigned numeric zero counts as a real zero. A missing record without a numeric score is excluded. Precedence rules and a worked example: §13.4 (R-02). | High | Q-10 |
| BR-02 | **Excused** assignments | Excused means not assessed | Exclude; count as "excluded (excused)" | High | Q-10 |
| BR-03 | **Ungraded or pending** submissions | Incomplete grading inflates or deflates the results | Exclude, count and warn. Block submission if pending grading exceeds a threshold, or require acknowledgment. | Medium | Q-10 |
| BR-04 | **Multiple attempts** | Canvas may keep the highest, latest or average score | Use the score Canvas records as the official grade (its configured policy), and record that policy in the evidence metadata. Alternative: the first attempt (a better measure of learning, but often not available in exports). | Medium | Q-10 |
| BR-05 | **Extra credit** (raw > max) | Normalized scores above 5 break the 0–5 scale | Cap normalized observations at 5.00 for official evidence. Record the number of capped observations. See METH-05. | High | Q-09 |
| BR-06 | **Negative scores** (penalties) | Normalized scores below 0 | Floor at 0 and record the count. Alternatively, reject with an error. | Medium | Q-09 |
| BR-07 | **Zero, missing or invalid maximum score**, and extra-credit-only components (max = 0) | Division by zero; meaningless normalization | Reject the component as non-assessable, with a clear error. Extra-credit-only components cannot be mapped. | High | Q-09 |
| BR-08 | **Withdrawn, inactive or concluded enrollments, and the Canvas "Test Student"** | Canvas's Student View creates a test student who appears in exports and API results | Always exclude the test student. Exclude withdrawn and inactive enrollments when the source identifies them, and record the count. | High | Q-10 |
| BR-09 | **Late penalties and grade adjustments** (curves, manual overrides) | The recorded score reflects lateness, not achievement | Prefer the score *before* late deductions where the source exposes it (the Canvas API is believed to expose deducted points; verify in Phase 3). Otherwise use the recorded score and flag "late penalties may be included". Curved scores are accepted as recorded. | High | Q-10 |
| BR-10 | **Incomplete grades and post-finalization grade changes** | Scores change after the term closes | Finalized evidence is never altered. A reimport after finalization creates a new evidence version, which is applied only through an authorized reopening (BR-11). | Medium | Q-10 |
| BR-11 | **Who finalizes and who reopens** (the specification asks for a recommendation) | Integrity of official results; shared courses must not need multiple approvals | **Finalize:** a Director with *manage* scope over the course-owning program. **Reopen:** the same Director or an Administrator, with a mandatory reason. Reopening creates a new assessment version and never deletes the prior finalized version. Program-level report finalization (MIS-04): a Director of that program. | High | Q-19 |
| BR-12 | **Overlapping components** (parent/child) | Partial double-measurement | *Resolved by the owner's exclusive selection rule (Q-05, Q-06):* see §13.2 (R-01). | Critical | Q-06 |
| BR-13 | **Minimum N for reporting** | Disclosure risk | See CON-01: suppression below *k*, with *k* to be approved. | Critical | Q-02 |
| BR-14 | **Revision of a shared course's CLOs by the owning program** | Other programs' CLO→PLO mappings reference the old CLO version. Silently carrying them forward could misrepresent their mapping, and silently dropping them loses coverage. | When a CLO is *revised*, existing mappings in *other* programs are carried forward but flagged "needs confirmation" for those programs' Directors. Official calculations for terms after the revision exclude unconfirmed mappings until they are confirmed. Corrections carry forward without flags. | High | Q-21 |
| BR-15 | **Combined Canvas shells and cross-listed courses** | Evidence identity requires a section. Cross-listed courses have different CLOs. | Split by section during transient processing when the source provides section membership. Otherwise attribute to a declared section group of the *same course*. Cross-listed *different* courses (for example, an undergraduate course and its graduate counterpart) must be split; if they cannot be, the import is rejected with guidance. | High | Q-04 |
| BR-16 | **Graded surveys and participation-based scores** | The score measures completion, not achievement | Classify as indirect evidence (MIS-02). Exclude from official attainment by default. | Medium | Q-11 |
| BR-17 | **Course grades and assignment-group totals as evidence** | Totals mix all outcomes plus non-learning factors | Disallow mapping of course totals and assignment-group totals. Warn when an "instrument" is an aggregate column. | Medium | Q-10 |
| BR-18 | **Evidence attributed to a term whose section is later deleted or merged** | Referential integrity | Sections with evidence cannot be deleted, only deactivated (§5.2.1). | Low | — |

---

### 5.4 Assessment Methodology Concerns

The proposed default methodology (§5.14) is mathematically consistent. Observation-weighted pooling is the only aggregation under which a single pooled distribution's mean equals the official attainment at *every* level, and it composes correctly through ΣT/ΣN. That is a genuine strength.

The concerns below are about the *inputs* to that aggregation (which observations, at which granularity, on which scale) and about its *interpretation*. They are not about the arithmetic itself.

All numerical claims below were computed independently (Section 9). No change to the default methodology is proposed without approval.

#### METH-01 — Mapping granularity is an implicit, instructor-controlled weight

- **Priority:** Critical | **Resolve in:** P2 | **Spec:** §5.12, §5.14.10, §5.14.11 | **Question:** Q-05

> **Owner decision (v0.2):** The recommendation (Options B and D) was **rejected** (Q-05). The owner adopted an exclusive rule: for each instrument, the instructor maps *either* the total score *or* individual questions/criteria, never both. That rule removes overlap but **not** the weighting effect shown below. The example is retained as a documented consequence. Disclosure is through the contribution analysis required by spec §5.14.12. See §13.2 (R-01).

**Worked example.** PLO 1 receives evidence from two CLOs in different courses. Each course has 30 students.

- CLO A is assessed by a 10-question exam. Mean normalized score: 4.50 on every question.
- CLO B is assessed by a capstone, one overall score. Mean: 2.00.

| Instructor's mapping choice for the exam | Exam observations | Capstone observations | Official PLO attainment |
|---|---:|---:|---:|
| Map each of the 10 questions | 300 | 30 | (300×4.50 + 30×2.00)/330 = **4.27** |
| Map the exam's overall score | 30 | 30 | (30×4.50 + 30×2.00)/60 = **3.25** |

The underlying student performance is identical. Only a mapping decision differs, and it moves the official PLO by more than one point on a five-point scale. In practice it can also move the result across a target threshold. §5.14.10 recognizes the general concern, but the specification does not note that this weight is *chosen per instructor*.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Accept and disclose (default methodology unchanged). Make granularity highly visible: observations per instrument and component, warnings, and the equal-weighted diagnostic. | No methodology change; full consistency with pooled distributions | The official number stays sensitive to unconstrained instructor choices; depends on Directors reading the diagnostics |
| B. Accept, disclose, and add **mapping guidance and validation rules**. For example: warn when one instrument contributes more than X% of a CLO's observations, or when one CLO uses components at different granularities. Optionally, a program-level policy setting the preferred granularity. | No methodology change; reduces arbitrary variation; consistent with §5.14.12 | Rules need tuning; guidance is advisory |
| C. Change the official methodology to an **instrument-balanced** pooled distribution (each instrument's observations reweighted to equal total weight within a CLO) | Removes the granularity effect | Replaces an approved principle; the weighted distribution is harder to explain; out of scope without approval |
| D. Add an **equal-weighted-instrument diagnostic** alongside the existing equal-weighted CLO diagnostic | Directly exposes granularity effects; small effort | One more statistic to explain; scope addition needing approval |

**Recommendation.** Option B now. Option D proposed for approval, because the existing CLO-level diagnostic does *not* detect granularity effects *within* a CLO. The specification's own §5.14.10 example sits within a single PLO, but the same distortion occurs within one CLO. Option C is not recommended.

#### METH-02 — Overlapping components must be evaluated per outcome being calculated

- **Priority:** Critical | **Resolve in:** P2 | **Spec:** §5.12, §5.14.4–§5.14.9 | **Question:** Q-06

> **Owner decision (v0.2):** The recommendation was **rejected** (Q-06). The exclusive selection rule (R-01) means that no instrument contributes both a total and its items, so within-instrument overlap cannot arise at any level. No general parent/child component hierarchy is required. The analysis below is retained for the record only.

**Issue.** The specification treats overlap as a mapping-time warning ("warn instructors when their mappings could introduce unintended weighting"). Overlap actually arises at *each aggregation level*:

- Same CLO: Exam Overall → CLO 1 and Exam Q5 → CLO 1. The instructor can see this at mapping time.
- Different CLOs, same PLO: Exam Overall → CLO 1 → PLO 1 and Exam Q5 → CLO 2 → PLO 1. This is invisible at mapping time. Whether it occurs depends on *each program's* CLO→PLO mappings, which the instructor does not control and which may change later.
- Different PLOs, same accreditation outcome: the same overlap arises one level up.

Overlap is also detectable only when parent/child relationships are known. Gradebook CSV imports will generally not carry question-level structure. Manually entered components need user-declared relationships.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Prohibit mapping a component and any ancestor or descendant within the same instrument to *any* CLOs | Overlap is impossible at every level; simple engine | Blocks legitimate practice (overall exam → general CLO; specific question → specialized CLO) |
| B. Prohibit same-CLO overlap (hard validation error). Permit cross-CLO overlap. At each higher-level calculation, include both but **detect, quantify and disclose** the overlap ("N observations in this PLO are partially re-measured by…"). | Respects legitimate practice; transparent; deterministic | The official number still contains partial double-measurement when it occurs |
| C. Option B, but at higher levels the engine **resolves** overlap by a fixed precedence (for example, keep the descendant and drop the ancestor's share) | Removes double-measurement | The ancestor's "share" cannot be computed from frequency distributions without student linkage; dropping the whole ancestor discards non-overlapping content; complex to explain |
| D. Option B, plus require a **Director justification** for each program in which the overlap reaches the same PLO, or exclude the overlapping descendant from that PLO calculation until it is justified | Puts program-level judgment with the program | Adds a review task; the outcome depends on Director action |

**Recommendation.** Option B as the default rule set. Option D's justification step is offered for owner consideration. Option C is not recommended, because it requires information the privacy model deliberately discards. The engine must evaluate overlap in the context of each calculation, and the property tests in §7 Phase 8 must include overlap cases per level.

#### METH-03 — Grouped components: summed versus pooled semantics

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.12 | **Question:** Q-07

> **Owner decision (v0.2):** Accepted (Q-07). Grouping is excluded from the MVP.

**Worked example.** Q1 is worth 2 points and every student scores 2 (normalized 5.00). Q2 is worth 8 points and the mean raw score is 4 (normalized 2.50). Thirty students.

| Interpretation | Observations | Attainment |
|---|---:|---:|
| **Summed group** (per student: (q1+q2)/10 × 5) | 30 | (2+4)/10 × 5 = **3.00** |
| **Pooled items** (each question is a separate observation) | 60 | (30×5.00 + 30×2.50)/60 = **3.75** |

The summed group weights questions by points. The pooled items weight them by count. The observation count also differs by a factor of two, which affects higher-level weighting (METH-01). The summed group requires per-student linkage across questions, which is allowed only transiently. It is impossible when the source provides only per-question distributions (for example, a quiz item-analysis report).

**Recommendation.**

- Define "group" as the **summed** interpretation, consistent with the specification's "group score and maximum possible score."
- Permit it only when the source file supplies per-student rows within a single import, so that linkage is transient.
- When per-student data is unavailable, do not offer grouping. Offer "map several questions to the CLO" instead, which is the pooled interpretation, labelled as such.
- The MVP may omit grouping entirely (SIMP-06).

#### METH-04 — The normalization formula assumes a zero-based ratio scale

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.14.2 | **Question:** Q-08

> **Owner decision (v0.2):** Accepted (Q-08). The recommendation left a choice between (b) and (c). Option (b), min–max, is assumed, pending confirmation (Q-41). **v0.3:** option (b) confirmed (D-058).

**Issue.** Raw / max × 5 maps 0 to 0. Many rubrics use levels 1–4 (or 1–5) with no zero level. A student at the lowest level "Beginning" (1 of 4) normalizes to **1.25**. A student at "Proficient" (3 of 4) normalizes to 3.75. The floor is therefore inflated. Rubric levels are also ordinal: the distance from 1 to 2 is not necessarily equal to the distance from 3 to 4. Pass/fail, complete/incomplete and letter-grade columns have no numeric definition at all.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Raw / max × 5 for everything (the specification as written) | Simple; consistent | Inflates nonzero-minimum scales; non-numeric data cannot be used |
| B. Min–max: (raw − min)/(max − min) × 5, with *min* recorded per component | Correct floor for rubric scales | Requires recording the minimum possible score; changes the approved formula for those scales |
| C. Option A as the default, plus an explicit, approved **level-to-score conversion table** per rubric (for example, 1→0, 2→1.67, 3→3.33, 4→5) | Makes the decision explicit and auditable | Extra configuration per rubric; must be governed to avoid arbitrary choices |

**Recommendation.** Keep Option A as the default for point-based scores. For rubrics with a nonzero minimum level, the owner must choose between B and C. This is a methodology change and requires approval. Non-numeric grading types are not accepted as evidence unless an approved conversion exists.

#### METH-05 — Extra credit, capping and pooled-distribution consistency

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.14.2 | **Question:** Q-09

> **Owner decision (v0.2):** Accepted (Q-09).

If normalized scores above 5 are retained, the scale is no longer 0–5 and thresholds and categories become ill-defined. If they are capped, the mean is lowered relative to raw performance. Agreement between the official result and the pooled distribution holds under either rule, provided the cap is applied to observations *before* both pooling and summation. It must never be applied to an aggregate.

**Recommendation.**

- Cap each normalized observation at 5.00.
- Store raw scores uncapped, which preserves reproducibility under a different future rule.
- Count and report capped observations.
- The cap is part of the methodology version.

#### METH-06 — Exact arithmetic is required for thresholds and for agreement between the pooled mean and official attainment

- **Priority:** High | **Resolve in:** P2 (requirement), P4/P5 (implementation) | **Spec:** §5.14.15, §5.15.2

> **Owner decision (v0.2):** Accepted (Q-40).

**Evidence.** In IEEE-754 double precision, `0.44 / 0.55 * 5` evaluates to `3.9999999999999996`. The exact value is 4.00. With a threshold of "≥ 4.00", this observation would be misclassified, and threshold percentages would silently be wrong. Similar cases exist for many score/maximum pairs with fractional points. The search in Section 9 found 172 such pairs with ≤2-decimal values and maxima up to 20.

**Recommendation (requirement level).**

- Store raw scores and maximum scores as exact decimals.
- Compute normalized values and sums with exact rational (or sufficiently scaled fixed-decimal) arithmetic.
- Compare thresholds exactly.
- Convert to floating point only for display and for inherently irrational statistics such as the standard deviation.
- The SRS should state this as a testable requirement.

#### METH-07 — Observations are repeated measures and must not be presented as independent samples

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.15.4

The specification already handles this well. The requirement-level additions are:

- Label the standard deviation and quartiles as describing *observations*.
- Do not show confidence intervals or significance tests in the MVP.
- Use the wording "*n* observations from *s* section(s)" and never "*n* students".
- Where an instrument's enrollment count is known per section, it may be shown as context ("section enrollment"), but it must never be summed across instruments as "students assessed".

#### METH-08 — Aggregating across time with changing structures

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.14.14 | **Question:** Q-15

> **Owner decision (v0.2):** Accepted (Q-15).

Covered by AMB-03 and AMB-04. The methodology specification must include a worked example in which a CLO→PLO mapping changes mid-cycle and a PLO is revised with a "comparable" designation. §7 Phase 2 already requires example 10.

#### METH-09 — Interpretation and threshold for the equal-weighted CLO diagnostic

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.11 | **Question:** Q-22

> **Owner decision (v0.2):** Accepted (Q-22).

The diagnostic gives a CLO with N = 3 the same weight as a CLO with N = 300. A large gap between the official result and the diagnostic can therefore come from a single noisy small-N CLO, not from disproportion.

**Recommendation.**

- Report the diagnostic together with per-CLO N and "*n* of *m* CLOs assessed".
- Make the difference threshold configurable, with an Administrator default and a program override. The specification asks whether this would be useful. It would, because it drives a dashboard indicator.
- The numeric default (for example, 0.25 or 0.50 points) is an academic policy choice for the owner.
- Phase 2 will show the threshold's behaviour on synthetic cases.

#### METH-10 — Disproportionate contribution warnings need defined groupings and defaults

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.12 | **Question:** Q-22

> **Owner decision (v0.2):** Accepted (Q-22).

**Recommendation.**

- Evaluate the share of distinct observations per **instrument**, per **course** and per **section** for each outcome.
- Warn when any single grouping exceeds a configurable share. Candidate defaults are 50% for an instrument and 60% for a course, both subject to approval.
- Also warn on the "dominance ratio", the largest group's observations divided by the smallest group's, above a configurable value.

These are indicators, not findings (§5.18).

#### METH-11 — Agreement between the pooled distribution and attainment constrains future methodologies

- **Priority:** Low | **Resolve in:** P2 | **Spec:** §4.4, §5.14.11

Under observation weighting, the agreement between official attainment and the pooled distribution's mean is true by construction. It is still worth testing, because it verifies that two independent engine paths agree. Any future *official* alternative methodology (for example, equal CLO weighting) would require a **weighted** pooled distribution to keep this principle. That should be noted now so that the principle is not accidentally violated later.

#### METH-12 — Dichotomous items dominate threshold metrics

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.15.2

A 1-point question normalizes to 0.00 or 5.00 only. Pooled with partial-credit items, it produces a bimodal distribution. Its contribution to "% of observations ≥ 3.00" is simply its proportion correct.

**Recommendation.** Phase 2 should document this behaviour, and reports should show the share of dichotomous observations in each outcome. No methodology change is proposed.

#### METH-13 — Comparability of course-level results across sections that use different instruments

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.5

Pooling sections that used different instruments, of differing difficulty, is mathematically valid but may be interpreted as a like-for-like comparison.

**Recommendation.** Course-level reports display, per section, the instruments and observation counts used. Section comparison charts carry a note when the sections' instrument sets differ.

#### METH-14 — Introduced / Reinforced / Mastered (the specification asks for an evaluation)

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.8 | **Question:** Q-39

> **Owner decision (v0.2):** Accepted (Q-39).

**Evaluation.**

- *Value:* I/R/M levels are widely used in curriculum maps and accreditation self-studies. They let Directors see whether a PLO's evidence comes mainly from introductory courses, where lower attainment is expected, or from mastery-level courses.
- *Cost:* very low. It is one optional attribute on the CLO→PLO mapping and is effective-dated with the mapping.
- *Risk:* the temptation to weight or filter by level, which the specification forbids without an approved methodology.

**Recommendation.** Include it as an optional descriptive attribute ("desirable"). Show it in curriculum maps and allow it as a *report filter or breakdown* only, clearly labelled as diagnostic. A methodology that computes official attainment from mastery-level evidence only would be a future, approval-gated alternative.

#### METH-15 — Group-graded rubric assessments (new in v0.2)

- **Priority:** High | **Resolve in:** P2 | **Spec:** §5.12, §5.14.10 | **Question:** Q-46

> **Owner decision (v0.3):** The recommendation is accepted (Q-46, D-063): option (a), with group-graded instruments flagged and disclosed. Phase 2 analyzes option (b).

**Issue.** The owner reports (Q-29) that rubrics are used mostly on group projects and presentations. When Canvas grades a group assignment as a group, every member receives the group's score. A 4-person team then contributes 4 identical observations from one piece of work. Two distortions follow:

- the work's weight is multiplied by team size;
- the distribution's spread is understated.

**Options.**

| Option | Advantages | Disadvantages |
|---|---|---|
| (a) Count one observation per student, as recorded | Consistent with the current methodology; no group information needed | Replicates group work; not individual evidence |
| (b) Count one observation per group | Each piece of work is counted once | Needs group membership during transient processing (available only from some sources); changes the observation semantics |
| (c) Exclude group-graded instruments from official attainment | Simple | Discards most of the program's rubric evidence |

**Recommendation.** Option (a), with two additions. The instructor declares an instrument "group-graded" (Canvas may also expose this). Contribution analysis then discloses group-graded observations. Phase 2 will analyze option (b) with synthetic cases. This is an owner decision because it is methodology.

---

## 6. Dependencies

### 6.1 Technical Dependencies

The Canvas and Watermark statements below are **hypotheses based on general knowledge of these products**. Under §5.11.1 and §7 Phase 3, none is treated as established until it has been verified against current official documentation and a sandbox.

#### TD-01 — Canvas API authorization requires institutional action

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-28

> **Owner decision (v0.2):** Q-28: DSU may permit **an LTI 1.3 registration only**. There will be no REST API developer key and no personal access tokens. File-based import is the MVP path. Phase 3 must establish what data an LTI 1.3 tool can obtain.

| Mechanism | Institutional requirement (hypothesis) | Advantages | Disadvantages |
|---|---|---|---|
| OAuth 2.0 with a developer key | A Canvas account administrator must create and enable the developer key. Scopes can be restricted. | The proper mechanism; scoped; tokens are refreshable and revocable | Requires DSU Canvas administrator approval |
| Personal access tokens (instructor-generated) | None, unless the institution has restricted user-generated tokens | No administrator involvement | The token carries the instructor's *full* Canvas privileges; storing it is a significant risk (SEC-03); it may violate DSU policy |
| LTI 1.3 tool | Administrator installation (developer key and tool configuration) | Launches from inside Canvas; better user experience | Most institutional effort; more complex |
| File export and upload | None | No institutional dependency; works immediately | More instructor steps; data fidelity depends on the export formats |

**Implication.** The specification's hope of API access "without unrestricted institutional administrative access" is plausible (scoped developer keys are not unrestricted), but *some* administrator action is very likely unavoidable for OAuth or LTI. **File-based import should be the MVP path**, with the API as an enhancement once DSU approves a developer key (SIMP-01).

#### TD-02 — Data availability varies by Canvas artifact (hypotheses for the Phase 3 matrix)

- **Priority:** High | **Resolve in:** P3

| Artifact | Overall scores | Question-level scores | Rubric criterion scores | Likely source |
|---|---|---|---|---|
| Assignment | Gradebook CSV; Submissions API | n/a | Not in gradebook CSV. The Submissions API with rubric assessment data is believed to provide them. | API, or a rubric-specific export (to verify) |
| Classic Quiz | Gradebook CSV; API | The Student Analysis report (CSV, per student, identifiable) is believed to provide them. Item Analysis is aggregated. The Quiz Statistics API is aggregated. | n/a | Student Analysis CSV (sanitize) |
| New Quiz | Gradebook CSV; API | Reports exist. Item-level API access has historically been more limited than for Classic Quizzes. | Possible via rubric | To verify |
| Graded survey | Completion points | Responses may be anonymous | n/a | Indirect evidence (BR-16) |
| QTI / Common Cartridge / course export | **No scores** (definitions only) | Question definitions and point values | Rubric definitions (to verify) | Definitions only |
| Canvas Outcomes / Learning Mastery Gradebook | Per-outcome results | n/a | Rubric alignments | Possible alternative source (TD-04) |

The key implication is that **definitions and performance data come from different files**. §5.11.2 already anticipates this.

#### TD-03 — Classic Quizzes to New Quizzes transition

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-29

> **Owner decision (v0.2):** Q-29: many instructors use New Quizzes. Exams migrated from Blackboard default to Classic Quizzes. Both formats must be supported.

Instructure has announced a migration away from Classic Quizzes, with a timeline that has changed over time. Question-level import built only for Classic Quizzes risks obsolescence. Phase 3 must confirm the current timeline and DSU's quiz engine status, and prioritize the formats accordingly.

#### TD-04 — Canvas Outcomes as an alternative source

- **Priority:** Medium | **Resolve in:** P3 | **Question:** Q-29

> **Owner decision (v0.2):** Q-29: Canvas Outcomes and the Learning Mastery Gradebook are not used now, but program-wide use is planned. An Outcomes import is recorded as a future enhancement (IMP-013).

If DSU instructors already align rubrics or quiz banks to Canvas Outcomes, Canvas can report per-outcome results directly. This could reduce mapping effort. It also raises a design question (Canvas outcomes versus this application's CLOs).

**Recommendation.** Investigate in Phase 3. Do not make it a dependency. §4.5 requires independence from Canvas.

#### TD-05 — Watermark module and capabilities are unknown

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-30

> **Owner decision (v0.2):** Q-30: Watermark-specific packaging is **deferred** until DSU's Watermark modules are known. A general results and findings export is retained in the MVP (§13.7, R-06).

Watermark offers several products, including planning and self-study modules and student learning assessment modules. Some are marketed as collecting rubric-based assessment directly from an LMS. Which modules DSU licenses determines both:

- the export target format;
- whether there is functional overlap with this application.

**Recommendation.** Phase 3 must identify the licensed modules, the import mechanisms (if any) and a DSU Watermark contact. The owner should confirm early that DSU's Watermark deployment does not already provide this application's core functions.

#### Other technical dependencies (TD-06 to TD-08)

| ID | Dependency | Priority | Phase | Note |
|---|---|---|---|---|
| TD-06 | File parsing and generation libraries (XLSX, PDF, ZIP/QTI XML) | Medium | P4 | Choose well-maintained libraries with secure defaults (SEC-04) |
| TD-07 | **Technology stack constraints.** The repository's `.gitignore` anticipates Python/Flask, JavaScript/TypeScript/React and MySQL/SQLite. | Medium | P4 | *Answered (Q-27):* there are no constraints. These are the technologies the owner knows and wishes to oversee. A different stack requires the owner's permission. |
| TD-08 | Institutional SSO protocol (SAML, OIDC/Entra ID, CAS) | Medium | P4 | *Answered (Q-25):* DSU uses WS-Federation (ADFS federated with Entra ID), but a trust relationship may not be permitted. See R-05. |

### 6.2 Institutional Dependencies

| ID | Dependency | Needed for | Priority | Phase | Q |
|---|---|---|---|---|---|
| ID-01 | **DSU IT / Canvas administration:** a sandbox course with fabricated students; a developer-key decision; the personal access token policy; SSO registration; hosting | P3 proof of concept; P4 | High | P3 | Q-25, Q-26, Q-28 |
| ID-02 | **FERPA or privacy authority (Registrar and/or General Counsel):** small-N policy (CON-01); classification of anonymous distributions; transient processing approval | Privacy model | Critical | P1–P2 | Q-02 |
| ID-03 | **Office of Institutional Effectiveness / assessment committee:** methodology ratification (GOV-04); default targets; Watermark administration and format | P2; P3 | High | P1–P3 | Q-01, Q-22, Q-30 |
| ID-04 | **Faculty governance or collective-bargaining policy** on the use and visibility of section-level results | Access model (CON-07) | High | P1 | Q-18 |
| ID-05 | **Pilot programs:** which programs and directors; accreditation timelines; willingness to provide synthetic-equivalent structures | MVP scope; UAT | High | P1/P7 | Q-31 |
| ID-06 | **Accessibility office:** WCAG 2.2 AA verification resources | P9 | Medium | P9 | — |
| ID-07 | **Long-term ownership and maintenance:** who operates, patches and supports the system after delivery | Sustainability; technology choice | Medium | P4 | Q-26 |

---

## 7. Security and Privacy Risks

| ID | Risk | Priority | Phase | Requirement-level mitigation |
|---|---|---|---|---|
| SEC-01 | **Small-population re-identification and differencing.** With few students, distributions reveal individual scores. Subtracting known sections from program totals can isolate small sections. | Critical | P1/P2 | CON-01 controls: configurable *k* suppression for non-owners, small-population flags, and access restriction to section-level detail. Document residual differencing risk. |
| SEC-02 | **Leakage through transient processing.** Identifiable data can persist outside the database. Examples: reverse-proxy request-body temp files (some web servers buffer large uploads to disk); application and access logs; exception trackers that capture request payloads; background job queues; OS swap; browser caches; HTTP client debug logging of Canvas API responses. | High | P4 | Requirement: a privacy-by-design import pipeline. Process uploads synchronously in memory where feasible. Do not put raw rows into job queues. Disable request-body logging and capture for import endpoints. Configure proxies not to spool uploads, or to spool to encrypted, auto-purged storage. Privacy tests that scan logs, temp directories and the database for seeded synthetic identifiers (§7 Phase 8). |
| SEC-03 | **Canvas credential compromise.** A stored personal access token gives full access to the instructor's Canvas account. | High | P3/P4 | Personal access tokens are not permitted at DSU (Q-28) and are never stored. If an LTI 1.3 launch yields tokens, store refresh tokens encrypted with a key outside the database, request minimum scopes, and support revocation. Prefer per-session tokens. |
| SEC-04 | **Malicious uploads.** XML external entity attacks (QTI/IMSCC are XML in ZIP); zip bombs and zip-slip path traversal; oversized files; macro-enabled spreadsheets; CSV formula injection in *exports* (opened in Excel). | High | P4 | Hardened XML parsing (no external entities). Archive limits (size, entry count, compression ratio, path normalization). Type and size validation. Reject macro-enabled formats. Neutralize formula-leading characters in CSV/XLSX exports. |
| SEC-05 | **Student names in free-text findings.** The "no student information in findings" rule cannot be technically guaranteed. | Medium | P6 | User guidance at entry; optional pattern-based warnings; an Administrator correction capability with audit. Accept and document the residual risk. |
| SEC-06 | **Authorization flaws** (insecure direct object references; cross-program writes) in a resource-scoped model | High | P4 | A centralized authorization policy layer used by every API endpoint; deny by default; an automated permission-matrix test suite (§7 Phase 8). |
| SEC-07 | **Audit log integrity and content.** Audit "previous values" could capture pre-sanitization data if logged at the wrong layer. | Medium | P4 | Audit only persisted domain changes after sanitization; append-only audit storage; Administrator read-only access. |
| SEC-08 | **Backups and data at rest.** Given CON-01, the database is sensitive even without identifiers. | Medium | P4 | Encrypt backups and storage; define backup retention (MIS-07); test restores. |
| SEC-09 | **Over-privileged Administrator accounts.** | Medium | P4 | MFA (MIS-01); a small Administrator population; audit of all Administrator data corrections; separation of duties for reopening (BR-11). |
| SEC-10 | **Duplicate-detection fingerprints.** Hashing raw uploaded files (which contain names) creates a stable fingerprint of identifiable content. | Low | P5 | Compute fingerprints only from the sanitized canonical evidence representation. |

---

## 8. Opportunities for Simplification

| ID | Simplification | Benefit | Trade-off | Status |
|---|---|---|---|---|
| SIMP-01 | **File-based import first.** Gradebook CSV, quiz student-analysis CSV and the standardized template in the MVP. Canvas API as a post-MVP enhancement after Phase 3 and DSU approval. | Removes the largest institutional dependency from the critical path; one sanitization pipeline | More instructor steps initially | Proposed (Q-28) |
| SIMP-02 | **Accreditation "adoption" = a PLO with a 1:1 mapping, created from the framework text.** No separate adoption mechanism is needed. The engine produces identical results for a 1:1 mapping. | Removes a special case | None significant | Proposed |
| SIMP-03 | **One aggregation primitive.** Evidence set → (N, T, distribution). Every level differs only in its eligibility query. The specification already suggests this; it is affirmed as a requirement. | Smaller, testable engine; accreditation and multi-term support become cheap | None | Proposed |
| SIMP-04 | **Scoped versioning.** Immutable versions for outcomes, mappings, component definitions, evidence, methodology and targets, plus finalized-result snapshots. Simple change history for organizational units and names. Avoid full bitemporal modelling. | Less database complexity | Organizational history is less queryable | Proposed for P5 |
| SIMP-05 | **Defer.** Watermark API, Excel import (CSV first), JSON export, retrospective analysis, alternative methodologies, advanced dashboards. | Smaller MVP | Later delivery of conveniences | Proposed (see prioritization) |
| SIMP-06 | **Omit grouped components from the MVP** (METH-03). Mapping multiple questions to a CLO (the pooled interpretation) covers most needs. | Avoids transient linkage logic in the MVP | Some instructors want group scores | Proposed (Q-07) |
| SIMP-07 | **Minimal expected-evidence model instead of an assessment-plan module** (MIS-03, Option B) | Answers coverage questions without duplicating Watermark | Less planning functionality | Proposed (Q-12) |
| SIMP-08 | **Derive section matching from the import** (Canvas section names and CRNs in the gradebook CSV) rather than manual selection | Fewer instructor steps | Requires consistent CRN data | Proposed for P6 |
| SIMP-09 | **One person/user record.** Instructors without login access (historical, departed) are user records with login disabled, rather than a separate Instructor entity. | Avoids duplicate person data | None significant | Proposed for P5 |

---

## 9. Verification of Specification Worked Examples

All examples were recomputed independently (Python 3, exact and floating-point arithmetic).

| Spec § | Example | Specification result | Recomputed | Status |
|---|---|---|---|---|
| 5.13.1 | 28-observation question distribution | Total 28 | 28; mean = 112/28 = 4.00 | ✔ (the mean is not stated in the specification; 4.00 is a useful test fixture) |
| 5.14.2 | 8/10, 15/20, 85/100, 3/4 | 4.00, 3.75, 4.25, 3.75 | Same | ✔ |
| 5.14.4 | Section CLO from 3 components | 3.88 | 330/85 = 3.8824 | ✔ |
| 5.14.5 | Two sections, 20 and 40 observations | 3.33 | 200/60 = 3.3333 | ✔ |
| 5.14.6 | PLO from 3 CLOs | 4.00 | 800/200 = 4.0000 | ✔ |
| 5.14.10 | Exam versus capstone | 4.38; 95.2% / 4.8% | 2760/630 = 4.3810; 95.24% / 4.76% | ✔ |
| 5.14.11 | Equal-weighted diagnostic | 3.58; difference ≈ 0.42 | 10.75/3 = 3.5833; 0.4167 | ✔ |

**New examples introduced by this review** (also verified):

- METH-01: 4.2727 versus 3.2500.
- METH-03: 3.00 versus 3.75.
- METH-06: `0.44/0.55*5 = 3.9999999999999996` in IEEE-754 double precision. A search over score/maximum pairs with two-decimal values found 172 pairs whose exact normalized value is 3.00, 3.50 or 4.00 but whose floating-point value is strictly below it.

---

## 10. Issue Register

Items marked "Approved" for methodology or academic policy (Q-02, Q-05 – Q-11, Q-14, Q-15, Q-22, Q-39, Q-40) also require OIE ratification under Q-01. See §13.1.

| ID | Title | Priority | Phase | Owner decision | Q | Resolution (v0.2) |
|---|---|---|---|---|---|---|
| GOV-01 | Phase numbering mismatch | Low | P1 | Yes | Q-37 | Approved (Q-37) |
| GOV-02 | §8 deliverables versus phase boundary | Medium | P1 | Yes | Q-37 | Approved (Q-37) |
| GOV-03 | Proof-of-concept data versus synthetic-data rule | High | P3 | Yes | Q-28 | Approved (Q-28); sandbox request outstanding |
| GOV-04 | Methodology approval authority | High | P1 | Yes | Q-01 | Approved (Q-01); OIE ratifies |
| CON-01 | Small-N versus no student-linked records | Critical | P1/P2 | Yes | Q-02 | Approved (Q-02); privacy determination (Q-47, D-064): no retention for sections with fewer than *k* = 5 students (Q-49, D-066); withheld-evidence record (D-067); R-03 approved (D-065); details confirmed (Q-52, D-069) |
| CON-02 | Section-only evidence versus program-level evidence | High | P1 | Yes | Q-03, Q-04 | Approved (Q-03, Q-04) |
| CON-03 | Implicit instructor weighting | Critical | P2 | Yes | Q-05 | Recommendation rejected; owner rule R-01 |
| CON-04 | Director cannot edit versus unavailable instructor | Medium | P2/P6 | Yes | Q-20 | Approved (Q-20) |
| CON-05 | Workload versus exact distributions | Medium | P2 | Yes | Q-23 | Approved (Q-23) |
| CON-06 | Client-side sanitization versus validation and API | Medium | P3/P4 | Yes | Q-24 | Approved (Q-24) |
| CON-07 | Cross-program visibility of instructor results | High | P1 | Yes | Q-18 | Approved (Q-18) |
| CON-08 | MVP omits accreditation and multi-term | Medium | P1/P7 | Yes | Q-31 | Resolved (Q-31, Q-43); R-07 approved (D-060) |
| CON-09 | Term ordering | Low | P2/P5 | No | — | Superseded by Q-13; R-04 approved (D-065) |
| AMB-01 | Period, cycle and year undefined | High | P1 | Yes | Q-13 | Resolved (Q-13); R-04 approved (D-065) |
| AMB-02 | Official evidence eligibility | Critical | P2 | Yes | Q-14 | Approved (Q-14) |
| AMB-03 | Version comparability | High | P2 | Yes | Q-15 | Approved (Q-15) |
| AMB-04 | Mapping version in multi-term | High | P2 | Yes | Q-15 | Approved (Q-15); R-04 |
| AMB-05 | Equal-weighted diagnostic details | Medium | P2 | Yes | Q-22 | Approved (Q-22) |
| AMB-06 | Unit of assessment workflow | Medium | P2/P6 | Yes | Q-04 | Approved (Q-04) |
| AMB-07 | Director scope and read-only stakeholders | High | P1 | Yes | Q-17 | Approved (Q-17) |
| AMB-08 | Target ownership and precedence | Medium | P2 | Yes | Q-22 | Approved (Q-22) |
| AMB-09 | Instrument distribution selection rule | Low | P2 | No | — | Open (P2) |
| AMB-10 | Reproduce: retrieve versus recompute | High | P4 | Yes | Q-38 | Approved (Q-38) |
| AMB-11 | Cross-program frameworks | High | P1 | Yes | Q-16 | Approved (Q-16) |
| AMB-12 | Statistical conventions | Medium | P2 | Confirm | Q-40 | Approved (Q-40) |
| AMB-13 | Numerical tolerance | Medium | P2 | Confirm | Q-40 | Approved (Q-40) |
| AMB-14 | Reimport classification | Medium | P2/P6 | No | — | Open (P2/P6) |
| MIS-01 | Authentication method | High | P3/P4 | Yes | Q-25 | Resolved (Q-25); R-05 approved (D-065) |
| MIS-02 | Direct versus indirect evidence | High | P1/P2 | Yes | Q-11 | Approved (Q-11) |
| MIS-03 | Expected-evidence model | High | P1 | Yes | Q-12 | Approved (Q-12) |
| MIS-04 | Program report finalization | High | P2/P4 | Yes | Q-19 | Approved (Q-19) |
| MIS-05 | Bulk provisioning | Medium | P6/P7 | Yes | Q-34 | Resolved (Q-34, Q-44): bulk import in the MVP (D-061) |
| MIS-06 | Notifications | Low | P6 | Yes | Q-35 | Approved (Q-35) |
| MIS-07 | Data retention | Medium | P4 | Yes | Q-33 | Approved (Q-33); DSU schedule check outstanding |
| MIS-08 | Deployment and operations | High | P4 | Yes | Q-26 | Resolved (Q-26, Q-45; D-043, D-062) |
| MIS-09 | Co-instructor concurrency | Low | P6 | No | — | Open (P6) |
| MIS-10 | In-app guidance | Low | P6/P9 | No | — | Open (P6/P9) |
| MIS-11 | Browser support | Low | P6 | No | — | Open (P6) |
| MIS-12 | Instructor course aggregates | Medium | P6 | Yes | Q-36 | Approved (Q-36) |
| MIS-13 | Mapping reuse across terms | Medium | P2/P6 | No | — | Open (P2/P6) |
| MIS-14 | Legacy data | Medium | P7 | Yes | Q-32 | Approved (Q-32) |
| MIS-15 | Performance targets | Medium | P4 | Yes | Q-26 | Resolved for sizing (Q-45, D-062): about 20 users, 60 sections per term; numeric response-time targets set in P4 |
| MIS-16 | API consumers | Low | P4 | No | — | Open (P4) |
| BR-01 – BR-10, BR-17 | Exceptional data rules | High/Medium | P2 | Yes | Q-09, Q-10 | Resolved (Q-09, Q-10, Q-42); R-02 approved (D-059) |
| BR-11 | Finalize and reopen authority | High | P1 | Yes | Q-19 | Approved (Q-19) |
| BR-12 | Overlap rules | Critical | P2 | Yes | Q-06 | Resolved by owner rule R-01 |
| BR-13 | Minimum N | Critical | P1/P2 | Yes | Q-02 | Approved (Q-02); privacy determination outstanding |
| BR-14 | Shared CLO revision impact | High | P2 | Yes | Q-21 | Approved (Q-21) |
| BR-15 | Combined shells and cross-listing | High | P1/P2 | Yes | Q-04 | Approved (Q-04) |
| BR-16 | Graded surveys | Medium | P2 | Yes | Q-11 | Approved (Q-11) |
| BR-18 | Deleting sections with evidence | Low | P5 | No | — | Open (P5) |
| METH-01 | Granularity as implicit weight | Critical | P2 | Yes | Q-05 | Recommendation rejected; consequence documented (R-01) |
| METH-02 | Overlap per outcome | Critical | P2 | Yes | Q-06 | Recommendation rejected; prevented by R-01 |
| METH-03 | Grouped components | High | P2 | Yes | Q-07 | Approved (Q-07) |
| METH-04 | Nonzero-minimum scales | High | P2 | Yes | Q-08 | Resolved (Q-08, Q-41): option (b) min–max (D-058) |
| METH-05 | Extra-credit capping | High | P2 | Yes | Q-09 | Approved (Q-09) |
| METH-06 | Exact arithmetic | High | P2 | Confirm | — | Approved (Q-40) |
| METH-07 | Repeated measures | Medium | P2 | No | — | Open (P2) |
| METH-08 | Cross-time structure changes | High | P2 | Yes | Q-15 | Approved (Q-15) |
| METH-09 | Diagnostic threshold | Medium | P2 | Yes | Q-22 | Approved (Q-22) |
| METH-10 | Contribution warnings | Medium | P2 | Yes | Q-22 | Approved (Q-22) |
| METH-11 | Constraint on future methodologies | Low | P2 | No | — | Open (P2) |
| METH-12 | Dichotomous items | Medium | P2 | No | — | Open (P2) |
| METH-13 | Cross-section comparability | Medium | P2 | No | — | Open (P2) |
| METH-14 | Introduced / Reinforced / Mastered | Medium | P2 | Yes | Q-39 | Approved (Q-39) |
| METH-15 | Group-graded rubric assessments | High | P2 | Yes | Q-46 | Resolved (Q-46, D-063) |
| TD-01 – TD-08 | Technical dependencies | High/Medium | P3/P4 | Partly | Q-25, Q-27 – Q-30 | Q-25, Q-27 – Q-30 answered; P3 verification outstanding |
| ID-01 – ID-07 | Institutional dependencies | Critical–Medium | P1–P9 | Yes | various | Partly resolved; see §13.1 |
| SEC-01 – SEC-10 | Security and privacy | Critical–Low | P1–P6 | Partly | Q-02 | SEC-01 per R-03; SEC-03 per Q-28; others open (P4) |

---

## 11. Items Deliberately Not Addressed in This Phase

- The conceptual domain model, ER diagrams and schema: P4/P5.
- The technology stack recommendation: P4 (constraints requested in Q-27).
- The formal methodology specification with all 12 worked examples: P2.
- The verified Canvas capability matrix and Watermark investigation: P3.
- Wireframes and workflows: P6.
- User stories and acceptance criteria: to be written in the SRS after the open questions are resolved. The preliminary requirement identifiers are in `REQUIREMENTS_PRIORITIZATION.md`.

## 12. Readiness for Independent Review

This document, together with `OPEN_QUESTIONS.md`, `REQUIREMENTS_PRIORITIZATION.md`, `docs/PROJECT_STATUS.md`, `docs/DECISION_LOG.md` and `docs/GLOSSARY.md`, is ready for independent review by Codex under `prompts/INITIAL_REVIEW_TASK.md`.

Reviewers should pay particular attention to:

- CON-01;
- METH-01 to METH-06;
- AMB-02;
- the business-rule defaults in Section 5.3.

The Canvas and Watermark statements in Section 6.1 are explicitly unverified hypotheses.

---

## 13. Resolution After Owner Decisions (v0.2)

### 13.1 Status of Owner Answers and Institutional Determinations

The owner answered all of Q-01 – Q-40. They are recorded as decisions D-018 – D-057 in `docs/DECISION_LOG.md`.

Some answers still need institutional action before the affected requirements can be considered final:

| Pending item | Applies to | Owner of action |
|---|---|---|
| OIE ratification of methodology and academic policy decisions (per Q-01) | Q-02, Q-05 – Q-11, Q-14, Q-15, Q-22, Q-39, Q-40 | Owner → OIE |
| DSU privacy authority determination on storing small-population distributions | Q-02 (R-03) | **Received (Q-47, D-064)** from the Office of Assessment (D-068): no retention for sections with fewer than 5 students (D-066). Details confirmed (Q-52, D-069). |
| Faculty-evaluation policy check for the visibility of section-level results | Q-18 | Owner → Academic Affairs |
| Canvas sandbox with fabricated students; confirmation of the LTI 1.3 registration | Q-28 | Owner → DSU IT / Canvas administration |
| Retention periods confirmed against the DSU records schedule | Q-33 | Owner → Records management |

The owner's answers stand as the project's direction. The items above do not reopen them.

The rules R-01 – R-07 below are the development agent's operational definitions for applying the answers. **v0.3:** all seven are approved (Q-42, Q-43, Q-48; D-059, D-060, D-065). R-03 is approved subject to the privacy determination, which replaces its storage rule (§13.3.1). Wording such as "proposed" in §13.2 – §13.8 is retained as originally written.

### 13.2 R-01 — Exclusive Instrument Selection Mode (Q-05, Q-06)

**Owner rule.** For an assessment instrument, the instructor maps either the total score or the individual questions or criteria to CLOs, but not both.

**Proposed operational definition.**

1. **Component level.** Every component is classified as *total-level* or *item-level*:
   - *Total-level*: the instrument's overall score; for a rubric-scored assignment, the assignment score or the rubric total.
   - *Item-level*: a question, or a rubric criterion.

   No general parent/child component hierarchy is modelled (owner, Q-06). This amends spec §5.10, "relationships to other components."
2. **Selection mode.** Each instrument in a section has a mapping mode, either *Total* or *Items*. It is set when the instrument's first mapping is created.
   - **Total mode:** exactly one total-level component may be mapped, to one or more CLOs. Where an assignment score and a rubric total both exist, the instructor chooses one of them.
   - **Items mode:** any subset of item-level components may be mapped, each to one or more CLOs. Unmapped items contribute nothing. The total cannot be mapped.
3. **Validation.**
   - A mapping that violates the instrument's mode is rejected, with an explanation naming the current mode.
   - Changing mode requires an explicit confirmation that removes the instrument's existing mappings. This is audited.
   - A mode change is permitted only while the assessment is a draft or has been returned for revision.
   - Reused mapping templates are validated against the same rule before they are applied.
4. **Grouped components** (post-MVP, Q-07). A group is item-level. A group and any of its member items cannot both be mapped.
5. **Deduplication is unchanged.** An item mapped to several CLOs that reach the same outcome is counted once in that outcome (D-003).
6. **Limitation.** Overlap *between different instruments* (for example, a quiz question reused on a final exam) is not detectable and is documented as a limitation.

**Documented consequence (retained from METH-01).** The two permitted modes are not equivalent. This example has 30 exam takers and a capstone with 30 observations at a mean of 2.00.

| Exam mapping mode | Exam observations | Exam share | Capstone share | PLO attainment |
|---|---:|---:|---:|---:|
| Items (10 questions, mean 4.50) | 300 | 90.9% | 9.1% | 4.27 |
| Total (mean 4.50) | 30 | 50.0% | 50.0% | 3.25 |

**Disclosure.** For each outcome, contribution analysis (spec §5.14.12; CAL-022, CAL-027) reports each instrument's:

- mode;
- number of mapped items;
- observations;
- share of the outcome's distinct observations.

The approved instrument-share warning (50%, Q-22) flags the first row above.

**Acceptance criteria.**

- (a) Mapping a total-level component of an instrument in Items mode, or the reverse, is rejected.
- (b) An item mapped to CLO 1 and CLO 2, both of which map to PLO 1, contributes its N once to PLO 1.
- (c) The example above reproduces 4.2727 and 3.2500, with shares of 300/330 and 30/60.

### 13.3 R-03 — Small-Population Controls (Q-02, Q-18)

**Proposed specification amendment (SA-01, recorded in the decision log).** Add to spec §4.1:

> "Exception: score-frequency distributions are retained for all evidence datasets, including those with very few observations, which may in substance describe identifiable individuals. Such data is protected as sensitive through access restriction, display suppression, and encryption at rest, as defined in the approved small-population policy."

The amendment is effective only after the owner approves the wording and DSU's privacy authority completes its determination.

> **v0.3: SA-01 is withdrawn.** The privacy determination (D-064) does not permit retaining small-population data. SA-02 (§13.3.1) replaces it.

**Proposed rules.**

1. ***k* = 5.** The value is configurable by the Administrator. Changes are audited and versioned with the reporting policy.
2. **Full-detail viewers:**
   - the section's instructors, for their own sections;
   - Directors with *manage* scope over the course-owning program;
   - Administrators.

   They see all values, with a "small population" badge where N < *k*.
3. **Restricted viewers:** all other users (cross-program Directors and read-only stakeholders).
   - Their minimum reporting unit is **course × term** (Q-18).
   - For a unit with N < *k*, they see "Suppressed (fewer than 5 observations)", with no mean, distribution, statistics or exact N.
4. **Complementary suppression (differencing).** When a restricted viewer sees an aggregate whose disjoint constituent units include suppressed units, the combined N of the suppressed units must be 0 or ≥ *k*. Otherwise, further constituents are suppressed in increasing order of N. If that is not possible, the aggregate itself is suppressed.

   "Constituent units" include **term units within a multi-term aggregate**. This prevents recovering Spring by subtracting Fall from Fall+Spring.
5. **Exports** apply the requesting user's visibility. Exports made by full-detail viewers that contain small-population units are labelled "Contains small-population detail — restricted distribution."
6. **Storage.** All evidence is retained. The database and backups are encrypted at rest. Access to evidence is logged.
7. **Residual risks (documented).**
   - Full-detail viewers can see small-N values.
   - Differencing across *overlapping* outcomes (two PLOs that share some evidence) is not fully prevented.
   - Both risks are accepted subject to the privacy authority's determination.

**Synthetic example.** CSC 499-01 is an independent study with one student, who scores 7/10 (normalized 3.50). PLO 2 for the term draws on these course contributions:

| Course × term | N | Mean | Full-detail viewer | Restricted viewer |
|---|---:|---:|---|---|
| CSC 201 | 40 | 4.00 | 4.00 (N 40) | 4.00 (N 40) |
| CSC 310 | 12 | 3.00 | 3.00 (N 12) | Suppressed (complementary) |
| CSC 499 | 1 | 3.50 | 3.50 (N 1, small-population badge) | Suppressed (< 5) |
| **PLO 2 total** | 53 | 3.76 | 3.76 | 3.76 (N 53); suppressed units combined N = 13 |

The restricted viewer can derive only the combined mean of CSC 310 and CSC 499, which is 39.5/13 = 3.04 over 13 observations.

**Acceptance criteria.** The synthetic one-student and small-section cases above produce exactly these displays and exports for each viewer class.

> **v0.3:** this example no longer applies. Under the privacy determination, the CSC 499 dataset (N = 1) is never stored. See the revised example in §13.3.1.

#### 13.3.1 Applying the Privacy Determination (v0.4; PD-032 as amended)

**Determination (Q-47, D-064).** The Office of Assessment (Q-51, D-068) determined that **no data is retained when *k* < 5**. It takes precedence over R-03 rule 6 and over D-019's "store all evidence" clause. R-03 rules 1 – 5 remain in force.

**Owner answers (v0.4).**

- **Q-49 (D-066):** *k* counts **students**, not observations. "If there are 10 students in the class but only 4 observations, then the observations should be included." This replaces v0.3's proposal to apply *k* to each evidence dataset's observation count.
- **Q-50 (D-067):** keep a record of withheld evidence.

**Application.** The owner approved the items below as written (Q-52, D-069).

> **v0.6:** items 1 (how the student count is established and whether it is stored), 2 (raising *k*) and 4 (corrections) are **superseded** by the approved rules in §13.3.2 (D-070 – D-073). Read §13.3.1 together with §13.3.2.
>
> **v0.9 (REV-004-01):** the superseded wording is now struck through, and the approved rule is stated inline, so that it cannot be carried into the SRS or tests.

1. **Unit.** *k* applies to the **section**: the number of students in the section, or in the section group for a combined shell (D-021).
   - "students" means the students in the imported data, excluding the Canvas Test Student and students identified as withdrawn. *For anonymous imports, the count is the importer's audited declaration of eligible students (D-072, D-073).*
   - If the section has 5 or more students, all of its evidence datasets are retained, including those with fewer than 5 valid observations.
   - If the section has fewer than 5 students, none of its evidence is retained.
   - The student count is computed in memory during import. ~~It is stored only as the fact that the section meets *k*, not as a number.~~ **Approved (D-071):** the student count of each retained section (always ≥ 5) is stored.
2. **Threshold**. ~~*k* cannot be set below 5. The Administrator may raise it. Raising it does not delete retained data. It suppresses display of retained data from sections below the new value, using R-03 rules 2 – 5.~~ **Approved (D-071):** *k* is fixed at 5, with no Administrator setting. A change requires a new determination and an owner-approved, audited migration (§13.3.2 part B).
3. **Processing**. The data of a section below *k* is processed only in memory during import. It is never written to the database, application logs, backups, temporary files, exports or error reports. The import preview tells the user that the section's evidence will be withheld and why, without showing scores.
4. **Corrections**. ~~A corrected import that brings a section below *k* withdraws its evidence from current calculations. Earlier versions, which met *k*, stay in the version history. Finalized snapshots are unaffected.~~ **Approved (D-070):**
   - an accepted correction that establishes fewer than *k* students **purges all evidence versions** of the section and the statistics derived from them, and adds a withheld record;
   - affected finalized snapshots are reissued without the section, and the originals are deleted;
   - a purge ledger is replayed after any backup restore (§13.3.2 part A).
5. **Record of withheld evidence (Q-50, D-067).** For each withheld import, the system records:
   - the section;
   - the instruments named in the import;
   - the reason, "fewer than *k* students";
   - the date and the importing user (audit).

   It records no student count, observation count or score. Reports state that their results exclude withheld evidence, for example "1 section withheld (fewer than 5 students)". Coverage reports distinguish withheld evidence from evidence never imported.
6. **Display controls**. R-03's display suppression continues to count **observations**. A retained dataset with fewer than 5 valid observations (possible now that *k* counts students) is shown to full-detail viewers with the small-population badge. Restricted viewers see it suppressed, and complementary suppression applies. Unlike in v0.3, these R-03 rules are now active, not just safeguards.
7. **Spec amendment SA-02** (revised; **approved**, Q-52, D-069). Add to spec §4.1:

   > "Small-population rule: when a section, or section group, has fewer than *k* students (*k* ≥ 5, as set by the approved small-population policy), none of its assessment evidence is retained. Its source data is processed only transiently and discarded, and it contributes to no calculation. The application records only that the section's evidence was withheld and why, with no student count, observation count or score. Evidence from sections with *k* or more students is retained in full, including datasets with fewer than *k* observations, which are subject to the display controls of the small-population policy."

**Consequences (documented).**

- **Evidence loss** is smaller than under v0.3. Only sections with fewer than 5 students lose their evidence: independent studies, and small capstone or thesis sections. A program whose sections all have fewer than 5 students has no results.
- **Possible bias.** Small upper-level sections may perform differently from large lower-level ones. Their absence can shift PLO results. The withheld-evidence record makes the gap visible.
- **Disclosure.** A retained dataset can describe fewer than 5 students. For example, 4 of 10 students submitted. Instructors and other full-detail viewers can see it, and R-03 suppresses it for restricted viewers. At N = 5, a distribution in which all scores are equal still reveals each student's score to anyone who knows the roster.

**Revised synthetic example** (PLO 2, one term). CSC 320-01 has 10 students. Only 4 submitted a 10-point assignment and received a numeric score: 10, 5, 5 and 0, normalized to 5.00, 2.50, 2.50 and 0.00. The other 6 were excused.

| Course × term | Students | N | Mean | Retained? | Full-detail viewer | Restricted viewer |
|---|---:|---:|---:|---|---|---|
| CSC 201 | 40 | 40 | 4.00 | Yes | 4.00 (N 40) | 4.00 (N 40) |
| CSC 310 | 12 | 12 | 3.00 | Yes | 3.00 (N 12) | Suppressed (complementary) |
| CSC 320 | 10 | 4 | 2.50 | Yes (10 students ≥ 5) | 2.50 (N 4, small-population badge) | Suppressed (< 5 observations) |
| CSC 499 | 1 | 1 | 3.50 | **No** (1 student < 5) | "Withheld: fewer than 5 students" | "Withheld: fewer than 5 students" |
| **PLO 2 total** | — | 56 | 3.68 | — | 3.68 (N 56); 1 section withheld | 3.68 (N 56); 1 section withheld |

- PLO 2 = (40 × 4.00 + 12 × 3.00 + 10.00) / 56 = 206 / 56 = 3.6786, which rounds to 3.68.
- The restricted viewer can derive only the combined mean of CSC 310 and CSC 320: 46 / 16 = 2.875, over 16 observations.

**Acceptance criteria.**

- (a) Importing the CSC 499 file creates no evidence row, log entry, temporary file or backup content containing its scores or counts. It creates one withheld-evidence record.
- (b) The CSC 320 dataset (10 students, 4 observations) is retained.
- (c) PLO 2 for the term is exactly 206/56.
- (d) The displays match the table for each viewer class.
- (e) ~~A correction that brings a retained section below 5 students withdraws it from current calculations, and its earlier version remains in history.~~ **Replaced (D-070):** a correction that brings a retained section below 5 students purges all its evidence versions and derived statistics. Affected finalized snapshots are reissued without it. No version remains in history (see §13.3.2 part A, criteria (a) – (c)).
- (f) ~~The Administrator cannot set *k* below 5.~~ **Replaced (D-071):** no Administrator setting for *k* exists, and *k* = 5.

#### 13.3.2 Enforceability Gaps Found by REV-002 (v0.5; approved in v0.6, D-070 – D-072)

Review REV-002 found three places where the approved rule (D-064, D-066, D-069) cannot be enforced as written. Each proposal below changes part of D-069. **v0.6:** the owner approved Option A in part A and the proposed rules in parts B and C (Q-53 – Q-55; D-070 – D-072). The Office of Assessment has accepted the backup lag in part A item 4 (D-074).

##### A. Corrections that bring a section below *k* (REV-002-01; PD-033; Q-53)

**Gap.** §13.3.1 item 4 keeps earlier evidence versions and finalized snapshots when a correction brings a section below *k*. The section's scores would then stay stored, although the section is now known to have fewer than 5 students. That contradicts "no data is retained when *k* < 5."

**Rule (Option A; approved, D-070).** When an accepted correction establishes that a section has fewer than *k* students, the section's evidence is **purged**:

1. All evidence versions of the section and every statistic derived only from them are permanently deleted. A withheld-evidence record replaces them, with the reason "fewer than *k* students (correction)".
2. **Before finalization**, nothing else is affected.
3. **After finalization**, a correction already requires reopening (D-036). On re-finalization:
   - each snapshot that contained the section is reissued without it, with the results recomputed and an audited note "amended under the small-population rule";
   - the original snapshot is deleted.

   This is a documented exception to snapshot immutability and reproducibility (D-055).
4. **Backups.** A backup taken before the purge still holds the data until that backup expires. Each purge is written to a non-identifying purge ledger (section ID and date). After any restore, the ledger is replayed so that purged data is not resurrected. The backup retention period becomes the maximum lag. **The Office of Assessment accepted this lag (D-074).**
5. A purge is a destructive database operation. It runs only through this rule, is audited, and needs the owner's approval as a design feature (`CLAUDE.md`).

**Option B (alternative; not adopted).** Purge only when the correction shows the section **never** met *k*, for example when a student counted earlier proves to be the Test Student. Keep earlier versions when the section met *k* at the time and fell below later through a late withdrawal. B preserves more history but requires the importer to state why the count changed. It also relies on the office accepting that "fewer than 5" is judged as of the original import.

**Synthetic example (Option A).** CSC 330-01 is imported with 5 eligible students: one 10-point assignment scored 8, 6, 10, 4 and 7, a mean of 3.50. PLO 2 also draws on CSC 201 (N 40, mean 4.00).

| State | CSC 330 storage | PLO 2 |
|---|---|---|
| After the first import | Version 1 retained (N 5, total 17.5) | (160 + 17.5) / 45 = 3.94 |
| A correction identifies one student as withdrawn: 4 eligible students | **All versions deleted**; withheld record added; purge ledger entry | 160 / 40 = 4.00, with "1 section withheld" |

Acceptance criteria:

- (a) After the correction, no table, cache, export or snapshot holds a CSC 330 distribution, mean or N.
- (b) PLO 2 is exactly 4.00.
- (c) Restoring a backup taken between the two states, then replaying the ledger, leaves no CSC 330 evidence.

##### B. Raising *k* (REV-002-02; PD-034; Q-54)

**Gap.** §13.3.1 item 2 lets the Administrator raise *k* and suppress retained sections below the new value. Item 1 stores only whether a section met *k*, not its student count. A stored "met 5" flag cannot tell a 6-student section from a 12-student one, and the source files have been discarded, so the count cannot be recovered.

**Rule (approved, D-071).**

1. **Fix *k* at 5 in the application.** There is no Administrator setting. Changing *k* is a policy change. It requires a new determination by the Office of Assessment and an owner-approved, audited data migration that applies the new value to existing sections, as either suppression or purge, as the determination directs.
2. **Store the student count of each retained section.** Every such section has 5 or more students. The count is a section attribute, not student-linked information. This makes a future migration possible. It reverses the Q-52(b) detail, which stored only a flag.

**Alternative (not adopted).** Keep an Administrator setting, but apply a raised *k* only to imports made after the change. Existing sections remain as they are. This needs no stored count, but sections of the same size would then be treated differently depending on when they were imported.

**Synthetic example.** Under the proposed rule, sections of 6 and 12 students are both retained at *k* = 5, with stored counts 6 and 12. If a future determination sets *k* = 10, the approved migration selects the 6-student section from its stored count and applies the directed treatment. The 12-student section is unaffected. Without stored counts, the migration could not distinguish the two sections.

##### C. Establishing the student count for anonymous imports (REV-002-03; PD-035; Q-55)

**Gap.** Frequency CSV, manual frequency entry and anonymous score lists contain observations, not students. Thirty observations can come from 4 students across 8 components. §13.3.1 assumed the count is "computed in memory during import", which is possible only for student-row files such as the Canvas gradebook CSV.

**Key fact.** Each student contributes at most one observation to each component. So the largest component N in a section is a lower bound on its number of students. If any component has 5 or more valid observations, the section has at least 5 students. The converse does not hold: 10 students with 4 observations on every component cannot be detected from the data.

**Rule (approved, D-072).** Retention eligibility is established by import path:

1. **Student-row imports** (for example, the gradebook CSV): the count of distinct student rows, excluding the Test Student and students identified as withdrawn, computed in memory.
2. **Anonymous imports** (frequency CSV, manual frequency or score entry):
   - The importer must **declare the section's number of students**. The declaration is audited as an attestation, with the importer's identity and the time.
   - A declaration smaller than the largest component N is rejected as inconsistent.
   - The declared count is the count that is stored (PD-034).
   - If an administrative enrollment count exists for the section (for example, from the SCT-007 bulk section import), it is used instead, and the declaration is checked against it. *v0.8: this sub-item is **removed** (part D; Q-56, D-073). No enrollment figure establishes eligibility.*
3. **Fail closed.** If no count can be established, the import is withheld, not retained.
4. **Residual risk (documented).** A false declaration (for example, 5 for a 4-student section) cannot be detected from anonymous data. Attestation and audit are the control.

**Synthetic example.** A frequency file for CSC 340-01 holds 30 valid observations across 8 components (4, 4, 4, 4, 4, 4, 4 and 2). The largest component N is 4.

| Declaration | Result |
|---|---|
| None | Withheld (fail closed) |
| 3 | Rejected: below the largest component N (4) |
| 4 | Withheld: fewer than 5 students; withheld record added |
| 6 | Retained under attestation; count 6 stored; the declaration is audited |

The file never passes because its 30 observations exceed 5.

Acceptance criteria:

- (a) The four rows above behave exactly as shown.
- (b) A frequency file with a component of N = 7 and a declaration of 6 is rejected as inconsistent.
- (c) A gradebook CSV with 4 eligible student rows is withheld without asking for a declaration.

##### D. Administrative enrollment counts (REV-003-01; v0.7; approved in v0.8, D-073)

**Gap.** Part C item 2 lets an "administrative enrollment count" replace the importer's declaration. It does not say:

- where the count comes from;
- when it is taken;
- whether it covers a section or a section group;
- whether it excludes withdrawn students and the Test Student.

Enrollment lists usually include students who later withdrew. A count of 6 that includes 2 withdrawals would pass *k* = 5 with only 4 eligible students. No such count is defined anywhere in the catalogue either. SCT-007 imports courses, sections and instructor assignments, not enrollment. The sub-item is also internally inconsistent: the count is "used instead" of the declaration, yet "the declaration is checked against it".

**Rule (approved, D-073).** Remove the administrative-count path.

1. For anonymous imports, retention eligibility is established **only** by the importer's audited declaration of **eligible** students.
2. The declaration form states the D-069(a) definition: students enrolled at the time of grading, excluding students identified as withdrawn and the Canvas Test Student. For a section group, the count is the total across the group's sections.
3. The existing checks are unchanged:
   - a declaration below the largest component N is rejected;
   - a declaration below 5 withholds the evidence;
   - no declaration withholds the evidence (fail closed);
   - the declared count is stored (D-071).
4. No enrollment figure from any other source can establish eligibility.

**Alternative (not adopted).** Keep an administrative path, but define it fully as an Administrator-entered *eligible-student* count per section, using:

- **source:** the end-of-term registrar roster, excluding withdrawals;
- **timing:** effective at the grading deadline;
- **section groups:** the sum across the group's sections;
- **control:** an audited attestation by the Administrator.

This adds a data-entry task and a second attestor further from the data, and it does not remove the declaration's residual risk. Its only benefit is sparing instructors one field per anonymous import.

**Synthetic example.** CSC 350-01 lists 6 enrollments; 2 students withdrew, leaving 4 eligible. An anonymous frequency file has a largest component N of 4.

| Situation | Result under the approved rule |
|---|---|
| An enrollment figure of 6 is known, and there is no declaration | **Withheld** (fail closed); the 6 is not used |
| Declaration of 4 eligible students | **Withheld**: fewer than 5; withheld record added |
| Declaration of 6, counting the withdrawn students contrary to the form | Retained under attestation; audited. This is the documented residual risk of part C item 4. |

Acceptance criteria:

- (a) No code path uses an unfiltered or administrative enrollment figure to establish retention eligibility.
- (b) The first two rows behave exactly as shown.
- (c) The declaration form displays the eligibility definition.

### 13.4 R-02 — Exceptional-Data Precedence (Q-10)

**Owner rule.** Count an auto-assigned zero as a real zero. Exclude missing, excused, ungraded, withdrawn and test-student records, which are not counted as observations.

**Precedence** (proposed in v0.2; approved in v0.3, D-059). Rules are evaluated top-down for each source record. The first match wins.

| # | Condition | Treatment |
|---|---|---|
| 1 | Canvas Test Student | Excluded (test student) |
| 2 | Withdrawn, inactive or concluded enrollment, where the source identifies it | Excluded (withdrawn), **even if a numeric score is present** |
| 3 | Excused | Excluded (excused), even if a numeric score is present |
| 4 | A numeric score is present (including 0, whether auto-assigned by a missing-submission policy or entered manually, and whether or not the record carries a "missing" flag) | **Valid observation** at that score |
| 5 | No numeric score, and the record is flagged missing or has no submission | Excluded (missing) |
| 6 | No numeric score, and a submission exists but is ungraded | Excluded (ungraded) |
| 7 | No numeric score, and the source cannot distinguish missing from ungraded | Excluded (no score) |

**Interpretations** (confirmed, Q-42, D-059).

- *Excluded records are tallied by reason in the evidence metadata* (spec §5.13.2 requires the "number of missing or excluded observations"). They are never counted as observations.
- *The unamended parts of the Q-10 recommendation stand:*
  - prefer pre-late-penalty scores where the source provides them;
  - use the attempt that Canvas records as the grade;
  - course totals and assignment-group totals are not mappable;
  - post-finalization changes require reopening.
- Withdrawn students who are not identifiable in the source are counted if they have a numeric score. This is a documented limitation.

**Synthetic example** (a 10-point assignment):

| Records | Count | Treatment |
|---|---:|---|
| Test Student, score 0 | 1 | Excluded (test student) |
| Withdrawn, blank | 1 | Excluded (withdrawn) |
| Excused | 1 | Excluded (excused) |
| Flagged missing, auto-assigned 0 | 2 | Valid, 0 |
| Flagged missing, blank | 1 | Excluded (missing) |
| Submitted, ungraded | 1 | Excluded (ungraded) |
| Earned 0 | 1 | Valid, 0 |
| Scored 10 / 8 / 6 | 8 / 10 / 7 | Valid |

The result is N = 28 valid observations, with exclusions tallied as 1 test student, 1 withdrawn, 1 excused, 1 missing and 1 ungraded. The pooled distribution is:

| Normalized score | Frequency |
|---:|---:|
| 5.00 | 8 |
| 4.00 | 10 |
| 3.00 | 7 |
| 0.00 | 3 |

T = 101 and the attainment is 101/28 = **3.61**. The three zeros remain valid observations.

### 13.5 R-04 — Term, Session and Period Model (Q-13)

**Owner rule.** Administrators define the terms, their codes and their durations. DSU uses a mixture of structures. For example, a 16-week fall semester overlaps two 8-week fall accelerated sessions, and the same applies to spring and summer.

**Proposed rules.**

1. **Term identity.** Every term or session is its own record, defined by an Administrator, with:
   - an institutional code (an identifier only);
   - a name and a type (for example, semester, accelerated session, quarter, summer session);
   - start and end dates, which may overlap other terms;
   - an academic year (assigned, not derived);
   - a status and a submission deadline.
2. **Session relationship.** A term may optionally designate a **parent term** (Fall Accelerated I → Fall 2025). Only one level is allowed.
3. **Sequence.** Each term without a parent has an Administrator-assigned **sequence** number that orders terms. A session inherits its parent's sequence. Neither dates nor codes are used for ordering or membership.
4. **Effective dating.** Versioned entities (outcomes, mappings, curricula, targets) are effective over a sequence range. A section's applicable versions are those effective at its term's sequence, so sessions use their parent term's versions. Consequence: a mapping cannot change between a semester and its own accelerated sessions.
5. **Period membership** is an explicit **set of terms**, never a date range:
   - Selecting a parent term includes its sessions by default (this can be deselected).
   - An *academic year* is all terms carrying that year.
   - A *cycle* is a named set of terms, defined by a sequence range together with the sessions of those terms.
6. **Counting.** Each evidence dataset belongs to one section, and each section to one term. The evidence set for a period is therefore a union of distinct datasets, and no dataset is counted twice.

**Synthetic example.** The term codes are illustrative placeholders, not DSU codes. CLO 2 → PLO 1 is effective from sequence 10.

| Term (code) | Parent | Sequence | Section | N | Mean | T |
|---|---|---:|---|---:|---:|---:|
| Fall 2025 (T-FA25) | — | 10 | CSC 201-01 | 30 | 4.00 | 120 |
| Fall Accelerated I (T-FA25-A1) | Fall 2025 | 10 (inherited) | CSC 201-80 | 15 | 3.00 | 45 |
| Fall Accelerated II (T-FA25-A2) | Fall 2025 | 10 (inherited) | CSC 201-81 | 12 | 3.50 | 42 |

A report for "Fall 2025, including sessions" uses all three datasets once each: N = 57, T = 207, PLO 1 = **3.63**. All three sections apply the sequence-10 mapping.

A date-range selection ending before Accelerated II ends would silently omit CSC 201-81. That is why membership is explicit.

**Acceptance criteria.** The example above produces N = 57 and 3.6316. Selecting Fall 2025 *without* sessions produces N = 30 and 4.00.

### 13.6 R-05 — Authentication (Q-25)

**Owner rule.** Support both local password authentication and OAuth authentication, because a DSU SSO trust (WS-Federation/ADFS/Entra ID) may not be permitted. The intent is to establish a self-hosted OAuth/OIDC server such as Authentik.

**Proposed rules.**

1. **Two methods** against one internal user record:
   - local accounts;
   - OpenID Connect (the identity layer on OAuth 2.0) to a configurable provider.

   Authorization never depends on the method. "OAuth authentication" is interpreted as OIDC, the standard way to authenticate users over OAuth 2.0.
2. **No self-registration.** Every user is provisioned by an Administrator, or by a Director within scope.
3. **Account linking.** An external identity (issuer + subject) is linked to a provisioned user only in one of two ways:
   - (a) by an Administrator action; or
   - (b) if enabled, at first login, when the provider asserts a **verified** email that matches exactly one active provisioned user.

   Unlinked identities are denied.
4. **Local passwords:**
   - stored only as salted hashes using a memory-hard algorithm such as Argon2id;
   - a minimum length of 12, with no composition rules;
   - checked against a list of common or breached passwords;
   - login throttling and temporary lockout;
   - generic failure messages.

   These follow NIST SP 800-63B guidance.
5. **MFA for Administrators.** Local Administrator accounts must use app-based TOTP. Administrators who log in through OIDC must have MFA enforced by the provider. This is a deployment configuration requirement. *Amended 2026-11-28 (Q-59, D-078): the application also refuses an Administrator's OIDC sign-in unless the ID token asserts a second factor, with no fallback to provider configuration (Q-60, D-079).*
6. **Password recovery.** Email notifications are deferred (Q-35), so the MVP uses **Administrator-initiated reset**: a one-time temporary credential that must be changed at next login, with an audit entry. Self-service email reset is desirable later.
7. **Disabling an access path:**
   - Per user: local login and OIDC login can each be disabled.
   - Globally: local login can be disabled entirely once OIDC is established, keeping one documented break-glass Administrator account.
   - Deactivating a user terminates all sessions and blocks both methods.
8. **Sessions:**
   - secure, HTTP-only cookies;
   - idle and absolute timeouts;
   - session invalidation on password change, method disablement or deactivation.
9. **No assumption of DSU SSO.** A future DSU federation (for example, Entra ID over OIDC) is added as another OIDC provider configuration.

### 13.7 R-06 — General Results and Findings Export (Q-30)

**Owner rule.** Defer Watermark-specific packaging, while retaining a general findings export.

**Proposed MVP export package.** It is generated per program and period, from a finalized program report snapshot, or from a preliminary report labelled as such. It contains:

1. **A Markdown report:**
   - program; period (with its terms); report version and finalization status; generation date;
   - methodology version and summary; eligibility and exclusion rules;
   - for each PLO:
     - code and description; targets;
     - official attainment; N; number of datasets; number of sections;
     - % of observations ≥ threshold;
     - coverage (assessed, mapped and expected CLOs);
     - the equal-weighted CLO diagnostic and its difference from the official result;
     - contributing courses and CLOs, with course-level CLO attainment;
     - contribution by course and by instrument (including selection mode);
     - indicators;
     - a shared-course notice;
   - the statistical-limitations statement;
   - findings at the program, PLO, course and CLO levels.
2. **CSV files:**
   - PLO results;
   - course-level CLO results;
   - contribution analysis;
   - pooled distributions (normalized value, frequency);
   - findings.

Both parts apply the visibility and suppression rules (R-03) and the formula-injection protection (EXP-008). Charts are viewed in the application. Chart images and PDF output are post-MVP (EXP-004).

Watermark-specific packaging (EXP-003) becomes a future, feasibility-dependent item. It will be revisited once DSU's licensed Watermark modules are known.

### 13.8 R-07 — MVP Accreditation Scope for the CS Pilot (Q-31)

**Owner answer.** Computer Science pilots the system. It uses the ABET outcomes as its PLOs. It is not yet accredited and plans to seek accreditation in three years.

The Q-31 recommendation was conditional on the pilots being accredited, so the following interpretation needed confirmation (Q-43). **v0.3:** confirmed (D-060).

**Proposed interpretation.**

- **In the MVP:**
  - the ABET framework and its outcomes (ACR-001);
  - adoption of those outcomes as CS PLOs through 1:1 mappings (ACR-002, ACR-003).

  Under 1:1 adoption, PLO attainment equals accreditation outcome attainment, so the PLO reports serve ABET purposes.
- **In the first post-MVP release:** accreditation-organized calculation and reports (CAL-011, RPT-008) and multi-term aggregation (CAL-012, already deferred by D-032). These are well within the three-year horizon. Evidence collected from the MVP onward remains usable.
