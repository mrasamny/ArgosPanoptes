# Requirements Review — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/REQUIREMENTS_REVIEW.md` |
| Version | 0.1 (Draft for independent review) |
| Date | 2026-11-24 |
| Phase | Phase 1 — Requirements Analysis |
| Author | Claude Code (development agent) |
| Source reviewed | `docs/PROJECT_SPECIFICATION.md` at commit `e7afc48` (branch `phase/requirements`) |
| Status | Awaiting project owner decisions and independent review by Codex |

Related documents:

- `docs/requirements/OPEN_QUESTIONS.md`: questions requiring project owner or institutional answers (`Q-xx`).
- `docs/requirements/REQUIREMENTS_PRIORITIZATION.md`: the preliminary requirements catalogue with identifiers and priority classes.
- `docs/DECISION_LOG.md`: baseline approved principles and proposed decisions awaiting approval.
- `docs/GLOSSARY.md`: definitions of the terms used here.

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
| METH — Methodology | 2 | 5 | 6 | 1 | 14 |
| TD — Technical deps. | 0 | 4 | 4 | 0 | 8 |
| ID — Institutional deps. | 1 | 4 | 2 | 0 | 7 |
| SEC — Security/privacy | 1 | 4 | 4 | 1 | 10 |
| SIMP — Simplification | — | — | — | — | 9 |
| **Total (excluding SIMP)** | **9** | **41** | **39** | **11** | **100** |

¹ BR-12 and BR-13 are business-rule views of METH-02 and CON-01. They are counted in both categories, so the total contains two cross-referenced entries.

The complete register is in Section 10.

---

## 3. Governance and Process Inconsistencies

### GOV-01 — Phase numbering differs between `CLAUDE.md` and the specification

- **Priority:** Low | **Resolve in:** P1 | **Question:** Q-37

The specification's §7 defines 8 phases, with architecture and database design combined in Phase 4. `CLAUDE.md` defines 9 approval checkpoints, with architecture (4) and database (5) separate and implementation planning as 7. Phase numbers in reviews and status reports will therefore be ambiguous.

**Recommendation.** Use the `CLAUDE.md` numbering as authoritative, because it governs the approval checkpoints. Record the mapping in the decision log. Architecture and database design may be reviewed together if the owner prefers, but they keep separate approval records.

### GOV-02 — The specification's "initial deliverables" exceed the Phase 1 task boundary

- **Priority:** Medium | **Resolve in:** P1 | **Question:** Q-37

§8 asks the "initial response" to include a methodology evaluation, an anonymous data model, a conceptual domain model, Canvas and Watermark feasibility, a preliminary architecture and technology stack, and an MVP recommendation. The Phase 1 task prohibits beginning architecture or database design. `CLAUDE.md` requires stopping at each phase.

**Alternatives.**

| Option | Advantages | Disadvantages |
|---|---|---|
| A. Produce all §8 deliverables now as "preliminary" | Matches §8 literally; gives an early full picture | Violates the task boundary; risks anchoring later phases on unreviewed design |
| B. Address §8 items only as requirement-level implications now, and produce the formal deliverables in their phases | Respects the phase gates; each deliverable gets its own review | The owner waits longer for the architecture and stack recommendation |

**Recommendation.** Option B. This review covers §8.1, §8.2, §8.10, §8.11 and §8.12 in full. It covers §8.3 (methodology), §8.4 (storage model), §8.6 and §8.7 (integration) and §8.9 (MVP) only as concerns, hypotheses and requirement implications. §8.5 (domain model) and §8.8 (architecture) are deferred entirely.

### GOV-03 — The proof-of-concept data source conflicts with the synthetic-data rule

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-28

§5.11.1 calls for a Canvas proof of concept "using authorized, representative data." `CLAUDE.md` and §7 require synthetic assessment data and forbid identifiable student information in development examples. Real Canvas course data would necessarily pass identifiable data through development tooling.

**Recommendation.** Conduct the proof of concept in a Canvas sandbox or test course populated with fabricated student accounts and synthetic submissions. This needs DSU Canvas administration to provision it (ID-01). If real data is ever needed to confirm format fidelity, that requires a separate, explicit, documented authorization and handling procedure.

### GOV-04 — Who approves the methodology as academic policy?

- **Priority:** High | **Resolve in:** P1 | **Question:** Q-01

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

Explained in full under METH-01. Under observation-weighted aggregation, the instructor's choice of mapping granularity determines the weight of their evidence (whole instrument, groups, or individual questions). This is an implicit, unconstrained weighting control. It conflicts with §5.14.11's prohibition and with the consistency objective in §3 item 9.

### CON-04 — Director cannot modify instructor evidence versus operational reality

- **Priority:** Medium | **Resolve in:** P2 (policy), P6 (workflow) | **Spec:** §5.2.2, §5.16 | **Question:** Q-20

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

Some instructors will have only a mean and a count, or a percentage meeting a threshold, from external sources or legacy spreadsheets. Accepting such "summary-only" evidence would break the principle that official attainment equals the mean of the pooled distribution, because no distribution exists.

**Recommendation.** Do not accept summary-only evidence for official attainment. If it is needed for legacy or historical data, store it as a separate, explicitly labelled class of evidence. It is excluded from official calculations and pooled distributions, and reported separately. Requires owner decision.

### CON-06 — Client-side sanitization preference versus server-side validation and API import

- **Priority:** Medium | **Resolve in:** P3/P4 | **Spec:** §5.11.4 | **Question:** Q-24

**Issue.** Client-side (browser) sanitization means identifiable data never reaches the server. However:

1. The server cannot independently validate what was discarded, such as section membership, attempt selection or excused flags.
2. Group scores requiring per-student linkage must then be computed in the browser.
3. Direct Canvas API import is inherently server-side, because the server holds the token, unless the browser calls Canvas directly. Whether Canvas permits that cross-origin call is a Phase 3 question.
4. Parsing QTI/ZIP/XLSX in the browser increases front-end complexity.

**Recommendation.** Treat the "prefer client-side" clause as a preference, not a mandate. Adopt one canonical, well-tested sanitization pipeline. Phase 4 decides where it runs, after the Phase 3 findings, using these criteria: the privacy leakage surface (SEC-02), testability, and parity across import paths.

### CON-07 — Cross-program visibility versus instructor-identifiable results

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.2.2, §5.17 | **Questions:** Q-18, Q-36

**Issue.** §5.2.2 lets a Director see results from any course in their curriculum, including courses owned by other units. §5.17 supports filtering by instructor. Section-level results identify the instructor, so a Director in another department could compare named colleagues' section attainment. Many institutions have policies, sometimes in collective bargaining agreements, that program assessment data must not be used for individual faculty evaluation.

**Recommendation.**

- By default, cross-program Directors see course-level aggregates only, not section- or instructor-level results.
- The owning-program Director sees section-level results.
- The owner should confirm institutional policy on using assessment results in faculty evaluation, and whether that policy requires a disclaimer or access restriction.

### CON-08 — The MVP list omits capabilities the likely pilot programs need

- **Priority:** Medium | **Resolve in:** P1 (direction), P7 (final) | **Spec:** §7 Phase 6, §2.1 | **Question:** Q-31

The specification's MVP list (16 items) omits:

- accreditation outcome attainment and reports;
- multi-term aggregation;
- PLO/CLO versioning beyond preserving finalized records.

Yet ABET-accredited programs (Computer Science, Engineering) are the specification's leading example and plausible pilots. ABET reporting is organized around Student Outcomes, usually over multi-year cycles.

**Recommendation.** If the pilot programs are ABET-accredited, include accreditation outcome mapping and single-framework attainment in the MVP. This is inexpensive because it reuses the same aggregation over a wider eligibility query (SIMP-03). Defer multi-term aggregation to the release immediately after the MVP. Confirm the pilot programs.

### CON-09 — Term codes are not an ordering, but effective dating requires ordering

- **Priority:** Low | **Resolve in:** P2/P5 | **Spec:** §5.3

**Issue.** §5.3 correctly forbids deriving chronology from term codes, but effective-dated entities require an ordering of terms. Summer sub-sessions may overlap other terms.

**Recommendation.** Order terms by start date with an explicit, Administrator-maintained sequence number as a tiebreaker. Define "effective from term X" as applying to all terms whose sequence is ≥ X's sequence.

---

## 5. Ambiguities, Missing Requirements, Business Rules and Methodology Concerns

### 5.1 Ambiguous Requirements

#### AMB-01 — Assessment period, assessment cycle and academic year are undefined

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.3, §5.14.14, §5.17 | **Question:** Q-13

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

When a CLO→PLO mapping changes between terms within a reporting period, the mapping could be applied per term (as it was effective) or as currently effective.

**Recommendation.** Always apply the mapping that was effective in each section's term. Report a period that spans a mapping change with a "mapping changed during period" notice. Retrospective application of current mappings is a separate, non-official retrospective analysis (§5.20).

#### AMB-05 — The equal-weighted CLO diagnostic is underspecified

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.11 | **Question:** Q-22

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

The workflow statuses attach to "course-section assessments," but the specification does not say:

- whether there is exactly one assessment per section per term;
- how co-instructors share it;
- how a section group (combined shell) is submitted;
- whether a section can be marked "not required".

**Recommendation.** One assessment record per section (or declared section group) per term. Any assigned instructor may edit it. One submission covers all assigned instructors. A Director may mark a section "assessment not required" with a reason, which interacts with MIS-03.

#### AMB-07 — The scope semantics of the Director role and of read-only stakeholders are undefined

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.2 | **Question:** Q-17

A Director may hold scope over "multiple programs, departments, or a college." The specification does not say whether department scope confers authority over all programs in the department, or how deans, provost staff, Office of Institutional Effectiveness staff and accreditation liaisons see reports. §4.6 discourages new roles.

**Recommendation.**

- Keep three roles.
- Model scope as (role, scope type, scope entity, access level), where access level is *manage* or *read-only*. Department or college scope applies to all programs under that unit at the time of access.
- Deans and OIE staff become Directors with read-only scope, or Administrators with read-only scope, rather than a new role.

#### AMB-08 — Target ownership and precedence

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.2.1, §5.2.2, §5.4, §5.7, §5.15.2 | **Question:** Q-22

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

ABET-style accreditation is per program. However, §2.1 mentions "institutional assessment frameworks." Institutional learning outcomes and general education assessment naturally aggregate across many programs, and across courses that belong to no major program. Cross-program aggregation needs deduplication *across programs*. The same evidence may reach an institutional outcome through two programs' PLOs.

**Recommendation.** Calculate accreditation outcome attainment within one program's context only for the MVP. Treat institutional and general-education aggregation as a future enhancement. Even so, the engine's eligibility model must not assume a single program, so the enhancement remains a query change rather than a redesign. Owner to confirm whether general education assessment is in scope at all.

#### AMB-12 — Statistical conventions

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.15 | **Question:** Q-40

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
| MIS-01 | **Authentication method.** No identity provider or password policy is specified. | High | P3/P4 | Use DSU's institutional SSO (SAML or OIDC) if it is available. Avoid local passwords. Require MFA for Administrators. | Q-25 |
| MIS-02 | **Direct versus indirect evidence.** Accreditors distinguish direct evidence (student work) from indirect evidence (surveys, self-assessments). Graded Canvas surveys usually award completion points, not achievement. | High | P1/P2 | Add an evidence classification attribute. Exclude indirect evidence from official attainment by default and report it separately. | Q-11 |
| MIS-03 | **Assessment plan or expected evidence.** Without it, "not assessed" cannot be distinguished from "not scheduled" (the specification asks for an evaluation of this). | High | P1 | See the detailed analysis below. | Q-12 |
| MIS-04 | **Program-level report finalization.** Section assessments are finalized, but there is no defined act that finalizes a *program* report for a period. Findings must attach to "report versions" (§5.18), which presupposes one. | High | P2/P4 | Add a Director action, "finalize program assessment report for period", which creates an immutable snapshot (AMB-10). Findings attach to it. | Q-19 |
| MIS-05 | **Bulk provisioning.** University-wide deployment implies hundreds of sections per term. Entering them one at a time is impractical. | Medium | P6/P7 | CSV bulk import of courses, sections and instructor assignments, without SIS integration. | Q-34 |
| MIS-06 | **Notifications.** Deadlines, "returned for revision" and "ready for review" have no notification mechanism. | Low | P6 | MVP: in-app task lists. Email: desirable. | Q-35 |
| MIS-07 | **Data retention.** No retention period is stated for evidence, findings, audit logs or deactivated users. | Medium | P4 | Align with the DSU records retention schedule. Accreditation cycles (for example, 6 years for ABET) suggest a minimum of 10 years for evidence and results. | Q-33 |
| MIS-08 | **Deployment, operations and support.** Hosting, availability, RPO/RTO, operational ownership and budget are unstated. | High | P4 | Owner to identify the DSU IT hosting options and long-term maintainer. | Q-26 |
| MIS-09 | **Co-instructor concurrency.** Two instructors may edit the same section's assessment at the same time. | Low | P6 | Optimistic concurrency with conflict notice. | — |
| MIS-10 | **In-app guidance and training material** for infrequent users. | Low | P6/P9 | Contextual help. The documentation requirement in §7 Phase 8 covers the rest. | — |
| MIS-11 | **Supported browsers and devices.** | Low | P6 | Current versions of the major evergreen browsers. Mobile layouts for read-only views only. | — |
| MIS-12 | **Instructor access to their own course's aggregates.** Can an instructor see course-level results across other sections? | Medium | P6 | Yes, anonymized by section (no instructor names). | Q-36 |
| MIS-13 | **Mapping reuse across terms when Canvas identifiers change.** Canvas course copy creates new assignment IDs. §6.2 requires reusable mapping configurations. | Medium | P2/P6 | "Mapping templates" matched by instrument name and structure, confirmed by the instructor. | — |
| MIS-14 | **Legacy historical data.** Programs have prior years of assessment data, which ABET reviews look back on. | Medium | P7 | Defer. If needed, import as historical summary evidence (CON-05). | Q-32 |
| MIS-15 | **Performance targets.** There are no numeric response-time, volume or concurrency targets. | Medium | P4 | Owner to provide expected scale: programs, sections per term and users. | Q-26 |
| MIS-16 | **API consumers.** "Well-documented backend API" is required, but its consumers (the front end only, or external systems?) are unstated. | Low | P4 | The API is internal for the front end, with OpenAPI documentation. There are no external consumers in the MVP. | — |

#### MIS-03 — Assessment plan or expected evidence model (detailed analysis)

- **Priority:** High | **Resolve in:** P1 | **Spec:** §5.14.13 | **Question:** Q-12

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
| BR-01 | **Missing submissions**, including Canvas "missing submission" policies that auto-assign a grade (often 0) | An auto-assigned zero is indistinguishable from an earned zero in a gradebook CSV, which lowers attainment for non-learning reasons | Exclude non-submissions from official evidence; report the count as "missing". Where the source cannot distinguish an auto-zero from a real zero, warn the instructor and require confirmation. Phase 3 must establish which sources expose the "missing" flag. | High | Q-10 |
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
| BR-12 | **Overlapping components** (parent/child) | Partial double-measurement | See METH-02. | Critical | Q-06 |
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

If normalized scores above 5 are retained, the scale is no longer 0–5 and thresholds and categories become ill-defined. If they are capped, the mean is lowered relative to raw performance. Agreement between the official result and the pooled distribution holds under either rule, provided the cap is applied to observations *before* both pooling and summation. It must never be applied to an aggregate.

**Recommendation.**

- Cap each normalized observation at 5.00.
- Store raw scores uncapped, which preserves reproducibility under a different future rule.
- Count and report capped observations.
- The cap is part of the methodology version.

#### METH-06 — Exact arithmetic is required for thresholds and for agreement between the pooled mean and official attainment

- **Priority:** High | **Resolve in:** P2 (requirement), P4/P5 (implementation) | **Spec:** §5.14.15, §5.15.2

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

Covered by AMB-03 and AMB-04. The methodology specification must include a worked example in which a CLO→PLO mapping changes mid-cycle and a PLO is revised with a "comparable" designation. §7 Phase 2 already requires example 10.

#### METH-09 — Interpretation and threshold for the equal-weighted CLO diagnostic

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.11 | **Question:** Q-22

The diagnostic gives a CLO with N = 3 the same weight as a CLO with N = 300. A large gap between the official result and the diagnostic can therefore come from a single noisy small-N CLO, not from disproportion.

**Recommendation.**

- Report the diagnostic together with per-CLO N and "*n* of *m* CLOs assessed".
- Make the difference threshold configurable, with an Administrator default and a program override. The specification asks whether this would be useful. It would, because it drives a dashboard indicator.
- The numeric default (for example, 0.25 or 0.50 points) is an academic policy choice for the owner.
- Phase 2 will show the threshold's behaviour on synthetic cases.

#### METH-10 — Disproportionate contribution warnings need defined groupings and defaults

- **Priority:** Medium | **Resolve in:** P2 | **Spec:** §5.14.12 | **Question:** Q-22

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

**Evaluation.**

- *Value:* I/R/M levels are widely used in curriculum maps and accreditation self-studies. They let Directors see whether a PLO's evidence comes mainly from introductory courses, where lower attainment is expected, or from mastery-level courses.
- *Cost:* very low. It is one optional attribute on the CLO→PLO mapping and is effective-dated with the mapping.
- *Risk:* the temptation to weight or filter by level, which the specification forbids without an approved methodology.

**Recommendation.** Include it as an optional descriptive attribute ("desirable"). Show it in curriculum maps and allow it as a *report filter or breakdown* only, clearly labelled as diagnostic. A methodology that computes official attainment from mastery-level evidence only would be a future, approval-gated alternative.

---

## 6. Dependencies

### 6.1 Technical Dependencies

The Canvas and Watermark statements below are **hypotheses based on general knowledge of these products**. Under §5.11.1 and §7 Phase 3, none is treated as established until it has been verified against current official documentation and a sandbox.

#### TD-01 — Canvas API authorization requires institutional action

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-28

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

Instructure has announced a migration away from Classic Quizzes, with a timeline that has changed over time. Question-level import built only for Classic Quizzes risks obsolescence. Phase 3 must confirm the current timeline and DSU's quiz engine status, and prioritize the formats accordingly.

#### TD-04 — Canvas Outcomes as an alternative source

- **Priority:** Medium | **Resolve in:** P3 | **Question:** Q-29

If DSU instructors already align rubrics or quiz banks to Canvas Outcomes, Canvas can report per-outcome results directly. This could reduce mapping effort. It also raises a design question (Canvas outcomes versus this application's CLOs).

**Recommendation.** Investigate in Phase 3. Do not make it a dependency. §4.5 requires independence from Canvas.

#### TD-05 — Watermark module and capabilities are unknown

- **Priority:** High | **Resolve in:** P3 | **Question:** Q-30

Watermark offers several products, including planning and self-study modules and student learning assessment modules. Some are marketed as collecting rubric-based assessment directly from an LMS. Which modules DSU licenses determines both:

- the export target format;
- whether there is functional overlap with this application.

**Recommendation.** Phase 3 must identify the licensed modules, the import mechanisms (if any) and a DSU Watermark contact. The owner should confirm early that DSU's Watermark deployment does not already provide this application's core functions.

#### Other technical dependencies (TD-06 to TD-08)

| ID | Dependency | Priority | Phase | Note |
|---|---|---|---|---|
| TD-06 | File parsing and generation libraries (XLSX, PDF, ZIP/QTI XML) | Medium | P4 | Choose well-maintained libraries with secure defaults (SEC-04) |
| TD-07 | **Technology stack constraints.** The repository's `.gitignore` anticipates Python/Flask, JavaScript/TypeScript/React and MySQL/SQLite. | Medium | P4 | Is this a preference, a DSU IT constraint, or incidental? Phase 4 will justify the stack on its merits. The owner should state any constraints. (Q-27) |
| TD-08 | Institutional SSO protocol (SAML, OIDC/Entra ID, CAS) | Medium | P4 | See MIS-01 (Q-25) |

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
| SEC-03 | **Canvas credential compromise.** A stored personal access token gives full access to the instructor's Canvas account. | High | P3/P4 | Never store personal access tokens. If OAuth is used, store refresh tokens encrypted with a key outside the database, request minimum scopes, and support revocation. Prefer per-session tokens. |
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

| ID | Title | Priority | Phase | Owner decision | Q |
|---|---|---|---|---|---|
| GOV-01 | Phase numbering mismatch | Low | P1 | Yes | Q-37 |
| GOV-02 | §8 deliverables versus phase boundary | Medium | P1 | Yes | Q-37 |
| GOV-03 | Proof-of-concept data versus synthetic-data rule | High | P3 | Yes | Q-28 |
| GOV-04 | Methodology approval authority | High | P1 | Yes | Q-01 |
| CON-01 | Small-N versus no student-linked records | Critical | P1/P2 | Yes | Q-02 |
| CON-02 | Section-only evidence versus program-level evidence | High | P1 | Yes | Q-03, Q-04 |
| CON-03 | Implicit instructor weighting | Critical | P2 | Yes | Q-05 |
| CON-04 | Director cannot edit versus unavailable instructor | Medium | P2/P6 | Yes | Q-20 |
| CON-05 | Workload versus exact distributions | Medium | P2 | Yes | Q-23 |
| CON-06 | Client-side sanitization versus validation and API | Medium | P3/P4 | Yes | Q-24 |
| CON-07 | Cross-program visibility of instructor results | High | P1 | Yes | Q-18 |
| CON-08 | MVP omits accreditation and multi-term | Medium | P1/P7 | Yes | Q-31 |
| CON-09 | Term ordering | Low | P2/P5 | No | — |
| AMB-01 | Period, cycle and year undefined | High | P1 | Yes | Q-13 |
| AMB-02 | Official evidence eligibility | Critical | P2 | Yes | Q-14 |
| AMB-03 | Version comparability | High | P2 | Yes | Q-15 |
| AMB-04 | Mapping version in multi-term | High | P2 | Yes | Q-15 |
| AMB-05 | Equal-weighted diagnostic details | Medium | P2 | Yes | Q-22 |
| AMB-06 | Unit of assessment workflow | Medium | P2/P6 | Yes | Q-04 |
| AMB-07 | Director scope and read-only stakeholders | High | P1 | Yes | Q-17 |
| AMB-08 | Target ownership and precedence | Medium | P2 | Yes | Q-22 |
| AMB-09 | Instrument distribution selection rule | Low | P2 | No | — |
| AMB-10 | Reproduce: retrieve versus recompute | High | P4 | Yes | Q-38 |
| AMB-11 | Cross-program frameworks | High | P1 | Yes | Q-16 |
| AMB-12 | Statistical conventions | Medium | P2 | Confirm | Q-40 |
| AMB-13 | Numerical tolerance | Medium | P2 | Confirm | Q-40 |
| AMB-14 | Reimport classification | Medium | P2/P6 | No | — |
| MIS-01 | Authentication method | High | P3/P4 | Yes | Q-25 |
| MIS-02 | Direct versus indirect evidence | High | P1/P2 | Yes | Q-11 |
| MIS-03 | Expected-evidence model | High | P1 | Yes | Q-12 |
| MIS-04 | Program report finalization | High | P2/P4 | Yes | Q-19 |
| MIS-05 | Bulk provisioning | Medium | P6/P7 | Yes | Q-34 |
| MIS-06 | Notifications | Low | P6 | Yes | Q-35 |
| MIS-07 | Data retention | Medium | P4 | Yes | Q-33 |
| MIS-08 | Deployment and operations | High | P4 | Yes | Q-26 |
| MIS-09 | Co-instructor concurrency | Low | P6 | No | — |
| MIS-10 | In-app guidance | Low | P6/P9 | No | — |
| MIS-11 | Browser support | Low | P6 | No | — |
| MIS-12 | Instructor course aggregates | Medium | P6 | Yes | Q-36 |
| MIS-13 | Mapping reuse across terms | Medium | P2/P6 | No | — |
| MIS-14 | Legacy data | Medium | P7 | Yes | Q-32 |
| MIS-15 | Performance targets | Medium | P4 | Yes | Q-26 |
| MIS-16 | API consumers | Low | P4 | No | — |
| BR-01 – BR-10, BR-17 | Exceptional data rules | High/Medium | P2 | Yes | Q-09, Q-10 |
| BR-11 | Finalize and reopen authority | High | P1 | Yes | Q-19 |
| BR-12 | Overlap rules | Critical | P2 | Yes | Q-06 |
| BR-13 | Minimum N | Critical | P1/P2 | Yes | Q-02 |
| BR-14 | Shared CLO revision impact | High | P2 | Yes | Q-21 |
| BR-15 | Combined shells and cross-listing | High | P1/P2 | Yes | Q-04 |
| BR-16 | Graded surveys | Medium | P2 | Yes | Q-11 |
| BR-18 | Deleting sections with evidence | Low | P5 | No | — |
| METH-01 | Granularity as implicit weight | Critical | P2 | Yes | Q-05 |
| METH-02 | Overlap per outcome | Critical | P2 | Yes | Q-06 |
| METH-03 | Grouped components | High | P2 | Yes | Q-07 |
| METH-04 | Nonzero-minimum scales | High | P2 | Yes | Q-08 |
| METH-05 | Extra-credit capping | High | P2 | Yes | Q-09 |
| METH-06 | Exact arithmetic | High | P2 | Confirm | — |
| METH-07 | Repeated measures | Medium | P2 | No | — |
| METH-08 | Cross-time structure changes | High | P2 | Yes | Q-15 |
| METH-09 | Diagnostic threshold | Medium | P2 | Yes | Q-22 |
| METH-10 | Contribution warnings | Medium | P2 | Yes | Q-22 |
| METH-11 | Constraint on future methodologies | Low | P2 | No | — |
| METH-12 | Dichotomous items | Medium | P2 | No | — |
| METH-13 | Cross-section comparability | Medium | P2 | No | — |
| METH-14 | Introduced / Reinforced / Mastered | Medium | P2 | Yes | Q-39 |
| TD-01 – TD-08 | Technical dependencies | High/Medium | P3/P4 | Partly | Q-25, Q-27 – Q-30 |
| ID-01 – ID-07 | Institutional dependencies | Critical–Medium | P1–P9 | Yes | various |
| SEC-01 – SEC-10 | Security and privacy | Critical–Low | P1–P6 | Partly | Q-02 |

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
