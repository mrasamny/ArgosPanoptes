# Open Questions — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/OPEN_QUESTIONS.md` |
| Version | 0.33 |
| Date | 2026-11-24 (v0.1); 2026-11-27 (v0.2 – v0.8); 2026-11-28 (v0.9 – v0.16); 2026-11-29 (v0.17 – v0.25); 2026-12-01 (v0.26 – v0.33) |
| Phase | Phase 1 — Requirements Analysis |
| Status | Q-01 – Q-83 answered or superseded; no questions open; institutional actions pending |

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
| **F** | Follow-up questions arising from the owner's answers and review REV-001 (v0.2) | 8 |
| | **Total** | **48** |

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

| ID | Tier | Priority | Status (v0.2) | Owner answer (verbatim) |
|---|---|---|---|---|
| Q-01 | A | High | Answered — accepted; D-018 | Accept.  Office of Institutional Effectiveness |
| Q-02 | A | Critical | Answered — accepted; D-019; ratified by OIE (D-084); storage clause superseded by the privacy determination (Q-47, D-064) | Accept |
| Q-03 | A | High | Answered — accepted; D-020 | Accept |
| Q-04 | A | High | Answered — accepted; D-021 | Accept |
| Q-05 | B | Critical | Answered — rejected; owner rule adopted; D-022; ratified by OIE (D-084) | Reject. For an assessment instrument like a test, the instructor must either map the total score to CLOs or map each question to a CLO but not both.  This should prevent the issues with parent/child relationships |
| Q-06 | B | Critical | Answered — rejected; owner rule adopted; D-023; ratified by OIE (D-084) | Reject.  There should'nt be a parent/child relationship.  See Q-05. |
| Q-07 | B | High | Answered — accepted; D-024; ratified by OIE (D-084) | Accept |
| Q-08 | B | High | Answered — accepted; D-025; ratified by OIE (D-084); option (b) confirmed (Q-41, D-058) | Accept |
| Q-09 | B | High | Answered — accepted; D-026; ratified by OIE (D-084) | Accept |
| Q-10 | B | High | Answered — amended; D-027; ratified by OIE (D-084); precedence R-02 confirmed (Q-42, D-059) | Amend. Count an auto-assigned zero as a real zero. Exclude, and do not count : missing, excused, ungraded, withdrawn and the test student. |
| Q-11 | A | High | Answered — accepted; D-028; ratified by OIE (D-084) | Accept |
| Q-12 | A | High | Answered — accepted; D-029 | Accept |
| Q-13 | A | High | Answered — amended; D-030; R-04 approved (Q-48, D-065) | Amend. Some schools have quarters others have semesters.  DSU uses a mixture.  For example, we have a fall semester that runs 16 weeks and fall accelerated I and II sessions or terms that run 8 weeks each and overlap the 16 week fall term.  The same is true for Spring and Summer.  Allow for flexibility by having the admin define the terms, their codes, and their duration. |
| Q-14 | B | Critical | Answered — accepted; D-031; ratified by OIE (D-084) | Accept |
| Q-15 | B | High | Answered — accepted; D-032; ratified by OIE (D-084) | Accept |
| Q-16 | A | High | Answered — accepted; D-033 | Accept |
| Q-17 | A | High | Answered — accepted; D-034 | Accept |
| Q-18 | A | High | Answered — accepted; D-035; faculty-evaluation policy check pending | Accept |
| Q-19 | A | High | Answered — accepted; D-036 | Accept |
| Q-20 | A | Medium | Answered — accepted; D-037 | Accept |
| Q-21 | A | High | Answered — accepted; D-038 | Accept |
| Q-22 | B | Medium | Answered — accepted; D-039; ratified by OIE (D-084) | Accept |
| Q-23 | A | Medium | Answered — accepted; D-040 | Accept |
| Q-24 | D | Medium | Answered — accepted; D-041 | Accept |
| Q-25 | D | High | Answered — amended; D-042; R-05 approved (Q-48, D-065) | Amend.  DSU uses WS-Federation backed by ADFS federating with MicrosoftOnline (Entra ID/Microsoft 365). However, it not clear that DSU IT will allow a trust relationship to be established.  The intent is to establish a self-hosted OAuth/OIDC Server, such as Authentik.  For now, allow both local password and OAuth authentication. |
| Q-26 | D | High | Answered in part — amended; D-043; remainder answered (Q-45, D-062) | Amend.  The application will live on an existing server that uses DSU cloud tenancy. |
| Q-27 | D | Medium | Answered — amended; D-044 | Ammend.  No constraints on the technology stack; however, these are the ones the owner is familiar with.  The owner would like to have oversight.  If a different stack is more efficient, then ask for permision to use. |
| Q-28 | C | High | Answered — accepted; D-045; DSU IT action pending | Accept.  DSU may allow an LTI 1.3 registration only.  Nothing else. |
| Q-29 | C | Medium | Answered — information provided; accepted; D-046 | DSU has migrated to Canvas.  Many instructors are using the New Quiz; however, there are some that migrated their exams from Blackboard are defaulted to the Classical Quiz.  Currently, Canvas Outcomes and the Learning Mastery Gradebook are not used, but there are plans to use it program wide.  Rubrics are used on certain assignments, but mostly on group projects and presentations. Accept |
| Q-30 | C | High | Answered — amended; D-047; R-06 approved (Q-48, D-065) | Amend.  Watermark is very new at DSU and the Assessment office is still learning how it works.  Defer Watermark-specific packaging while retaining a general findings export |
| Q-31 | A | High | Answered — accepted; D-048; R-07 confirmed (Q-43, D-060) | Accept. CS will pilot the system.  While CS uses the ABET PLOs it is not yet ABET accredited.  The plan is to go for accreditation in 3 years |
| Q-32 | D | Medium | Answered — accepted; D-049 | Accept |
| Q-33 | D | Medium | Answered — accepted; D-050; records-schedule check pending | Accept |
| Q-34 | D | Medium | Answered — accepted; D-051; condition met (Q-44, D-061): bulk import in the MVP | Accept |
| Q-35 | D | Low | Answered — accepted; D-052 | Accept |
| Q-36 | A | Medium | Answered — accepted; D-053 | Accept |
| Q-37 | A | Medium | Answered — accepted; D-054 | Accept |
| Q-38 | D | High | Answered — accepted; D-055 | Accept |
| Q-39 | B | Medium | Answered — accepted; D-056; ratified by OIE (D-084) | Accept |
| Q-40 | B | Medium | Answered — accepted; D-057; ratified by OIE (D-084) | Accept |

**Status vocabulary.**

- **Answered — accepted / amended / rejected**: the owner's direction. It is recorded as the listed decision in `docs/DECISION_LOG.md`.
- **OIE ratification pending**: under Q-01, the Office of Institutional Effectiveness ratifies methodology and academic policy decisions. The owner's answer stands as the project's direction in the meantime.
- **Other "pending" notes** identify institutional actions or follow-up confirmations. They do not mean that the owner's answer is missing.

---

## Follow-Up Questions (v0.2)

These questions arise from applying the owner's answers and from review REV-001. They do not reopen Q-05, Q-06 or Q-30. The operational rules R-01 – R-07 are in `REQUIREMENTS_REVIEW.md` §13.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-41 | The Q-08 recommendation offered two options for rubrics with a nonzero minimum level: (b) min–max normalization, or (c) a per-rubric conversion table. Which applies? | Q-08, METH-04 | High | P2 approval | Owner (+ OIE) | (b) min–max. It needs no per-rubric configuration. |
| Q-42 | Confirm the exceptional-data precedence in R-02. In particular: (i) a numeric score, including an auto-assigned 0, takes precedence over a "missing" flag; (ii) withdrawn and excused status take precedence over a numeric score; (iii) excluded records are tallied by reason in metadata but never counted as observations; (iv) the unamended parts of Q-10 (pre-late-penalty scores, recorded attempt, totals not mappable, reopening) stand. | Q-10; REV-001 finding 04 | High | P2 approval | Owner (+ OIE) | Confirm as written. |
| Q-43 | For the CS pilot (ABET outcomes, not yet accredited): include the framework and the 1:1 adoption in the MVP, and move accreditation-organized calculation and reports to the first post-MVP release? | Q-31 | Medium | P7 | Owner | Yes (R-07). |
| Q-44 | How many CS sections are offered per term, including accelerated sessions? This settles whether CSV bulk section import is in the MVP. | Q-34 | Low | P7 | Owner | More than about 20 → MVP; otherwise post-MVP. |
| Q-45 | Remaining parts of Q-26: who operates and supports the application after delivery; backup RPO/RTO; expected users and sections at full deployment. | Q-26 | Medium | P4 | Owner + DSU IT | Provide estimates, even rough ones. |
| Q-46 | Group-graded rubrics (new issue METH-15): count one observation per student as recorded (flagged and disclosed), one per group, or exclude them? | Q-29 | High | P2 approval | Owner (+ OIE) | One per student, with group-graded instruments flagged and disclosed. Phase 2 will analyze the per-group option. |
| Q-47 | Which DSU office is the privacy authority (Registrar, General Counsel, or another)? Will the owner submit the small-population policy (R-03 and amendment SA-01) for its determination? | Q-02; REV-001 finding 03 | Critical | SRS finalization | Owner → institution | Identify the office and submit R-03 together with the proposed §4.1 amendment. |
| Q-48 | Approve the proposed operational rules R-01 (instrument selection mode), R-03 (small-population controls), R-04 (term/session/period model), R-05 (authentication) and R-06 (general export). Each may be approved, amended or rejected individually. | REV-001 findings 02, 03, 05, 06, 07 | High | SRS finalization | Owner | Approve as written. |

### Owner Answers to the Follow-Up Questions (v0.3)

| ID | Status | Owner answer (verbatim) |
|---|---|---|
| Q-41 | Answered — accepted; D-058; ratified by OIE (D-084) | Accept |
| Q-42 | Answered — accepted; D-059; ratified by OIE (D-084) | Accept as written |
| Q-43 | Answered — accepted; D-060 | Accept |
| Q-44 | Answered; D-061 (bulk import in the MVP) | About 50 sections |
| Q-45 | Answered; D-062 | Owner operates and supports. RPO is 4 months and RTO is one week.  About 20 users and 60 sections per term. |
| Q-46 | Answered — accepted; D-063; ratified by OIE (D-084) | Accept |
| Q-47 | Answered — determination received; D-064; details confirmed (Q-52, D-069) | I have confirmed with the authorized office that the small population policy is not to retain any data when k < 5. |
| Q-48 | Answered — accepted; D-065 (R-03 subject to D-064) | Accepted as written |

---

## Follow-Up Questions (v0.3)

These questions arise from the privacy determination (Q-47). The proposed application is in `REQUIREMENTS_REVIEW.md` §13.3.1 (PD-032).

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-49 | Confirm how the determination is applied: (i) *k* applies to each evidence dataset (one component in one section, at one version), counting valid observations after exclusions; a section with fewer than 5 students therefore retains nothing; (ii) *k* can never be set below 5 but may be raised; (iii) a dataset below *k* is processed in memory only and never written to the database, logs, backups or exports; (iv) a correction that brings a dataset below *k* withdraws it from current calculations; (v) approve the spec amendment SA-02, which replaces SA-01. If the office meant a different unit (for example, section enrollment), please say so. | Q-47 | Critical | SRS finalization | Owner (+ privacy office if unsure) | Confirm as written. |
| Q-50 | May the system keep a record that a dataset was withheld: the section, instrument, component and the reason "fewer than *k*", with no N and no scores? Without it, reports cannot tell withheld evidence from evidence never imported. | Q-47 | High | SRS finalization | Owner → privacy office | Ask the office. Keep the record if permitted. |
| Q-51 | For the audit trail, which office made the determination, on what date, and in what form (written or verbal)? | Q-47 | Low | Phase 1 approval | Owner | Record the office and date in the decision log. Keep a written confirmation on file outside the repository. |

### Owner Answers (v0.4)

| ID | Status | Owner answer (verbatim) |
|---|---|---|
| Q-49 | Answered — amended; D-066; remaining parts confirmed (Q-52, D-069) | k should be number of students.  If there are 10 students in the class but only 4 observations, then the observations should be included. |
| Q-50 | Answered — accepted; D-067 | Keep the record. |
| Q-51 | Answered in part; D-068 (date and form not stated) | Office of Assessment |

---

## Follow-Up Question (v0.4)

The Q-49 answer settled the unit of *k*. The other parts of Q-49 were not addressed, and the answer raises new details. The revised rule is in `REQUIREMENTS_REVIEW.md` §13.3.1 (v0.4).

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-52 | Confirm the details of the small-population rule: (a) "students" are the students in the imported data, excluding the Canvas Test Student and students identified as withdrawn; for a combined shell, the section group's total; (b) the student count is not stored, only the fact that the section meets *k*; (c) *k* can never be set below 5 but may be raised; (d) a section below *k* is processed in memory only and never written to the database, logs, backups or exports; (e) a correction that brings a section below *k* withdraws its evidence from current calculations; (f) R-03's display suppression still counts observations, so restricted viewers do not see a retained dataset with fewer than 5 observations (such as 4 of 10 students); (g) approve the revised SA-02 wording. | Q-49 | High | SRS finalization | Owner (+ Office of Assessment if unsure) | Confirm as written. |

**Owner answer (Q-52, verbatim):** "Accept as written". Status: Answered — accepted; D-069.

---

## Follow-Up Questions (v0.5) — Review REV-002

Review REV-002 found that three parts of the approved small-population rule (D-069) cannot be enforced as written. The proposals, with synthetic examples, are in `REQUIREMENTS_REVIEW.md` §13.3.2. Each answer would amend D-069.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-53 | When an accepted correction shows that a section has fewer than 5 students, what happens to its earlier evidence versions and to finalized snapshots that include it? (A) Purge all versions; reissue affected snapshots without the section (an exception to snapshot immutability); keep a non-identifying purge ledger that is replayed after any backup restore. (B) Purge only if the section never met 5; keep earlier versions if it fell below 5 later (for example, a late withdrawal). | REV-002-01; D-069(e) | High | SRS finalization | Owner + Office of Assessment | (A). It is the only option that fully meets "no data retained". The office must accept that old backups hold the data until they expire. |
| Q-54 | Fix *k* at 5 in the application (no Administrator setting; any future change by a new determination and an approved data migration), **and** store each retained section's student count (always 5 or more)? This reverses Q-52(b) and (c). Alternative: keep the setting, but apply a raised *k* only to new imports. | REV-002-02; D-069(b), (c) | High | SRS finalization | Owner | Fix *k* at 5 and store the count. |
| Q-55 | For anonymous imports (frequency CSV, manual entry), which contain no student rows: require the importer to declare the section's number of students, as an audited attestation; reject a declaration below the largest component N; use an administrative enrollment count instead where one exists; withhold the import if no count is available? | REV-002-03; D-066 | High | SRS finalization | Owner (+ Office of Assessment if unsure) | Yes. A false declaration cannot be detected; attestation and audit are the control. |

### Owner Answers (v0.6)

| ID | Status | Owner answer (verbatim) |
|---|---|---|
| Q-53 | Answered — Option A; D-070; backup lag accepted by the Office of Assessment (D-074) | A |
| Q-54 | Answered — accepted; D-071 | Accept |
| Q-55 | Answered — accepted; D-072 | Accept |

---

## Follow-Up Question (v0.7) — Review REV-003

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-56 | D-072 allows an "administrative enrollment count" to replace the importer's declaration for anonymous imports, but the count is undefined: no source, no timing, and withdrawn students not excluded. Remove that path, so that anonymous imports rely only on the importer's audited declaration of **eligible** students (with the definition shown on the form)? Alternatively, define an Administrator-entered eligible-student count per section (end-of-term roster minus withdrawals, attested). | REV-003-01; D-072 | High | SRS finalization | Owner | Remove the path (`REQUIREMENTS_REVIEW.md` §13.3.2 part D). |

**Owner answer (Q-56, verbatim):** "Accept". Status: Answered — accepted; D-073.

**Suggested next step (v0.8).** No owner questions remained open for the requirements analysis. *(v0.9: Q-57 and Q-58 are now open; see below.)* The Office of Assessment has accepted that backups may hold purged data until they expire (D-074). The owner continues the institutional actions: OIE ratification, the Canvas sandbox and LTI confirmation (Q-28), the faculty-evaluation policy check (Q-18), and the records-schedule check (Q-33).

---

## Follow-Up Questions (v0.9) — Review REV-005 (SRS)

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-57 | D-036 says "the owning-program Director" finalizes, but a course is owned by a **unit** (a department or college), not a program (CRS-001), and may be in several programs' curricula. Which Directors finalize and reopen a shared course's sections, and who acts when that role is vacant or the only eligible Director submitted the assessment? The same answer defines the "course-owning program" Directors who are full-detail viewers (D-035, BR-R09). | REV-005 SRS-001-02; D-035 – D-037 | High | SRS approval | Owner | **A (PD-037):** each course records one *responsible program*, set by an Administrator. Directors with manage scope over it (directly or through its department or college) finalize and reopen; if none can act, an Administrator finalizes. **B:** Directors with manage scope over the course's owning unit. |
| Q-58 | The approved diagnostic and warning thresholds are configurable (CAL-020, CAL-023, AMB-05), but no level is set. Make them institution-wide settings maintained by Administrators, audited, recorded with each result and kept in finalized snapshots? | REV-005 SRS-001-05; D-039 | Medium | SRS approval | Owner | Accept (PD-038). Per-program values can be added later if needed. |

**Q-57 example (synthetic).** CSC 201 is owned by the Department of Computing and is in the CS and Mathematics curricula.

- Under **A**, with CS as the responsible program, a CS Director finalizes CSC 201-01. A Mathematics Director cannot. If the only CS Director submitted CSC 201-01 as its instructor, an Administrator finalizes it.
- Under **B**, a Director with manage scope over the Department of Computing finalizes. A Director whose scope is only the CS program cannot, unless they are also given department scope.

A keeps D-036's program-based wording and works for program-scoped Directors, as in the CS pilot. B needs no new course attribute, but ties authority to department-level scope.

**Owner answer (Q-57, verbatim):** "Accept Option A". Status: Answered — accepted; D-076.

**Owner answer (Q-58, verbatim):** "Accept". Status: Answered — accepted; D-077.

No owner questions remain open for the SRS.

---

## Follow-Up Question (v0.10) — Review REV-006 (SRS)

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-59 | R-05 rule 5 makes Administrator MFA over OIDC a provider configuration requirement, so a misconfigured provider would let an Administrator in with one factor. Should the application also refuse an Administrator's OIDC sign-in unless the ID token asserts a second factor (an `amr` MFA value or a configured `acr` value)? | REV-006 SRS-002-02; D-065 | High | SRS approval | Owner | Accept (PD-039). Phase 3/4 confirms the provider emits the claim; if it cannot, the deployment demonstration (AC-02.12) remains the control. |

**Q-59 example (synthetic).** The provider's MFA policy is accidentally removed from the Administrators group. An Administrator signs in with a password only, and the token carries `amr: ["pwd"]`.

- **With PD-039:** the application refuses the sign-in and audits it.
- **Without it:** access is granted until the next configuration check under AC-02.12.

A Director signing in the same way is unaffected; the check applies only to users holding the Administrator role.

**Owner answer (Q-59, verbatim):** "I accept Q59." Status: Answered — accepted; D-078.

No owner questions remain open for the SRS.

---

## Follow-Up Question (v0.11) — Review REV-007 (SRS)

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-60 | The accepted Q-59 recommendation said that if the provider cannot emit an MFA claim, "the deployment demonstration remains the control". That can be read as allowing Administrators to sign in through OIDC without the claim. Should Administrator OIDC sign-in instead **always** be refused without an acceptable claim, with Administrators using local login and TOTP and the incompatibility reported to you? | REV-007 SRS-004-01; D-078 | High | SRS approval | Owner | Accept (PD-040). Administrators keep a working login (local with TOTP), so failing closed costs no access. |

**Q-60 example (synthetic).** The provider is configured to require MFA for the Administrators group, but its tokens carry no `amr` or `acr` value.

- **With PD-040:** every Administrator OIDC sign-in is refused and audited, the owner is told of the incompatibility, and Administrators sign in locally with TOTP.
- **Under the PD-039 wording:** sign-in could be allowed on the strength of the provider configuration alone, which the application cannot verify.

**Owner answer (Q-60, verbatim):** "Accept". Status: Answered — accepted; D-079.

No owner questions remain open for the SRS.

---

## Phase 2 Questions (v0.12) — Assessment Methodology

Background: `docs/methodology/ASSESSMENT_METHODOLOGY.md`.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-61 | Performance categories (STA-008) are desirable and post-MVP. The methodology defines their structure now (contiguous intervals on the 0 – 5 scale, inclusive lower bounds, computed from the exact distribution, versioned). Should the category **thresholds and labels** be set now, or deferred to OIE when STA-008 is scheduled? | Methodology §4.15; spec §5.15.2 | Low | Phase 2 approval | Owner (+ OIE) | **Defer** the thresholds to OIE. Approve the structure now. A candidate set (Exceeds ≥ 4.00; Meets 3.00 – < 4.00; Approaching 2.00 – < 3.00; Below < 2.00) is offered for discussion only. |
| Q-62 | Add two disclosures that change no calculation: (a) the share of an outcome's observations from dichotomous components (0.00 or 5.00 only), which drive "% ≥ threshold"; (b) each section's instruments and observation counts in course reports, with a note on section comparisons when instrument sets differ? | Methodology §4.3, §4.13; METH-12, METH-13 | Medium | Phase 2 approval | Owner | **Accept, in the MVP** as part of contribution analysis (CAL-022) and course reports (RPT-004). Both are small reporting additions. |

**Owner answer (Q-61, verbatim):** "Amend. OIE does not set the thresholds. a program director does. The thresholds should be configurable and updatable.  Updated thresholds should not change previous finalized findings.  Initial thresholds should be set per what you provided in the recommendation." Status: Answered — amended; D-081.

**Owner answer (Q-62, verbatim):** "Accept". Status: Answered — accepted; D-082.

---

## Phase 3 Questions (v0.13) — External Integration Feasibility

Background: `docs/integration/INTEGRATION_FEASIBILITY.md` (§5, §6, §8, §9).

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-63 | Quiz Student Analysis and rubric CSVs may list only students who attempted or were assessed, so they cannot always establish a section's eligible-student count (PRV-013, MR-11). How should eligibility be established for these imports? | Feasibility §5.1, §7 | High | Phase 3 approval | Owner | **Allow a Gradebook CSV uploaded in the same submission to supply the per-section eligible count** (a Canvas student-row file, processed in memory); otherwise the audited declaration. Count a performance file's own rows only when it lists all enrolled students. |
| Q-64 | Can export files containing **only fabricated students or the Canvas Test Student** be supplied (or the DSU IT sandbox obtained) to verify the documented file layouts (§8)? | Feasibility §8; AS-08 | High | Phase 7 (MVP finalization) | Owner (+ DSU IT) | Yes, before Phase 7. Never use exports with real students. |
| Q-65 | Which Watermark modules does DSU license? Does DSU use or plan Watermark's Canvas rubric collection, and if so, which system is the record for PLO results? | Feasibility §6 | Medium | Phase 4 | Owner (+ Watermark administrator) | Confirm with DSU's Watermark administrator. |
| Q-66 | Add to the general export (R-06, EXP-009): copy-ready plain-text blocks per PLO matching the Watermark P&SS fields, and a .txt rendering of the Markdown report (Markdown is not a listed Watermark attachment type)? | Feasibility §6 | Medium | Phase 3 approval | Owner | Accept, in the MVP. PDF stays post-MVP. |

**Owner answer (Q-63, verbatim):** "Amend. Allow instructor to indicate the per-section count instead of uploading a gradebook." Status: Answered — amended; D-086. The instructor declares each section's eligible-student count for quiz and rubric imports, under the anonymous-import declaration rules; no Gradebook CSV is required, and the file's rows are not used as the count (SRS v1.2 AC-13.13).

**Owner answer (Q-64, verbatim):** "Accept". Status: Answered — accepted; D-087. Owner action: supply test-only export files or sandbox access before Phase 7.

**Owner answer (Q-65, verbatim):** "Let's forget about Watermark at this time." Status: Answered — withdrawn; D-088.

**Owner answer (Q-66, verbatim):** "Amend.  see Q-65". Status: Answered — amended; D-088. No Watermark-oriented additions; the general export (R-06, EXP-009) is unchanged.

---

## Follow-Up Question (v0.15) — Review REV-012 (Integration)

Background: `docs/reviews/REV-012-INTEGRATION.md`, `docs/reviews/REV-012-RESPONSE.md`, `docs/integration/INTEGRATION_FEASIBILITY.md` §3.3, §5.3, §5.5, §5.6.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-67 | Approve PD-045? (a) **Quiz attempts:** the instructor states the quiz's Canvas scoring policy at upload; question-level evidence uses an unambiguous attempt ("keep latest": highest-numbered; "keep highest": highest total), and is declined for the whole quiz when the graded attempt is ambiguous (averaged scoring, unstated policy with multiple attempts, or tied highest attempts with different question scores); the overall score stays usable. (b) **SRS v1.3 alignment:** provenance rule for files without a section column (AC-13.5); formats and file pairs identified in Phase 3 and confirmed with test files before Phase 7, unconfirmed ones unsupported in the MVP (AC-13.8, AC-13.9); quiz and rubric files listed under "Files in". | REV-012 INT-001-02, -04, -05, -06 | High | Phase 3 approval | Owner | **Accept.** (a) never guesses which attempt was graded, so MR-08 holds wherever question-level evidence is accepted. Excluding only the ambiguous students would leave a selected subset of the class. (b) aligns the SRS with D-087 instead of claiming Phase 3 confirmed formats it could not observe. |

**Owner answer (Q-67, verbatim):** "Accept". Status: Answered — accepted; D-089. PD-045 approved; SRS v1.3 approved.

---

## Follow-Up Question (v0.16) — Review REV-014 (Integration)

Background: `docs/reviews/REV-014-INTEGRATION.md` §6, `docs/reviews/REV-014-RESPONSE.md`.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-68 | Confirm SRS v1.4? It adds AC-13.14, which tests the D-089 attempt rule, with no new behaviour. The cases: tied (5, 0)/(0, 5) attempts declined under "keep highest"; attempt 2 used under "keep latest"; the other declines; the overall score still usable. It also aligns the Appendix A note for IMP-005 with AC-13.9. | REV-014 §6; REV-013 INT-002-02, -03 | Low | Phase 3 approval | Owner | **Confirm.** The changes make an approved decision testable. The reviewer asked that you confirm them explicitly, rather than have the development agent treat them as covered by D-089. |

**Owner answer (Q-68, verbatim):** "I confirm Q-68". Status: Answered — confirmed; D-090. SRS v1.4 approved.

---

## Phase 4 Questions (v0.17) — System Architecture

Background: `docs/architecture/ARCHITECTURE.md` (§8, §12, §17, §21) and `docs/decisions/ADR-001` – `ADR-011`.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-69 | **Server environment.** For the existing DSU cloud server, please confirm:<br/>(a) the operating system, and whether Docker is permitted;<br/>(b) the hostname, and whether TLS certificates come from DSU or from ACME (Let's Encrypt);<br/>(c) whether the tenancy provides disk encryption;<br/>(d) an off-server location for encrypted backups and the purge-ledger mirror;<br/>(e) whether the server can reach the Authentik instance. | ADR-009, ADR-010; NFR-SEC-002, NFR-ARC-005 | Medium | Phase 7 | Owner (+ DSU IT) | Linux with Docker; ACME if publicly reachable, otherwise a DSU certificate behind nginx; tenancy disk encryption; DSU-managed storage for backups. |
| Q-70 | Approve PD-046?<br/>(a) **ADR-003:** files containing student rows are sanitized in the browser; the server accepts only anonymous evidence payloads and has no file-upload endpoint; AC-13.11 and AC-13.12 are reworded (`ARCHITECTURE.md` §8.4).<br/>(b) **TypeScript** for the React frontend and **Docker Compose** for deployment, as stack details within D-044.<br/>(c) Session timeouts of 30 minutes idle and 12 hours absolute. | D-041, D-044; ADR-002, ADR-003, ADR-007 | High | Phase 4 approval | Owner | **Accept.** (a) Identifiers never reach the server. This removes the hardest AC-13.11 controls (spooling, swap, crash dumps), and the server's file-parsing attack surface. The trust trade-off equals the approved manual-entry declaration (AS-07). (b) Type checking for privacy-critical adapter code; one-command deploy, restore and rollback for a single operator. (c) Suits infrequent users. |

**Owner answer (Q-70, verbatim):** "Accept". Status: Answered — accepted; D-093. SRS amended to v1.5 (AC-13.11, AC-13.12).

**Owner answer (Q-69, verbatim):** "The OS is Redhad linux.  I want the application and all its components in Docker containers.  I have a domain and TLS certificate that application can use and will be behind a reverse nginx proxy.  I would like to set up a deployment server with a self-signed TLS certificate; however, you may suggest something better. The tenant does not have disk encryption, but you may use a Docker container with that capability.  The Authentik server will need to sit, for now, in the same physical server as this application." Status: Answered; D-094. Item (d), off-server backup storage, was not answered and is carried into Q-71.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-71 | **Remaining deployment choices:**<br/>(a) an off-server location for encrypted backups and the purge-ledger mirror;<br/>(b) database encryption key placement: **A**, a key file on the host (unattended restarts), or **B**, supplied by the operator at each start (stronger, but every reboot needs the operator);<br/>(c) whether the TLS certificate covers a second hostname for Authentik (wildcard or SAN);<br/>(d) the staging certificate for the internal-only server (D-095): the owner's wildcard on a subdomain, DSU's internal CA, Let's Encrypt with DNS-01, or a private CA, rather than a bare self-signed certificate. | D-094, D-095; `ARCHITECTURE.md` §17.2, §17.3; ADR-009, ADR-010, ADR-012 | Medium | Phase 7 | Owner (+ DSU IT) | (a) Any DSU-managed storage outside this server. (b) **A.** (c) If not, a certificate for `auth.<domain>` is needed. (d) The wildcard if available, otherwise DSU's internal CA, otherwise DNS-01. |

**Owner answer (Q-71, verbatim):** "a) backups will be hosted on my OneDrive. b) got with A.  I need an unattended restart. c) authentik will be on the same hostname behind a reverse proxy. d)I don't understand what you are asking for this part." Status: (a) – (c) answered; D-096. (d) restated in plain terms as Q-72 (b).

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-72 | (a) Which OneDrive holds the backups: your DSU Microsoft 365 account, a personal account, or a dedicated one? If it is DSU's, will DSU IT allow rclone (the backup upload tool) to connect to it?<br/>(b) The staging server needs its own TLS certificate. Is your certificate a **wildcard**, issued for `*.<domain>`? If not, does DSU IT issue certificates for internal servers? | D-095, D-096; `ARCHITECTURE.md` §17.2, §17.4 | Medium | Setting up staging (b) and production backups (a) | Owner (+ DSU IT) | (a) A DSU OneDrive used only for these backups, ideally under a dedicated account. The upload tool's access then cannot reach your other files if the server is compromised. Confirm that DSU IT allows the connection. (b) If wildcard, reuse it for `staging.<domain>`; otherwise ask DSU IT for an internal certificate. |

**Owner answer (Q-72, verbatim):** "a) it my microsoft 365 account.  b) DSU IT will not issue a test cert.  So make it a wildcard account." Status: Answered; D-097.

- **(a)** Backups go to the owner's DSU Microsoft 365 OneDrive. The rclone token's access to the owner's whole OneDrive is mitigated where possible and otherwise accepted. Whether DSU's tenant allows rclone is checked during staging setup; the fallback is a scheduled manual copy.
- **(b)** Read as: staging uses the owner's wildcard certificate (`*.<domain>`) on `staging.<domain>`. If the current certificate is not a wildcard, one is obtained before staging is set up.

---

## Follow-Up Question (v0.21) — Review REV-015 (Architecture)

Background: `docs/reviews/REV-015-ARCHITECTURE.md`, `docs/reviews/REV-015-RESPONSE.md`, `docs/architecture/ARCHITECTURE.md` §17.2, §17.3.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-73 | (a) **Authentik's live database.** Encrypt Authentik's PostgreSQL data with a LUKS-encrypted volume on the host, unlocked automatically at boot with a key file? This is a small piece of host setup outside Docker; PostgreSQL and Authentik stay in containers. The alternative is an approved exception to NFR-SEC-002 for Authentik's data.<br/>(b) **Authentik's address.** Move Authentik from `https://<domain>/auth/` to its own subdomain `https://auth.<domain>/`? Your wildcard certificate covers it, and the browser then isolates Authentik from the application. The alternative is keeping the single hostname, explicitly accepting that a flaw in either system's pages could act on the other. This would amend D-096 (c). | REV-015 ARCH-001-01, ARCH-001-04 | High | Phase 4 approval | Owner | **(a) Accept.** Authentik holds sign-in identities and MFA enrolment, and a key-file unlock keeps restarts unattended. **(b) Accept.** With the wildcard certificate it costs only a DNS entry, gives a real browser boundary, and avoids the less-tested subpath setup. |

**Owner answer (Q-73, verbatim):** "a) Accept  b) Authentik will be hosted on https://pemacs.app/auth". Status: Answered; D-098.

- **(a)** Authentik's database is placed on a LUKS-encrypted volume.
- **(b)** The separate subdomain is not adopted. Authentik stays on the application's hostname, so the shared-origin risk is explicitly accepted and tested on staging. The application is taken to be at `https://pemacs.app/`.

---

## Follow-Up Question (v0.22) — Review REV-017 (Architecture)

Background: `docs/reviews/REV-017-ARCHITECTURE.md`, `docs/reviews/REV-017-RESPONSE.md`, `docs/architecture/ARCHITECTURE.md` §9.1.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-74 | **Where the purge ledger lives if DSU blocks rclone.** When a correction shows a section has fewer than 5 students, a small record of the purge must be stored off-server, somewhere **the server itself can read back and check**. A file you copy by hand cannot be verified (REV-017).<br/>(a) Make working rclone access to the OneDrive backup folder a **go-live prerequisite**, tested on staging first?<br/>(b) If DSU's Microsoft 365 settings block rclone, where should the purge record live instead: an **SFTP folder on another DSU server**, such as the staging server, reached with an SSH key, or another location you name? | REV-017 ARCH-003-02, -03; D-096, D-097 | High | Phase 4 approval (a); before go-live (b) | Owner (+ DSU IT) | **(a) Accept.** **(b) An SFTP folder on the staging server or another DSU server,** if production can reach it. It needs no Microsoft approval, and the server verifies it directly. Only small, encrypted, non-identifying records go there. Backups stay on OneDrive, by hand if necessary (D-097). |

**Owner answer (Q-74, verbatim):** "a) No.  Backup will be addressed at a later time.  Backup should not stop the app from deployment. b) Amend. The staging server cannot be reached from the outsinde.  So, that will not be possible. Put that as will To be determined." Status: Answered; D-099. The off-server location is to be determined. Until then, backups and the purge ledger stay on the host. An off-server destination is needed within 4 months of go-live for NFR-ARC-005. *(Corrected by REV-018: a host lost before that destination exists has no recovery point, so NFR-ARC-005 is not met in the meantime; see Q-75.)*

---

## Follow-Up Question (v0.23) — Review REV-018 (Architecture)

Background: `docs/reviews/REV-018-ARCHITECTURE.md`, `docs/reviews/REV-018-RESPONSE.md`, `docs/architecture/ARCHITECTURE.md` §17.4.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-75 | **What happens if the server is lost before off-server backups exist.** The approved requirement NFR-ARC-005 says at most 4 months of data may be lost, and the system can be restored within 1 week. Until backups leave the server, losing the server loses **everything**, including Authentik's accounts. That is true on day 1 as much as on day 100, so the requirement is not met in that period, however soon backups are added.<br/>(a) Grant a **temporary, documented exception**: NFR-ARC-005 applies from the day an off-server backup is in place, and until then you accept the risk of total loss if the server fails?<br/>(b) If (a), should the exception **end by a set date**, for example 4 months after go-live?<br/>(c) The alternative is to keep NFR-ARC-005 from go-live, which makes an off-server backup a deployment prerequisite and reverses D-099 (a). | REV-018 ARCH-004-01; D-062, D-099; NFR-ARC-005, AC-35.1 | High | Phase 4 approval | Owner | **(a) Accept**, consistent with D-099. **(b) Yes, 4 months after go-live,** so the exception cannot become permanent by default. On acceptance, SRS v1.6 records the exception in NFR-ARC-005 and AC-35.1. |

**Status (Q-75):** Superseded by Q-76 (D-100). The owner proposed having the staging server pull backups, which meets NFR-ARC-005 once working. Q-76 (d) applies the exception only if the pull is not working at go-live, until it is; no end date was set.

---

## Follow-Up Question (v0.24) — Owner Proposal: Staging Pulls Backups

Background: owner proposal, 2026-11-29: "How about setting up up the stagging server to pull backups nightly." `docs/architecture/ARCHITECTURE.md` §9.1, §17.4.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-76 | **Off-server backups by having the staging server pull them.** Staging connects out to production over SSH, pulls the purge records about every 15 minutes and the encrypted nightly backups after them, and leaves a signed receipt so production knows the records arrived.<br/>(a) Can staging open SSH connections to the production server?<br/>(b) May staging store encrypted production backups that it never decrypts or restores (amending D-095's synthetic-only rule for staging)?<br/>(c) Is disk space on staging for about 14 nightly plus some monthly copies acceptable, with retention set later?<br/>(d) Keep backups from blocking deployment: if the pull is not working at go-live, the Q-75 exception applies until it is? | Owner proposal; Q-75; REV-018 ARCH-004-01; D-095, D-099 | High | Phase 4 approval | Owner (+ DSU IT for (a)) | (a) needed; (b) yes, ciphertext only; (c) yes; (d) yes |

**Owner answer (Q-76, verbatim):** "a) yes b) yes c) fine d) yes, go ahead" Status: Answered; D-100. Applied in `ARCHITECTURE.md` v0.12, ADR-009, ADR-010 and SRS v1.6 (AC-35.1).

---

## Phase 5 Question (v0.25) — Database Design

Background: `docs/database/DATABASE_DESIGN.md` §7.2, §8.1, §12.2.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-77 | (a) **Reopened sections.** While a finalized section is reopened for a correction, do official results keep using its last finalized version until it is finalized again, or does the section drop out of official results meanwhile?<br/>(b) **Free text on purged sections.** When the small-population purge removes a section's evidence, should the findings and return comments recorded on that section be deleted with it, since they may quote its statistics? Program-level findings on a reissued snapshot would be relinked to the new snapshot and flagged for their authors to review.<br/>(c) **MySQL binary log.** Turn the binary log off, amending architecture §17.3? It would otherwise keep copies of purged evidence and of imported values. Nothing uses it: there is no replication, and backups are nightly dumps. | Phase 5 database design; AC-27.4; BR-R08, AC-16.5; ADR-012 | Medium | Phase 5 approval | Owner | (a) **Keep the last finalized version** until re-finalized: AC-27.4 retains it, and results do not change while a correction is in progress. (b) **Yes, delete them,** and flag relinked program-level findings. (c) **Yes, turn it off.** |

**Owner answer (Q-77, verbatim):** "Q-77: a) Accept b) Accept c) Accept" Status: Answered; D-103. Applied in `DATABASE_DESIGN.md` v0.2, architecture v1.1 (§17.3) and ADR-012.

## Follow-Up Question (v0.26) — Review REV-020 (Database)

Background: `docs/database/DATABASE_DESIGN.md` v0.3 §7.3; `docs/reviews/REV-020-RESPONSE.md` §3.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-78 | **Findings that cover a purged section without being recorded on it.** D-103 (b) deletes findings recorded on the section and flags program findings on a reissued snapshot. Findings at course or CLO level for the section's term, and PLO or program findings on preliminary results for a period that includes the term, can also quote the section's statistics: for a single-section course, the course mean *is* the section mean. When a section is purged, should these findings be (A) kept and flagged `needs_review`, (B) deleted, or (C) left unchanged? | REV-020 DB-001-02; BR-R08, AC-16.5; D-103 (b) | Medium | Phase 5 approval | Owner | **(A) Flag them,** consistent with D-103 (b). They interpret more than the section, so deleting them would lose work; the flag asks the author to remove any quoted statistic. Like D-103 (b), it relies on the author. |

**Owner answer (Q-78, verbatim):** "Q-78: Option A" Status: Answered; D-104. Applied in `DATABASE_DESIGN.md` v0.4 (§7.2, §7.3).

## Follow-Up Question (v0.28) — Review REV-021 (Database)

Background: `docs/database/DATABASE_DESIGN.md` v0.5 §7.3; `docs/reviews/REV-021-RESPONSE.md` §2.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-79 | **Retained findings that quote a purged section.** D-103 (b) and D-104 keep some findings when a section's evidence is purged and flag them `needs_review`, but their text can still quote the section's mean or N, which AC-16.5 forbids any table to hold. Should the purge (A) **clear the text**, keeping each flagged finding's record (author, scope, links, dates) with a fixed notice asking the author to rewrite it; (B) keep the text under an **exception to AC-16.5**, visible only to its author and Administrators until reviewed and cleared automatically after a set time; or (C) **automatically redact** the section's own figures from the text? | REV-021 DB-002-01; BR-R08, AC-16.5; D-103 (b), D-104 | High | Phase 5 approval | Owner | **(A).** It satisfies AC-16.5 as written and is testable. (B) changes an approved requirement and keeps the values stored. (C) is unreliable: one figure can be written many ways, and short numbers appear in unrelated text. |

**Owner answer (Q-79, verbatim):** "Q-79: Option A" Status: Answered; D-105. Applied in `DATABASE_DESIGN.md` v0.6 (§7.2, §7.3, §15).

## Phase 6 Questions (v0.30) — User Interface and Workflow Design

Background: `docs/workflows/UI_WORKFLOW_DESIGN.md` v0.1 §15.3, §21.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-80 | **Terminology and name.** (a) Should the interface say "PLO" (the specification's term) or "SLO" (DSU's usual term, per the glossary)? (b) What application name should the header show? The domain is `pemacs.app`. | Phase 6 UI design; glossary | Low | Phase 6 approval | Owner | (a) **"PLO"**, with the help text "also called SLO at DSU", so the interface matches every project document. (b) The owner's choice: a short name for the header and a full name for the browser title. |
| Q-81 | **Absolute session timeout and WCAG 2.2.1.** The approved 12-hour absolute timeout (D-093) cannot be extended by the user. WCAG 2.2.1 permits that only for limits of 20 hours or more, or where the limit is essential. Keep 12 hours, with a 15-minute warning and drafts saved on the server, as a documented conformance exception; or raise the absolute limit to 20 hours? | Phase 6 UI design §15.3; D-093; NFR-USA-004 | Medium | Phase 6 approval | Owner | **Keep 12 hours** and document the exception. Saved work survives signing in again, so the practical effect is small; a longer session weakens security for every user. |

**Owner answer (Q-80 and Q-81, verbatim):** "Q-80: a) Accept. b) Argos for short and Argos Program Assessment for browser title. Q-81: Accept" Status: Answered; D-108 (Q-80), D-109 (Q-81). Applied in `UI_WORKFLOW_DESIGN.md` v0.2 (§4.1, §15.1, §15.3, §21).

## Phase 7 Questions (v0.32) — Implementation Planning

Background: `docs/implementation/IMPLEMENTATION_PLAN.md` v0.1 §2.3, §11.2, §14.

| ID | Question | Arises from | Priority | Needed before | Answered by | Recommendation |
|---|---|---|---|---|---|---|
| Q-82 | **Canvas test files are late.** D-087 required test-only Canvas export files before Phase 7, to confirm the file layouts before the MVP is finalized, and none has been supplied. Strictly, D-087 and D-091 would now leave no Canvas format in the MVP. Should the confirmation deadline move (A) to before each Canvas adapter is built in Phase 8 (I-11), with any format still unconfirmed when the MVP is otherwise complete moved to v1.1; (B) to before Phase 7 approval, holding the plan until the files arrive; or (C) should Canvas files be dropped from the MVP? | D-087, D-091; integration feasibility §5.6, §8 | High | Phase 7 approval | Owner | **(A).** The MVP does not depend on Canvas files (the standardized CSV and manual entry satisfy spec MVP item 6), and each adapter is built only against a confirmed layout, which is what D-087 protects. |
| Q-83 | **Working authorization for Phase 8.** (a) May the development agent commit to, and push, its own increment branches during Phase 8 without asking each time, with merges into `main` still requiring the owner's approval of each increment? (b) May CI run on GitHub Actions, on the existing repository, with code and synthetic data only? | `CLAUDE.md` (commit authorization); plan §6.4, §11.2 | Medium | Phase 8 start | Owner | (a) **Yes**, limited to increment branches: never `main`, never a force-push, never real data or secrets. (b) **Yes.** |

**Owner answer (Q-82 and Q-83, verbatim):** "Q-82: A Q-83: yes to both" Status: Answered; D-112 (Q-82), D-113 (Q-83). Applied in `IMPLEMENTATION_PLAN.md` v0.2.
