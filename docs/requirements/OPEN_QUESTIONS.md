# Open Questions — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/OPEN_QUESTIONS.md` |
| Version | 0.1 |
| Date | 2026-11-24 |
| Phase | Phase 1 — Requirements Analysis |
| Status | Awaiting project owner responses |

## How to Use This Document

Each question links to the issue in `REQUIREMENTS_REVIEW.md` that explains the background, the alternatives and their trade-offs. Each question gives a **recommended answer** so that the owner can accept, amend or reject it quickly.

**Answered by** identifies who is best placed to answer:

- **Owner**: the project owner.
- **Owner + institution**: the owner, after consulting the named DSU office.
- **Institution**: a DSU office whose answer the owner relays.

When a question is answered, record the answer here (in the "Answer" column of the status table) and add an entry to `docs/DECISION_LOG.md`.

### Tiers (when the answer is needed)

| Tier | Needed before | Count |
|---|---|---:|
| **A** | The SRS can be finalized and Phase 2 can begin | 17 |
| **B** | Phase 2 (assessment methodology) can be approved | 11 |
| **C** | Phase 3 (external integration feasibility) can proceed | 3 |
| **D** | Phase 4 (architecture) or later | 9 |
| | **Total** | **40** |

---

## Tier A — Required Before SRS Finalization

### Q-01 — Who approves the assessment methodology and academic policy decisions?

- **Priority:** High | **Answered by:** Owner | **Issue:** GOV-04
- **Context.** Many open items are academic policy, not engineering: extra credit, missing submissions, minimum N, targets and indirect evidence. The development agent must not decide them.
- **Options.**
  1. The owner decides alone.
  2. The owner decides; the Office of Institutional Effectiveness (OIE) or an assessment committee ratifies.
  3. The institutional body decides.
- **Recommendation.** Option 2, so that methodology choices have institutional standing before implementation. Name the ratifying body.

### Q-02 — What is the small-population (minimum N) policy?

- **Priority:** Critical | **Answered by:** Owner + institution (FERPA or privacy authority) | **Issues:** CON-01, SEC-01, BR-13
- **Context.** Distributions from sections with very few students are effectively individual student records.
- **Recommendation.**
  - Store all evidence.
  - Treat the database as sensitive.
  - Suppress distributions and detailed statistics below *k* = 5 (configurable) for everyone except the section's instructor and authorized owning-program reviewers.
  - Flag small populations in aggregates.
  - Seek the privacy authority's confirmation.
  - Amend specification §4.1 to state this explicitly.

### Q-03 — Is program-level evidence that is not tied to a course section in scope?

- **Priority:** High | **Answered by:** Owner | **Issue:** CON-02
- **Context.** Examples: exit examinations, committee-scored portfolios, internship evaluations.
- **Recommendation.** Not in the MVP. The evidence identity design must allow such an "assessment context" to be added later without redesign.

### Q-04 — How should combined Canvas shells and cross-listed courses be handled?

- **Priority:** High | **Answered by:** Owner | **Issues:** BR-15, AMB-06
- **Recommendation.**
  - Split evidence by section during transient import whenever section membership is available.
  - Otherwise, allow a declared **section group** of the *same course*. It has one assessment record and is reported as a group.
  - Cross-listed *different* courses must be split, or the import is rejected.

### Q-11 — Should evidence be classified as direct or indirect? Are graded surveys eligible?

- **Priority:** High | **Answered by:** Owner (+ OIE) | **Issues:** MIS-02, BR-16
- **Recommendation.** Yes, classify. Only direct evidence contributes to official attainment. Indirect evidence (including graded surveys) is stored and reported separately.

### Q-12 — Is an expected-evidence (assessment plan) model in scope?

- **Priority:** High | **Answered by:** Owner | **Issue:** MIS-03
- **Recommendation.** Yes, minimal:
  - The Director lists the (course, CLO) pairs expected to be assessed per program per term or cycle.
  - A per-section "assessment required" flag.
  - A full assessment-plan module is out of scope (Watermark territory).

### Q-13 — How are academic year, assessment period and assessment cycle defined? Are sub-sessions terms?

- **Priority:** High | **Answered by:** Owner (+ Registrar for term structure) | **Issue:** AMB-01
- **Questions for confirmation.**
  - Does the academic year run Fall–Summer (202601 = Fall 2025 … 202614 = Summer 2026)?
  - What do the term-code suffixes beyond 03 denote (for example, 14)? Are summer sub-sessions separate terms?
- **Recommendation.**
  - *Academic year* is an attribute of each term.
  - *Period* is any set of terms.
  - *Cycle* is a named, Director- or Administrator-defined span of consecutive terms.

### Q-16 — Do accreditation or institutional frameworks aggregate across programs? Is general education in scope?

- **Priority:** High | **Answered by:** Owner | **Issue:** AMB-11
- **Recommendation.**
  - Accreditation outcome attainment is calculated per program in the MVP.
  - Cross-program institutional outcomes and general education are future enhancements, but the engine must not preclude them.

### Q-17 — How are Director scope and read-only stakeholders modelled?

- **Priority:** High | **Answered by:** Owner | **Issue:** AMB-07
- **Context.** Deans, the provost's office, OIE and accreditation liaisons need report access.
- **Recommendation.**
  - Keep three roles.
  - Scoped assignments are (role, scope type ∈ {program, department, college, institution}, access ∈ {manage, read-only}).
  - Department or college scope covers all programs under that unit.
  - Stakeholders receive read-only Director or Administrator scope. No new role is needed.

### Q-18 — Who may see instructor-identifiable, section-level results? Is there a policy on use in faculty evaluation?

- **Priority:** High | **Answered by:** Owner + institution (Academic Affairs; faculty governance or the bargaining agreement, if applicable) | **Issues:** CON-07, ID-04
- **Recommendation.**
  - Section-level results are visible to the section instructor, the owning-program Directors and Administrators.
  - Directors of programs that *use* a shared course see course-level aggregates only.
  - Reports carry a statement that assessment results evaluate programs, not individual faculty, if DSU policy requires it.

### Q-19 — Who finalizes and reopens section assessments and program reports?

- **Priority:** High | **Answered by:** Owner | **Issues:** BR-11, MIS-04
- **Recommendation.**
  - **Section finalization:** a Director with manage scope over the course-owning program.
  - **Reopening:** that Director or an Administrator, with a mandatory reason. Reopening creates a new version.
  - **Program report finalization for a period:** a Director of that program. It creates an immutable snapshot to which findings attach.

### Q-20 — What happens when the instructor is unavailable, or when the Director reviews their own section?

- **Priority:** Medium | **Answered by:** Owner | **Issue:** CON-04
- **Recommendation.**
  - A Director or Administrator may reassign a section's assessment (with an audited reason). The new assignee then owns it.
  - Self-submitted assessments must be finalized by a different authorized person. Alternative: self-finalization with an audited attestation, if the owner prefers.

### Q-21 — When the owning program revises a shared course's CLO, what happens to other programs' mappings?

- **Priority:** High | **Answered by:** Owner | **Issue:** BR-14
- **Recommendation.**
  - Carry the mappings forward, flagged "needs confirmation" for each affected program's Director.
  - Unconfirmed mappings are excluded from official calculations for terms after the revision.
  - Corrections (non-substantive) carry forward silently, with an audit entry.

### Q-23 — May "summary-only" evidence (a mean and N, with no distribution) be accepted?

- **Priority:** Medium | **Answered by:** Owner | **Issue:** CON-05
- **Recommendation.** No, not for official attainment. If needed for legacy data (Q-32), store it as a separately labelled evidence class. It is excluded from official results and distributions.

### Q-31 — Which programs will pilot the system? Should the MVP include accreditation outcomes and multi-term aggregation?

- **Priority:** High | **Answered by:** Owner | **Issues:** CON-08, ID-05
- **Recommendation.**
  - If the pilots include ABET-accredited programs, include single-program accreditation outcome mapping and attainment in the MVP.
  - Multi-term aggregation follows in the first post-MVP release, unless a pilot's accreditation timeline requires it sooner.
  - Please identify the pilots and their next accreditation or reporting dates.

### Q-36 — Can instructors see course-level aggregates that include other sections?

- **Priority:** Medium | **Answered by:** Owner | **Issue:** MIS-12
- **Recommendation.** Yes. Course-level CLO results and anonymized section comparisons (no instructor names), subject to the minimum-N rule.

### Q-37 — Confirm the phase numbering and the handling of the specification's §8 "initial deliverables"

- **Priority:** Medium | **Answered by:** Owner | **Issues:** GOV-01, GOV-02
- **Recommendation.**
  - Use the 9-phase numbering in `CLAUDE.md`.
  - Treat §8 items as delivered progressively in their respective phases. This review covers the requirement-level aspects.

---

## Tier B — Required for Phase 2 (Assessment Methodology)

### Q-05 — How should the implicit weighting created by mapping granularity be handled?

- **Priority:** Critical | **Answered by:** Owner (+ ratifying body) | **Issues:** METH-01, CON-03
- **Context.** In METH-01's example, mapping 10 questions instead of the overall score moves the PLO from 3.25 to 4.27.
- **Recommendation.**
  - Keep the default methodology.
  - Add granularity guidance and validation warnings.
  - **Approve an additional equal-weighted-instrument diagnostic.**
  - Do not change the official methodology.

### Q-06 — What are the rules for overlapping (parent/child) components?

- **Priority:** Critical | **Answered by:** Owner | **Issues:** METH-02, BR-12
- **Recommendation.**
  - Prohibit a component and its ancestor or descendant from mapping to the *same* CLO.
  - Permit cross-CLO overlap.
  - Detect, quantify and disclose overlap wherever it converges at a higher-level outcome.
  - Optionally, require a Director justification per program.

### Q-07 — Grouped components: confirm the summed interpretation and the MVP status

- **Priority:** High | **Answered by:** Owner | **Issue:** METH-03
- **Recommendation.**
  - A group score is the per-student sum, computed only transiently, from a single upload containing per-student rows.
  - Without such data, only pooled mapping of individual items is offered.
  - Grouping is excluded from the MVP.

### Q-08 — How should rubrics with a nonzero minimum level, and non-numeric grades, be normalized?

- **Priority:** High | **Answered by:** Owner (+ ratifying body) | **Issue:** METH-04
- **Context.** For a 1–4 rubric, raw/max × 5 cannot go below 1.25.
- **Options.**
  - (a) Keep raw/max.
  - (b) Use min–max normalization for scales with a recorded minimum.
  - (c) Use an approved level-to-score conversion table per rubric.
- **Recommendation.** Choose (b) or (c) for nonzero-minimum rubrics. The development agent leans to (b) because it needs no per-rubric configuration. Keep raw/max for point scores. Exclude non-numeric grades unless an approved conversion exists.

### Q-09 — Extra credit, negative scores and invalid maxima

- **Priority:** High | **Answered by:** Owner | **Issues:** METH-05, BR-05 – BR-07
- **Recommendation.**
  - Cap normalized observations at 5.00 and floor them at 0.00, counting and reporting both.
  - Store raw values uncapped.
  - Reject components with a zero or missing maximum.

### Q-10 — Policies for missing, excused, ungraded, late-penalized, multiple-attempt, withdrawn and test-student data

- **Priority:** High | **Answered by:** Owner (+ OIE) | **Issues:** BR-01 – BR-04, BR-08 – BR-10, BR-17
- **Recommendation (summary; details in the review §5.3).**
  - Exclude, and count separately: missing, excused, ungraded, withdrawn and the test student.
  - Require instructor confirmation where the source cannot distinguish an auto-assigned zero from a real one.
  - Prefer pre-late-penalty scores where they are available.
  - Use the attempt Canvas records as the grade.
  - Disallow course totals and assignment-group totals as evidence.
  - Post-finalization changes require reopening.

### Q-14 — Which evidence is eligible for an official PLO result?

- **Priority:** Critical | **Answered by:** Owner | **Issue:** AMB-02
- **Recommendation.** Only evidence that meets all of these conditions:
  - from finalized section assessments;
  - from courses associated with the program in the section's term, including electives (labelled);
  - mapped through CLO→PLO mappings effective in that term;
  - classified as direct evidence.

  Preliminary reports may include submitted evidence and are labelled preliminary.

### Q-15 — Outcome version comparability and mapping versions across terms

- **Priority:** High | **Answered by:** Owner | **Issues:** AMB-03, AMB-04, METH-08
- **Recommendation.**
  - Corrections are edited in place (with an audit entry).
  - Revisions create new versions, comparable only if the Director marks them so, with justification.
  - Replacements are new outcomes.
  - Multi-term calculations use the mappings effective in each section's term.

### Q-22 — Targets, diagnostic thresholds and contribution-warning defaults

- **Priority:** Medium | **Answered by:** Owner (+ OIE) | **Issues:** AMB-05, AMB-08, METH-09, METH-10
- **Recommendation.**
  - Target precedence: institutional default → program default → outcome-specific, all effective-dated.
  - Provide numeric defaults (proposed for discussion, not decided):
    - the mean-target example of 3.50;
    - an observation threshold of 3.00;
    - a percentage target of 75%;
    - a diagnostic difference of 0.50;
    - an instrument share warning at 50%;
    - a course share warning at 60%;
    - a minimum CLO N marker at 10.

### Q-39 — Should Introduced / Reinforced / Mastered levels be adopted?

- **Priority:** Medium | **Answered by:** Owner | **Issue:** METH-14
- **Recommendation.** Yes, as an optional descriptive attribute of CLO→PLO mappings, usable as a report breakdown. It has no effect on official calculations.

### Q-40 — Confirm statistical conventions and numerical tolerance

- **Priority:** Medium | **Answered by:** Owner | **Issues:** AMB-12, AMB-13, METH-06
- **Recommendation.**
  - Population SD.
  - Hyndman–Fan type 7 quantiles.
  - Inclusive "≥" thresholds.
  - Half-up rounding to two decimals for display.
  - Exact arithmetic, with zero tolerance for the agreement between the official result and the pooled mean.

---

## Tier C — Required for Phase 3 (External Integration Feasibility)

### Q-28 — Canvas: institutional approvals and a proof-of-concept environment

- **Priority:** High | **Answered by:** Institution (DSU IT / Canvas administrators), via the Owner | **Issues:** TD-01, GOV-03, SIMP-01
- **Questions.**
  - Will DSU consider a scoped OAuth developer key or an LTI 1.3 registration?
  - Are user-generated personal access tokens permitted?
  - Can a sandbox course with fabricated student accounts be provided for the proof of concept?
  - Who is the Canvas administration contact?
- **Recommendation.** Plan file-based import as the MVP path regardless of the answers. Request the sandbox now.

### Q-29 — Canvas usage at DSU

- **Priority:** Medium | **Answered by:** Owner / Institution | **Issues:** TD-03, TD-04
- **Questions.**
  - Which quiz engine do pilot instructors use (Classic Quizzes or New Quizzes)?
  - What is DSU's migration timeline?
  - Do programs use Canvas Outcomes or the Learning Mastery Gradebook?
  - Are rubrics used widely in the pilot courses?

### Q-30 — Watermark at DSU

- **Priority:** High | **Answered by:** Institution (OIE / Watermark administrator), via the Owner | **Issue:** TD-05
- **Questions.**
  - Which Watermark modules are licensed (for example, planning or self-study, or student learning assessment)?
  - Who administers them?
  - Is there a sandbox or documentation for imports?
  - Does any licensed module already collect LMS assessment evidence, overlapping this application's scope?

---

## Tier D — Required for Phase 4 (Architecture) or Later

| ID | Question | Priority | Answered by | Issue | Recommendation |
|---|---|---|---|---|---|
| Q-24 | How strong is the preference for client-side sanitization? | Medium | Owner | CON-06 | A preference, not a mandate. Phase 4 decides after Phase 3, using criteria of leakage surface, testability and parity across import paths. |
| Q-25 | Which institutional SSO is available (SAML, OIDC/Entra ID, CAS)? Can the application register with it? | High | Institution (DSU IT) | MIS-01, TD-08 | Use SSO; no local passwords; MFA for Administrators. |
| Q-26 | Hosting environment (DSU on-premises, DSU cloud tenancy, or vendor cloud), operational owner after delivery, budget, availability, backup RPO/RTO, expected scale (programs, sections per term, users) | High | Owner + DSU IT | MIS-08, MIS-15, ID-07 | Needed to justify the technology stack and deployment architecture. |
| Q-27 | Are there technology-stack constraints or preferences? The `.gitignore` anticipates Python/Flask, React and MySQL. Is that intentional? | Medium | Owner | TD-07 | State constraints. Phase 4 will justify the recommendation on its merits. |
| Q-32 | Must legacy assessment data from prior years be imported? | Medium | Owner | MIS-14 | Defer beyond the MVP. If needed, use the labelled summary-evidence class (Q-23). |
| Q-33 | Retention periods for evidence, results, findings, audit logs and deactivated accounts | Medium | Owner + Records management | MIS-07 | At least 10 years for evidence and finalized results (covers accreditation cycles), subject to the DSU schedule. |
| Q-34 | Is CSV bulk import of courses, sections and instructor assignments needed in the MVP? | Medium | Owner | MIS-05 | Yes, if the pilots have more than about 20 sections per term. Otherwise first post-MVP release. |
| Q-35 | Are email notifications required? | Low | Owner | MIS-06 | In-app task lists in the MVP; email is desirable later. |
| Q-38 | "Reproduce a finalized report": is retrieval of a stored snapshot sufficient, or must recomputation also be guaranteed? | High | Owner | AMB-10 | Both. The snapshot is authoritative. Recomputation is verified by tests for every supported methodology version. |

---

## Status Tracking

| ID | Tier | Priority | Status | Answer / decision reference |
|---|---|---|---|---|
| Q-01 | A | High | Open | Accept.  Office of Institutional Effectiveness|
| Q-02 | A | Critical | Open | Accept |
| Q-03 | A | High | Open | Accept |
| Q-04 | A | High | Open | Accept |
| Q-05 | B | Critical | Open | Reject. For an assessment instrument like a test, the instructor must either map the total score to CLOs or map each question to a CLO but not both.  If the instructor maps all the questions to the same CLO, then use the total or average score for the instrument.  This should prevent the issues with parent/child relationships |
| Q-06 | B | Critical | Open | Reject.  There should'nt be a parent/child relationship.  See Q-05. |
| Q-07 | B | High | Open | Accept |
| Q-08 | B | High | Open | Accept |
| Q-09 | B | High | Open | Accept |
| Q-10 | B | High | Open | Amend. Count an auto-assigned zero as a real zero. Exclude, and do not count : missing, excused, ungraded, withdrawn and the test student. |
| Q-11 | A | High | Open | Accept  |
| Q-12 | A | High | Open | Accept  |
| Q-13 | A | High | Open | Amend. Some schools have quarters others have semesters.  DSU uses a mixture.  For example, we have a fall semester that runs 16 weeks and fall accelerated I and II sessions or terms that run 8 weeks each and overlap the 16 week fall term.  The same is true for Spring and Summer.  Allow for flexibility by having the admin define the terms, their codes, and their duration. |
| Q-14 | B | Critical | Open | Accept |
| Q-15 | B | High | Open | Accept |
| Q-16 | A | High | Open | Accept  |
| Q-17 | A | High | Open | Accept  |
| Q-18 | A | High | Open | Accept  |
| Q-19 | A | High | Open | Accept  |
| Q-20 | A | Medium | Open | Accept  |
| Q-21 | A | High | Open | Accept  |
| Q-22 | B | Medium | Open | Accept  |
| Q-23 | A | Medium | Open | Accept  |
| Q-24 | D | Medium | Open | Accept  |
| Q-25 | D | High | Open | Amend.  DSU uses WS-Federation backed by ADFS federating with MicrosoftOnline (Entra ID/Microsoft 365). However, it not clear that DSU IT will allow a trust relationship to be established.  The intent is to establish a self-hosted OAuth/OIDC Server, such as Authentik.  For now, allow both local password and OAuth authentication.  |
| Q-26 | D | High | Open | Amend.  The application will live on an existing server that uses DSU cloud tenancy.  |
| Q-27 | D | Medium | Open | Ammend.  No constraints on the technology stack; however, these are the ones the owner is familiar with.  The owner would like to have oversight.  If a different stack is more efficient, then ask for permision to use.  |
| Q-28 | C | High | Open | Accept.  DSU may allow an LTI 1.3 registration only.  Nothing else.  |
| Q-29 | C | Medium | Open | DSU has migrated to Canvas.  Many instructors are using the New Quiz; however, there are some that migrated their exams from Blackboard are defaulted to the Classical Quiz.  Currently, Canvas Outcomes and the Learning Mastery Gradebook are not used, but there are plans to use it program wide.  Rubrics are used on certain assignments, but mostly on group projects and presentations. Accept  |
| Q-30 | C | High | Open | Amend.  Watermark is very new at DSU and the Assessment office is still learning how it works.  Let's stash this effort for future work when it is clearer what modules will be licensed and used.  |
| Q-31 | A | High | Open | Accept. CS will pilot the system.  While CS uses the ABET PLOs it is not yet ABET accredited.  The plan is to go for accreditation in 3 years |
| Q-32 | D | Medium | Open | Accept  |
| Q-33 | D | Medium | Open | Accept  |
| Q-34 | D | Medium | Open | Accept  |
| Q-35 | D | Low | Open | Accept  |
| Q-36 | A | Medium | Open | Accept  |
| Q-37 | A | Medium | Open | Accept  |
| Q-38 | D | High | Open | Accept  |
| Q-39 | B | Medium | Open | Accept  |
| Q-40 | B | Medium | Open | Accept  |

**Suggested order of discussion.**

1. Start with the four Critical questions: Q-02 (minimum N), Q-05 (mapping granularity), Q-06 (overlap rules) and Q-14 (official eligibility).
2. Then Q-01, which determines who must ratify the others.
3. Then the remaining Tier A questions.
4. Institutional requests (Q-28, Q-30, Q-25, Q-26) have long lead times. They should be sent to the relevant DSU offices now, in parallel with the discussion.
