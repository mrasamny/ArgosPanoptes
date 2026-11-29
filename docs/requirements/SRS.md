# Software Requirements Specification — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/SRS.md` |
| Version | 1.6 (approved; amended by D-082, D-086, D-089, D-090, D-093 and D-100) |
| Date | 2026-11-27 (v0.1); 2026-11-28 (v0.2 – v0.4, v1.0 – v1.4); 2026-11-29 (v1.5, v1.6) |
| Phase | Phase 1 — Requirements Analysis (final deliverable) |
| Author | Claude Code (development agent) |
| Baseline | `PROJECT_SPECIFICATION.md` as amended (SA-02, §5.10); decisions D-001 – D-082, D-086, D-089, D-090, D-093, D-100; requirements analysis approved (D-075); SRS approved (D-080); amended by D-082, D-086, D-089, D-090, D-093 and D-100 |
| Status | **Approved by the owner (D-080), 2026-11-28.** Phase 1 is complete. Changes now require owner approval. |

## 1. Introduction

### 1.1 Purpose

This SRS states what the Academic Program Assessment System must do for its first production release (the MVP) and what later releases must be able to accommodate. It is the reference for:

- the methodology design (Phase 2);
- the integration feasibility study (Phase 3);
- the architecture, database and workflow design (Phases 4 – 6);
- implementation planning, testing and acceptance (Phases 7 – 9).

### 1.2 Scope

The system collects anonymous assessment evidence from course sections and maps it to course learning outcomes (CLOs), program learning outcomes (PLOs) and accreditation outcomes. It calculates attainment from distinct evidence, analyzes and reports results, and records findings for institutional assessment reporting at Delaware State University (DSU).

It is not:

- a student information system;
- a curriculum management system;
- a corrective-action or closing-the-loop tool;
- a replacement for Watermark.

The out-of-scope items are listed in §2.6.

The MVP serves the **Computer Science pilot**: about 50 sections and 20 users per term (D-061, D-062). CS uses the ABET outcomes as its PLOs (D-048, D-060).

### 1.3 Definitions

Terms are defined in `docs/GLOSSARY.md`. Abbreviations used here:

| Term | Meaning |
|---|---|
| N | Number of valid observations |
| T | Sum of normalized observation values |
| *k* | The small-population threshold, fixed at 5 students (D-071) |
| MVP | The first production release |

### 1.4 References

| Document | Role |
|---|---|
| `docs/PROJECT_SPECIFICATION.md` | The owner's specification, as amended |
| `docs/DECISION_LOG.md` | Approved decisions D-001 – D-082 and proposals |
| `docs/requirements/REQUIREMENTS_REVIEW.md` v0.9 | The approved analysis, including the operational rules R-01 – R-07 (§13) and the small-population rule (§13.3.1 – §13.3.2) |
| `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` v0.10 | The approved requirements catalogue |
| `docs/requirements/OPEN_QUESTIONS.md` v0.8 | The owner's verbatim answers |
| `docs/requirements/TRACEABILITY_MATRIX.md` | Requirement → source → user story → acceptance criteria → verification |
| `docs/reviews/` | Independent reviews REV-001 – REV-007 and responses |

### 1.5 Conventions

- **Requirement identifiers** are those of the approved catalogue (for example, `CAL-008`). They are now baselined: they will not be renumbered. New requirements receive the next free number in their area.
- **Normative text.** In the catalogue and this SRS, a class **M** requirement is mandatory ("shall"), class **D** is desirable ("should"), class **F** must be accommodated by the architecture but is not built, **X** is excluded and **R** was rejected by the owner.
- **The catalogue is the authoritative requirement text.** This SRS does not restate every requirement. It adds the context, business rules, user stories and acceptance criteria that make the requirements testable. Where this SRS and the catalogue differ, the catalogue governs, and the difference is a defect to be reported.
- **User stories** are numbered `US-nn`. Their acceptance criteria are numbered `AC-nn.m` and written as *Given / When / Then*.
- **All data in examples is synthetic.** Course numbers and term codes are illustrative.

## 2. Overall Description

### 2.1 Product Perspective

The system is a standalone web application. It depends on no other system to calculate results.

| External system | Relationship | Status |
|---|---|---|
| Canvas LMS | Source of instruments and scores, through **file export and import** in the MVP. DSU permits only an LTI 1.3 registration: no REST developer key and no personal access tokens (D-045). Whether LTI 1.3 is useful is established in Phase 3. | MVP: files only |
| OIDC provider (for example, a self-hosted Authentik) | Optional external authentication. Local accounts are also supported (D-042, R-05). | MVP |
| Watermark | Receives findings manually, by copy and paste or upload of the general export. No integration (D-047). | Future |
| DSU SIS | None. No automated section import (SCT-008). | Future |

### 2.2 User Classes

| Role | Scope | Typical tasks | Frequency |
|---|---|---|---|
| **Administrator** | Institution | Users, roles, terms, units, programs, frameworks, configuration, audit, reopening | Occasional |
| **Director** (manage) | Program, department or college | Curriculum, PLOs, CLOs, mappings, sections, review and finalization, program reports, findings | Each term |
| **Director** (read-only) | As granted | Reading results of other programs' courses at course level | Occasional |
| **Instructor** | Section | Import evidence, map components, preview, submit, findings | Once per term per section |
| **Read-only stakeholder** (dean, OIE, accreditation liaison) | As granted, read-only | Reading reports | Occasional |

A user may hold several roles. Scope is (role, scope type, access ∈ {manage, read-only}) (D-034). No other primary roles exist (X-010).

Most users are **infrequent users**: an instructor may use the system once a term. The interface must be self-explanatory (NFR-USA-001).

### 2.3 Operating Environment

- Hosted on an existing server in DSU's cloud tenancy (D-043).
- Operated and supported by the owner after delivery (D-062).
- Backups: RPO 4 months, RTO 1 week (D-062).
- Sizing: about 20 users and 60 sections per term. The design must not preclude university-wide use (NFR-PRF-001).
- Current versions of mainstream desktop browsers. The system must remain usable on tablets.

### 2.4 Design and Implementation Constraints

| Constraint | Source |
|---|---|
| No persistent student-linked information of any kind | Spec §4.1; D-004; PRV-001 – PRV-005 |
| No evidence retained from sections with fewer than 5 students | Spec §4.1 (SA-02); D-064 – D-073 |
| Modular monolith; evidence separate from mappings; one reusable calculation engine | `CLAUDE.md`; NFR-ARC-001; CAL-016 |
| Exact (rational or decimal) arithmetic; rounding only for presentation | D-057; CAL-014 |
| Historical reproducibility of finalized results, except the approved privacy purge | D-055; D-070 |
| Canvas: LTI 1.3 only; no REST key; no personal tokens | D-045 |
| Technology stack: no constraint, but the owner is familiar with Python/Flask, React and MySQL, and any other stack needs the owner's permission | D-044; NFR-ARC-006 |
| WCAG 2.2 Level AA | NFR-USA-004 |
| Synthetic data only during development and testing | `CLAUDE.md`; D-016 |

### 2.5 Assumptions and Dependencies

| ID | Assumption or dependency | Effect if false | Owner of action |
|---|---|---|---|
| AS-01 | The Canvas gradebook CSV export provides per-student scores, statuses and maximum scores, enough to apply R-02 | IMP-004 needs another file format; Phase 3 checks it | Phase 3 (documentation); test-only files before Phase 7 (D-087) |
| AS-02 | Canvas exports of New and Classic Quizzes provide question-level scores in some exportable form | Items mode (R-01) may be limited to manual or standardized-CSV entry for some quizzes | Phase 3 (documentation); test-only files before Phase 7 (D-087) |
| AS-03 | LTI 1.3 is not required for the MVP | — | — |
| AS-04 | Methodology decisions are ratified by OIE without material change | Phase 2 rework | Owner → OIE (D-018) |
| AS-05 | Section-level visibility (D-035) is consistent with DSU's faculty-evaluation policy | RPT-017 rules change | Owner → Academic Affairs |
| AS-06 | The DSU records schedule permits the 10-year retention (D-050) | NFR-OPS-002 changes | Owner → Records management |
| AS-07 | Instructors truthfully declare eligible-student counts for anonymous imports | Small-section data could be retained; documented residual risk (D-072, D-073) | Accepted |
| AS-08 | A DSU IT Canvas sandbox with fabricated students will be available for Phase 3 | Phase 3 relies on documentation and owner-supplied synthetic exports | Owner → DSU IT |
| AS-09 | The configurable thresholds (diagnostic difference, low-N marker, instrument and course contribution warnings) are institution-wide settings maintained by Administrators. Changes are audited, and each result records the values it used. | Program-level values would need program settings and precedence rules | **Confirmed by the owner (Q-58, D-077).** Now a decision, not an assumption. |

### 2.6 Out of Scope

X-001 – X-010 in the catalogue:

- student records and student-level or cohort attainment;
- SIS and curriculum-management functionality;
- corrective-action planning and closing the loop;
- replacing Watermark;
- a full assessment-plan module;
- storing student work;
- unjustified inferential statistics;
- additional primary roles.

Rejected by the owner (class R):

- granularity guidance (CMP-009);
- the equal-weighted-instrument diagnostic (CAL-021);
- overlap detection across mapping paths (CAL-024), which D-022 makes unnecessary.

### 2.7 Release Scope

| Release | Contents |
|---|---|
| **MVP** | All class M and D requirements whose MVP column is *Yes* or *Partial* (the partial scope is stated in the catalogue) |
| **First post-MVP release (candidate)** | Multi-term aggregation and trends (CAL-012, RPT-009); accreditation-organized calculation and reports (CAL-011, RPT-008); cross-term mapping reuse (CMP-007); grouped components (CMP-003); Excel and PDF; additional visualizations; email notifications; self-service password reset; LTI 1.3, if Phase 3 supports it |
| **Future** | Class F requirements |

The MVP is finalized in Phase 7, after Phase 3 establishes Canvas feasibility.

## 3. Business Rules

These rules are approved. They are stated once here and referenced by the stories in §4. The full rules and worked examples are in the referenced sections of `REQUIREMENTS_REVIEW.md`.

| ID | Rule | Source |
|---|---|---|
| BR-R01 | **Normalization.** A component score is normalized as raw / max × 5. For a rubric whose lowest level is above zero: (score − min) / (max − min) × 5. Normalized values are capped at 5.00 and floored at 0.00; both events are counted, and raw values are stored uncapped. A component with a zero or missing maximum is rejected. Non-numeric grades are excluded unless an approved conversion exists. | D-025, D-026, D-058 |
| BR-R02 | **Exceptional data precedence**, first match wins: Test Student → withdrawn → excused → *numeric score present (including an auto-assigned 0) = valid* → missing → ungraded → no score. Exclusions are tallied by reason. Pre-late-penalty scores are used where available; the attempt Canvas records as the grade is used. Course and assignment-group totals are not mappable. | D-027, D-059; R-02 (§13.4) |
| BR-R03 | **Exclusive selection mode.** For each instrument in a section, either exactly one total-level component or any item-level components are mapped to CLOs, never both. | D-022, D-023, D-065; R-01 (§13.2) |
| BR-R04 | **Distinct evidence.** An outcome's attainment is ΣT / ΣN over the distinct eligible evidence datasets that reach it. A dataset reaching the outcome through several mapping paths is counted once. PLO attainment is never an average of CLO results. | D-003; CAL-008, CAL-009 |
| BR-R05 | **Official eligibility.** Only finalized section assessments, curriculum and mappings effective in the section's term, and direct evidence contribute to official attainment. | D-028, D-031 |
| BR-R06 | **Terms.** Terms and sessions are Administrator-defined, may overlap, and are ordered by an assigned sequence. Sessions inherit their parent term's sequence and versions. Periods are explicit sets of terms, never date ranges. | D-030, D-065; R-04 (§13.5) |
| BR-R07 | **Small populations (retention).** A section (or section group) with fewer than 5 eligible students retains no evidence; a record of the withheld evidence is kept, without counts or scores. Eligible students exclude the Test Student and identified withdrawn students. Gradebook CSV imports count rows in memory. Canvas quiz and rubric exports (D-086) and anonymous imports require the importer's audited declaration of eligible students, which must not be below the largest component N. With no declaration, the evidence is withheld. A retained section's student count is stored. *k* is fixed at 5. | D-064, D-066, D-067, D-069, D-071 – D-073, D-086; §13.3.1 – §13.3.2 |
| BR-R08 | **Small populations (correction).** An accepted correction that establishes fewer than 5 eligible students purges all evidence versions of the section and the statistics derived from them. Affected finalized snapshots are reissued without the section. A non-identifying purge ledger is replayed after any backup restore. | D-070, D-074; §13.3.2 part A |
| BR-R09 | **Small populations (display).** Full-detail viewers (the section's instructors, Directors with manage scope over the course's responsible program, Administrators) see retained datasets with fewer than 5 observations, with a badge. Restricted viewers (everyone else) see course × term as their smallest unit; units with fewer than 5 observations are suppressed, with complementary suppression across disjoint units, including term units. | D-035, D-053, D-065, D-076; R-03 (§13.3) |
| BR-R10 | **Statistics.** Population SD; Hyndman–Fan type 7 quantiles; thresholds inclusive (≥); half-up rounding to 2 decimals for display; exact comparisons. Pooled distribution means equal official attainment exactly. Observations are never presented as unique students. | D-057; STA-002 – STA-005 |
| BR-R11 | **Targets.** Three measures: mean target (default 3.50), observation threshold (default 3.00) and percentage target (default 75% of observations at or above the threshold). Precedence: institution → program → outcome. | D-039 |
| BR-R12 | **Diagnostic.** The equal-weighted CLO diagnostic for a PLO is the unweighted mean of the course-level pooled attainment of each mapped CLO with at least one valid observation in the period. It is reported with "*n* of *m* mapped CLOs assessed", each CLO's N, and a low-N marker for CLOs whose N is below a configurable threshold (default 10). A difference from the official result at or above a configurable threshold (default 0.50) is flagged. Neither threshold affects official attainment. | D-039, D-077; AMB-05; CAL-020 |
| BR-R13 | **Contribution warnings.** Flag an instrument or a course whose share of an outcome's observations is at or above a configurable threshold (defaults: instrument 50%, course 60%). Disclose each instrument's selection mode, mapped item count, observations and share. Flag group-graded instruments, which count one observation per student as recorded. The thresholds are institution-wide Administrator settings. | D-039, D-063, D-065, D-077 |
| BR-R14 | **Versions.** Corrections are edited in place (audited). Revisions create versions comparable only by designation. Replacements are new outcomes. A revised shared CLO flags other programs' mappings "needs confirmation"; unconfirmed mappings are excluded from later terms. | D-032, D-038 |
| BR-R15 | **Workflow authority.** Each course has at most one Administrator-assigned **responsible program**; until one is assigned, the course is *pending assignment* (AC-06.5). A Director with manage scope over it (directly, or through its department or college) finalizes the course's sections. That Director or an Administrator reopens, with a reason, creating a new version. A self-submitted assessment is finalized by a different authorized person. If no eligible Director can act (vacant, or all self-submitted), an Administrator finalizes. No section of a course pending assignment can be finalized by anyone until a responsible program is assigned. Program report finalization creates an immutable snapshot. | D-036, D-037, D-076 |

## 4. Functional Requirements: User Stories and Acceptance Criteria

Each story lists the catalogue requirements it covers. `TRACEABILITY_MATRIX.md` maps every requirement to its stories, and covers requirements verified without a story (mainly NFRs, §5).

### 4.1 Access and Administration

#### US-01 — Manage users and role assignments

*As an Administrator, I want to create, modify and deactivate user accounts and assign scoped roles, so that each person can do exactly their job.*

Requirements: USR-001, USR-002, USR-005, USR-009 (later).

- **AC-01.1** Given an Administrator, when they create a user and assign Director (manage) scope over the CS program, then the user can manage CS curriculum and cannot manage any other program.
- **AC-01.2** Given a Director with manage scope over CS, when they provision an instructor account and assign it to a CS section, then the account exists and has no access outside that section.
- **AC-01.3** Given a user holding both Director and Instructor roles, when they open the application, then the permissions of both roles apply within their respective scopes.
- **AC-01.4** Given an active user with open sessions, when an Administrator deactivates the user, then all their sessions end and both login methods are refused.
- **AC-01.5** There is no self-registration path (R-05 rule 2).
- **AC-01.6** Given an existing user, when an Administrator changes their details or role assignments, then the change applies to the user's subsequent requests and is audited with previous and new values. *(v0.2, REV-005)*

#### US-02 — Sign in with a local account or OIDC

*As a user, I want to sign in with a local password or through the configured OIDC provider, so that I can use the system whether or not DSU single sign-on is available.*

Requirements: USR-008, USR-011, USR-012, USR-013, NFR-SEC-007.

- **AC-02.1** Given a new local password of 11 characters, when it is submitted, then it is rejected. A 12-character password not on the breached-password list is accepted. No composition rule is enforced.
- **AC-02.2** Given a password on the common or breached list, when it is set, then it is rejected.
- **AC-02.3** Given repeated failed logins, when the configured threshold is reached, then further attempts are throttled and the account is temporarily locked. Failure messages do not reveal whether the account exists.
- **AC-02.4** Given a local Administrator account without TOTP enrolled, when the Administrator logs in, then access is not granted until TOTP is enrolled and verified.
- **AC-02.5** Given an OIDC identity not linked to any user, when it signs in, then access is denied. Given an identity whose verified email matches exactly one active user (with email linking enabled), then it is linked and audited. Given an email matching two users, or an unverified email, then access is denied.
- **AC-02.6** Given an Administrator-initiated reset, when the user signs in with the one-time credential, then they must set a new password, and the reset is audited.
- **AC-02.7** Given local login disabled globally, when any user other than the documented break-glass Administrator tries a local login, then it is refused. Global disablement applies to local login only (R-05 rule 7).
- **AC-02.8** Stored passwords are salted memory-hard hashes (for example, Argon2id). Session cookies are Secure and HttpOnly, with idle and absolute timeouts, and are invalidated on password change, method disablement or deactivation.
- **AC-02.9** Given local login disabled for one user, when that user tries a local login, then it is refused. Their OIDC sign-in still works, and only their sessions established through local login end. The change is audited (USR-013). *(v0.2, REV-005)*
- **AC-02.10** Given OIDC login disabled for one user, when that user signs in through OIDC, then it is refused. Their local login, if enabled, still works, and only their sessions established through OIDC end. The change is audited (USR-013). *(v0.2, REV-005)*
- **AC-02.11** An Administrator can link an external identity to a provisioned user and unlink it. Both actions are audited. After unlinking, the identity is denied (USR-011). *(v0.2, REV-005)*
- **AC-02.12** Given a user holding the Administrator role who signs in through OIDC, when the ID token does not assert a second factor (an `amr` value indicating MFA, or the configured `acr` value), then the application refuses the sign-in and audits the refusal; when it does, the sign-in proceeds (D-078). A Director signing in the same way is unaffected. In addition, at deployment and after any provider configuration change, a demonstration shows that the provider requires a second factor for Administrator accounts; the operator guide documents both settings (R-05 rule 5, AC-35.4). Provider MFA configuration never substitutes for the claim: given a token without an acceptable `amr` or `acr` value, the sign-in is refused **even when the provider is configured to require MFA**. If Phase 3/4 finds that the provider cannot emit an acceptable claim, Administrator OIDC sign-in stays refused (Administrators use local login with TOTP, AC-02.4) and the incompatibility is reported to the owner. *(v0.3, REV-006; application check added per Q-59; fail-closed wording v0.4, REV-007 SRS-004-01; approved Q-60, D-079.)*

#### US-03 — Scoped authorization

*As the institution, we want every action restricted by role, scope and access level and enforced on the server, so that users see and change only what they are entitled to.*

Requirements: USR-003, USR-004, USR-006, USR-007, NFR-SEC-001, NFR-TST-003.

- **AC-03.1** Given an Instructor of CSC 201-01, when they request CSC 201-02's evidence through the user interface or the API, then the request is refused (HTTP 403 for the API), and nothing about the section is disclosed.
- **AC-03.2** Given a Director of another program whose curriculum includes CSC 201, when they view CSC 201 results, then they see course-level aggregates only, with no section-level detail and no modify actions.
- **AC-03.3** Given a read-only stakeholder, when they attempt any change through the API, then it is refused.
- **AC-03.4** Every endpoint denies by default. An automated test exercises the full role × scope × access matrix (NFR-TST-003).
- **AC-03.5** Given a Director with manage scope over a department, then they can manage every program under that department, including a program added to it later. Scope is evaluated at the time of access (USR-003, D-034). *(v0.2, REV-005)*

#### US-04 — Maintain units and programs

*As an Administrator, I want to maintain colleges, departments and programs, so that outcomes, courses and reports have an owner.*

Requirements: ORG-001, ORG-002, ORG-003, ORG-005.

- **AC-04.1** A program has a unique internal identifier, an owning unit and a level (undergraduate or graduate).
- **AC-04.2** Given a finalized program report, when the program is renamed or discontinued, then the report still shows the name and state recorded at finalization.
- **AC-04.3** No student entity exists anywhere in the data model (ORG-005; verified by inspection in Phase 5).
- **AC-04.4** An Administrator can create colleges and departments and place a department under a college. Each program has one owning unit. Merging and reorganizing units are post-MVP (ORG-001; ORG-003 partial). *(v0.2, REV-005)*

#### US-05 — Define terms, sessions and periods

*As an Administrator, I want to define terms and overlapping accelerated sessions and their order, so that sections and reports use the right term and versions.*

Requirements: TRM-001 – TRM-006. Rule: BR-R06.

- **AC-05.1** Given Fall 2025 (sequence 10) with sessions Fall Accelerated I and II (parent Fall 2025), when the sessions are saved, then they inherit sequence 10 and Fall 2025's effective versions.
- **AC-05.2** Given the R-04 example (CSC 201-01: N 30, T 120; CSC 201-80: N 15, T 45; CSC 201-81: N 12, T 42), when PLO 1 is reported for "Fall 2025 including sessions", then N = 57 and attainment = 207/57 (3.63). Without sessions, N = 30 and attainment = 4.00.
- **AC-05.3** A session cannot have its own sessions (one level only).
- **AC-05.4** Terms can be created, updated, activated, closed and reopened, with each change audited. No ordering or membership uses dates or codes.
- **AC-05.5** A term or session records its code, name, type, assigned academic year, start and end dates (which may overlap other terms), status and submission deadline (TRM-001). *(v0.3, REV-006)*

#### US-06 — Maintain courses and curriculum

*As a Director, I want to maintain courses and their inclusion in my program's curriculum, so that the system knows which courses contribute evidence.*

Requirements: CRS-001 – CRS-006.

- **AC-06.1** A course is stored once (no duplicate subject + number), with an owning unit and at most one responsible program (D-076), and can be included in several programs' curricula with effective terms. The responsible program must be one whose curriculum includes the course; only an Administrator sets or changes it, and the change is audited. A course without one is *pending assignment* (AC-06.5). *(Responsible program added v0.2, Q-57; pending state v0.3, REV-006 SRS-002-03.)*
- **AC-06.2** A program–course association can be marked required or elective (CRS-004).
- **AC-06.3** The system lists the courses contributing evidence to a program for a period.
- **AC-06.4** A course record holds only the CRS-001 attributes and its curriculum inclusions (CRS-003, CRS-004). No prerequisites, catalogue text, scheduling or curriculum-approval workflow exists (CRS-006; verified by inspection in Phase 5). *(v0.2, REV-005)*
- **AC-06.5** Given a course pending assignment, then it can be included in curricula and can have CLOs, sections, evidence, mappings and submitted assessments, but **no one can finalize its sections** until an Administrator assigns a responsible program, and no Director is a full-detail viewer of them (BR-R09, BR-R15). A finalize request for such a section, through the user interface or the API and by any user including an Administrator, is refused with a message naming the missing assignment; there is no option to dismiss the message and proceed. Once a program is assigned, BR-R15 applies in full, including the Administrator fallback. A course in no curriculum cannot be assigned, so its sections stay unfinalized until it is included in one. An Administrator may reopen a finalized section of a course that has returned to pending (D-036, AC-06.6). Pending courses appear in Administrators' task lists (AC-27.7) and are identified in the progress view (AC-11.5). *(v0.3, REV-006; finalization blocked until assignment, v0.4, REV-007 SRS-004-02.)*
- **AC-06.6** Given a course whose responsible program is CS, when someone tries to end CS's curriculum association with the course, then the change is refused until an Administrator assigns another responsible program or clears the assignment (returning the course to pending). A course therefore never has a responsible program outside its curricula. *(v0.3, REV-006)*

#### US-07 — Maintain PLOs and targets

*As a Director, I want to maintain my program's PLOs and targets without changing past results.*

Requirements: PLO-001 – PLO-003. Rules: BR-R11, BR-R14.

- **AC-07.1** Given a PLO used in a finalized report, when it is revised, then a new version is created, and the finalized report continues to show the original version.
- **AC-07.2** The Director must classify each change as a correction, revision, replacement or discontinuation. A replacement creates a new outcome.
- **AC-07.3** With no program or outcome target set, the institutional defaults apply: mean 3.50, threshold 3.00 and 75%.
- **AC-07.4** A Director with manage scope over a program can create a PLO with a code, title, description, effective terms, status and optional targets. A Director without manage scope cannot (PLO-001). *(v0.2, REV-005)*
- **AC-07.5** Given the institutional mean target of 3.50, a CS program mean target of 3.75, and an outcome mean target of 4.00 on PLO 2, then PLO 2 is compared with 4.00 and PLO 1 with 3.75. Each of the three measures resolves through the precedence separately. Targets are versioned by effective term (STA-007, BR-R11). *(v0.2, REV-005)*

#### US-08 — Maintain CLOs

*As a Director of the course-owning unit, I want to maintain a course's CLOs, so that every program mapping to them uses one definition.*

Requirements: CLO-001 – CLO-004. Rule: BR-R14.

- **AC-08.1** Only the owning unit can modify a CLO. Other programs can map to it but not modify it.
- **AC-08.2** Given CLO 2 of CSC 201 mapped by CS and by Mathematics, when CS's owning unit revises it, then Mathematics' mapping is flagged "needs confirmation" and is excluded from later terms until confirmed.
- **AC-08.3** A CLO belongs to one course and has a code, description, effective terms, status and optional target. A CLO target applies in every program that maps the CLO (CLO-001, AMB-08). *(v0.2, REV-005)*
- **AC-08.4** Given a CLO revised in Spring 2026, then a new version is created. A finalized Fall 2025 section stays bound to the earlier version, and its results are unchanged (CLO-002, AC-11.6). *(v0.2, REV-005)*

#### US-09 — Maintain the ABET framework and adopt its outcomes

*As a Director of CS, I want to record the ABET outcomes and adopt them as our PLOs, so that our PLO results serve ABET purposes.*

Requirements: ORG-004, ACR-001 – ACR-003. Decisions: D-048, D-060.

- **AC-09.1** An Administrator can record an agency, a framework and a framework version with its outcomes and effective period.
- **AC-09.2** Given the ABET framework, when CS adopts its outcomes, then a PLO is created for each outcome from the framework text, with a 1:1 mapping, and no outcome text is duplicated by hand.
- **AC-09.3** ABET-organized calculation and reports are **not** in the MVP (CAL-011, RPT-008). PLO reports carry the mapped framework outcome code.
- **AC-09.4** A PLO can map to several framework outcomes, and an outcome to several PLOs. Mappings are effective-dated, and their history is preserved (ACR-002). *(v0.2, REV-005)*

#### US-10 — Map CLOs to PLOs and review the curriculum map

*As a Director, I want to map CLOs to my PLOs and see gaps, so that I know which outcomes are addressed and which have evidence.*

Requirements: MAP-001 – MAP-006; MAP-007, MAP-008 (later).

- **AC-10.1** A CLO can map to several PLOs, and a PLO can have several CLOs. Mappings are program-specific and effective-dated, and history is preserved.
- **AC-10.2** The gap analysis lists unmapped PLOs, unmapped CLOs, PLOs without contributing courses and PLOs reached by several mapping paths.
- **AC-10.3** The map distinguishes "addressed in the curriculum" from "evidence collected" for a selected term.
- **AC-10.4** A Director can designate the CLOs expected to produce evidence for a term or cycle (MAP-006). Coverage reports use the designation (US-23).
- **AC-10.5** For a selected term, the curriculum map shows the course–program, course–CLO, CLO–PLO and PLO–accreditation outcome relationships (MAP-003). *(v0.2, REV-005)*

#### US-11 — Set up sections and instructors

*As a Director, I want to create courses and the term's sections, individually or in bulk, and assign instructors.*

Requirements: SCT-001 – SCT-007, CRS-001.

- **AC-11.1** Section number "01" is stored and displayed as "01" (leading zeros preserved). A section has a course, a term, instructors, an optional Canvas ID and CRN, and an assessment status.
- **AC-11.2** Given a section CSV of 50 rows (course subject and number, term, section number, optional CRN and Canvas ID, and one or more instructors identified by existing user account), when it is imported, then the valid rows are created with their **instructor assignments** (SCT-007's "assignments"; MIS-05). Each invalid row is reported with its reason: an unknown course or term; a duplicate section (same course, term and section number, existing or repeated in the file); or an instructor with no account. Nothing is created for an invalid row. The import creates no user accounts; bulk user provisioning (USR-009) is post-MVP. *(Revised v0.2, REV-005.)*
- **AC-11.3** Sections from one combined Canvas shell of the same course can be grouped into a section group (SCT-005, D-021).
- **AC-11.4** A section can be marked "assessment not required", which removes it from completion monitoring.
- **AC-11.5** The progress view lists required sections by status and identifies those not yet finalized.
- **AC-11.6** Each section is bound to the CLO and mapping versions effective at its term's sequence.
- **AC-11.7** A Director with manage scope creates a section individually, assigns two instructors, and later changes its CRN. Each instructor gains access to that section only. The changes are audited (SCT-002). *(v0.2, REV-005)*
- **AC-11.8** Given a course CSV whose rows hold the course (subject, number, title, credits, owning unit, first effective term, status), zero or more curriculum inclusions (program, effective term, required or elective) and an optional responsible program, when it is imported, then each row is applied **atomically**: the course, its curriculum associations and any responsible-program assignment are created together, or nothing from that row is created. A row is invalid, and reported with its reason, if:
  - its subject and number already exist or repeat in the file;
  - its owning unit, a program or a term is unknown, or a required field is missing;
  - its responsible program is not among the row's curriculum programs;
  - a Director's row names a responsible program (only an Administrator assigns one, D-076), or adds a curriculum association for a program outside the Director's manage scope.

  Example (synthetic): an Administrator imports CSC 410 with curricula CS and Mathematics and responsible program CS, so it is created assigned. The row CSC 411, with curriculum Mathematics and responsible program CS, is rejected. A CS Director imports CSC 412 with curriculum CS and no responsible program, so it is created *pending assignment* (AC-06.5). The Director's row CSC 413 naming responsible program CS is rejected. *(v0.2, REV-005; rewritten v0.3, REV-006 SRS-002-03.)*
- **AC-11.9** A bulk import is available only to users who may create the same entities individually. Each import is audited with the numbers of rows created and rejected (SCT-007). *(v0.2, REV-005)*

### 4.2 Evidence

#### US-12 — Define instruments and components

*As an Instructor, I want my section's instruments and their scored components recorded, so that I can map them to CLOs.*

Requirements: INS-001 – INS-004, CMP-004.

- **AC-12.1** Each component has a code or title, a maximum, an optional minimum (for nonzero-minimum rubrics), a type and a **level**: total-level or item-level (amended spec §5.10).
- **AC-12.2** An assignment score and a rubric total on the same assignment are distinct total-level components.
- **AC-12.3** Each instrument is classified as direct or indirect evidence. Only direct evidence contributes to official attainment (BR-R05).
- **AC-12.4** Instruments, components, evidence datasets and mappings are separate entities (INS-003).
- **AC-12.5** An instrument records its name, type, date, source system, external ID, maximum score, and import and revision information (INS-001). *(v0.2, REV-005)*

#### US-13 — Import a Canvas gradebook export

*As an Instructor, I want to upload my Canvas gradebook export and have it converted to anonymous evidence, so that no student information is ever stored.*

Requirements: IMP-004, IMP-005, IMP-007, IMP-008, IMP-011, PRV-001 – PRV-005, PRV-009, PRV-013, NFR-SEC-004, NFR-SEC-006, NFR-TST-002. Rules: BR-R02, BR-R07.

- **AC-13.1** Given a synthetic gradebook file containing seeded identifiers (names, emails, SIS IDs and Canvas user IDs of fabricated students), when it is imported, then none of the seeded values can be found in the database, file stores, logs, error reports, caches, queues, surviving temporary files or a backup taken afterwards (NFR-TST-002).
- **AC-13.2** The original file is not retained after processing.
- **AC-13.3** The stored evidence preserves no row ordering or relationship that would allow one student's scores to be linked across components.
- **AC-13.4** Given a section (or section group) with at least 5 eligible students, the import preview shows, per component: N, exclusions by reason and the distribution. Given fewer than 5 eligible students, the preview states only that the evidence will be withheld ("fewer than 5 students") and names the instruments. It shows no score, distribution, statistic, N, exclusion count or student count (PRV-011, BR-R07). For a combined shell, each section or section group is evaluated separately (AC-13.5). No preview shows student names or identifiers. *(Revised v0.2, REV-005 SRS-001-01.)*
- **AC-13.5** Given a file for a combined shell with two sections, when it is imported, then the evidence is split by section (or attributed to the section group) during transient processing. A cross-listing of different courses is split, or the import is rejected. A file with no usable section column is attributed to one section only when the instructor attests that it was exported from a Canvas course shell containing only that section; otherwise it is attributed to a declared same-course section group of all the shell's sections, or rejected. The attestation is audited. *(Provenance clause v1.3, REV-012 INT-001-04, D-089.)*
- **AC-13.6** Given a malformed, oversized or macro-enabled file, or an archive containing path traversal, when it is uploaded, then it is rejected with a clear message, and nothing is persisted.
- **AC-13.7** Logs and error reports on the import endpoints contain no request bodies or score data.
- **AC-13.8** The file formats are identified in Phase 3 from official documentation (`INTEGRATION_FEASIBILITY.md` §5.6) and confirmed with test-only export files before Phase 7 (D-087, AS-01, AS-02). A format not confirmed by then is not supported in the MVP; its evidence uses the standardized CSV or manual entry (US-14). Both New and Classic Quizzes are supported, at least at overall-score level through the gradebook CSV. *(v1.3, REV-012 INT-001-05, D-089.)*
- **AC-13.9** *(IMP-005, partial.)* Where Phase 3 identifies a Canvas definition file that complements a performance file (for example, a quiz export holding question maxima), the import associates the two by instrument and reports unmatched questions. Candidate file pairs are identified in Phase 3 and become supported when test-only files show a stable item key (D-087), which completes this criterion. Matching uses that key only. An item without a matched maximum is excluded from calculation and listed in the preview; it is never normalized against an inferred maximum. *(v0.2, REV-005; v1.3, REV-012 INT-001-01 and -05, D-089.)*
- **AC-13.10** The same synthetic evidence entered through the gradebook import, the standardized CSV and manual entry produces identical stored distributions and metadata, apart from the recorded source (IMP-008). *(v0.2, REV-005)*
- **AC-13.11** Files containing student rows are read, parsed, de-identified and checked for retention eligibility **in the user's browser** (ADR-003). The server exposes no endpoint that accepts an uploaded file. It accepts only anonymous evidence payloads, which contain no identifier, no row-level data and no row order, and it refuses a payload carrying distributions for a section (or section group) with fewer than 5 eligible students, keeping only the withheld record (AC-15.1). The browser holds file contents only in memory, never in browser storage, and releases them after confirmation or cancellation; sanitized distributions held for the preview are discarded if not confirmed (PRV-005, PRV-011). *(v0.2, REV-005; rewritten v0.3, REV-006 SRS-002-01; rewritten v1.5 for browser-side sanitization, D-093.)*
- **AC-13.12** Given each of: a gradebook file for a section with 4 eligible students; an import abandoned by closing the browser during parsing; and an anonymous upload with no declaration, each seeded with synthetic identifiers and distinctive score values (for example, 7.3141), then afterwards none of the seeded identifiers appears in any request captured at the reverse proxy in a test environment. Nor does any seeded identifier, or any seeded value of the withheld sections, appear in the database, temporary directories, other file stores, logs, error reports or a backup taken afterwards (PRV-011, NFR-TST-002). *(v0.3, REV-006; rewritten v1.5, D-093.)*

- **AC-13.13** Given a Canvas quiz Student Analysis CSV (Classic Quizzes or New Quizzes) or a Bulk Download Rubrics CSV, when it is submitted, then the instructor declares the number of **eligible** students for each section (or section group) in the same submission, under the rules for anonymous imports (AC-14.2, AC-14.4, AC-14.7). The file's rows are never used as the count, because these files may omit students who did not attempt or were not assessed, and no Gradebook CSV is required. Example: CSC 330-01, a New Quizzes Student Analysis listing 4 students who attempted, with a declaration of 10 eligible students: the evidence is retained (D-066) and the count of 10 is stored. With no declaration, or a declaration below 5, the evidence is withheld (AC-15.1). *(v1.2, Q-63, D-086)*

- **AC-13.14** *(MR-08, D-089.)* Given a quiz performance file with several attempts per student, the instructor states the quiz's Canvas scoring policy at upload, and question-level evidence is taken from one attempt per student or declined for the whole quiz. Given synthetic attempts (5, 0) and (0, 5) on two questions for one student:
  - under "keep highest", both total 5 with different question scores, so question-level import is **declined for the whole quiz** and the preview states the reason;
  - under "keep latest", with the attempts numbered 1 and 2, attempt 2, (0, 5), is used;
  - question-level import is also declined under "average of all attempts", when no policy is stated and any student has more than one attempt, and under "keep latest" when the file has no attempt numbers;
  - in each declined case, the quiz's overall score imported from the gradebook CSV is unaffected and remains usable.

  Tied highest attempts with identical question scores are not ambiguous. *(v1.4, REV-013 INT-002-02)*

#### US-14 — Enter anonymous evidence (standardized CSV or manual entry)

*As an Instructor, I want to upload a standardized anonymous file or enter score frequencies by hand, so that evidence not exportable from Canvas can be recorded.*

Requirements: IMP-001, IMP-002, PRV-013. Rule: BR-R07.

- **AC-14.1** A downloadable template and instructions are provided for the standardized CSV, covering instruments, components, maxima and anonymous scores or frequencies.
- **AC-14.2** Given an anonymous import, when it is submitted, then the importer must declare the section's number of **eligible** students. The form shows the definition: enrolled at grading, excluding identified withdrawn students and the Canvas Test Student, totalled across a section group. The declaration is audited with the user and time. It is entered in the same submission as the upload or manual entry; content submitted without a declaration is not kept to await one (AC-13.11). *(Same-submission clause added v0.3, REV-006.)*
- **AC-14.3** Given the CSC 340-01 example (30 valid observations across 8 components with N 4, 4, 4, 4, 4, 4, 4 and 2), then:
  - with no declaration, the evidence is withheld;
  - a declaration of 3 is rejected as below the largest component N;
  - a declaration of 4 is withheld;
  - a declaration of 6 is retained, with count 6 stored.

  The 30 observations never establish eligibility on their own.
- **AC-14.4** Given a component with N = 7 and a declaration of 6, then the import is rejected as inconsistent.
- **AC-14.5** Given an enrollment figure of 6 from any other source (CSC 350-01: 2 withdrawn, 4 eligible) and no declaration, then the evidence is withheld; the figure is never used.
- **AC-14.6** An instructor can enter, per component, either individual anonymous scores or a score-frequency table (value and count). Out-of-range values are treated by BR-R01. Manual entry is an anonymous import and requires the declaration in AC-14.2 (IMP-002). *(v0.2, REV-005)*
- **AC-14.7** For an anonymous import, the system shows no computed distribution, N or statistic until a declaration of at least 5 eligible students, not below the largest component N, has been accepted. With no declaration, or a declaration below 5, the preview states only that the evidence will be withheld, as in AC-13.4 (PRV-011). *(v0.2, REV-005)*

#### US-15 — Withhold evidence from small sections

*As the institution, we want no evidence kept from sections with fewer than 5 students, while still knowing that the evidence was withheld.*

Requirements: PRV-011, PRV-012. Rule: BR-R07.

- **AC-15.1** Given CSC 499-01 with one eligible student, when its gradebook file is imported, then no evidence row, statistic, log entry, temporary file or backup content contains its scores or counts. One withheld-evidence record is created: section, instruments named in the import, reason "fewer than 5 students", user and date.
- **AC-15.2** Given CSC 320-01 with 10 eligible students and 4 valid observations on an assignment, when imported, then the dataset is retained (the threshold counts students, not observations), and the section's student count of 10 is stored (D-071). *(Count clause added v0.3.)*
- **AC-15.3** A gradebook CSV with 4 eligible student rows is withheld without asking for a declaration.
- **AC-15.4** Given CSC 201 (N 40, mean 4.00), CSC 310 (N 12, 3.00), CSC 320 (N 4, 2.50) and the withheld CSC 499, then PLO 2 = 206/56 (3.68), and the report states "1 section withheld (fewer than 5 students)".
- **AC-15.5** No setting exists to change *k*. The value 5 is fixed (D-071).

#### US-16 — Reimport, revise and correct evidence

*As an Instructor, I want to re-upload corrected scores without double counting, and the system must purge a section that a correction shows to be below 5 students.*

Requirements: IMP-009, EVD-007, WKF-005, NFR-INT-002, PRV-011. Rule: BR-R08.

- **AC-16.1** Given an exact duplicate of a previous import, when it is uploaded, then it is detected automatically, and no observation is added.
- **AC-16.2** Given a changed file for the same instrument, when it is uploaded, then the system proposes a revision. On confirmation, a new evidence version replaces the old one in current calculations. The user must explicitly declare a new administration for it to be added as separate evidence.
- **AC-16.3** Duplicate-detection fingerprints are computed only from sanitized data (PRV-009).
- **AC-16.4** Finalized evidence versions are immutable. A correction after finalization requires reopening (US-27) and creates a new version.
- **AC-16.5** Given CSC 330-01 retained with 5 students (scores 8, 6, 10, 4 and 7 out of 10; T = 17.5) and CSC 201 (N 40, T 160), PLO 2 = 177.5/45 (3.94). When a correction identifies one student as withdrawn (4 eligible), then all CSC 330 versions and derived statistics are purged, a withheld record is added, a purge-ledger entry is written, and PLO 2 = 160/40 (4.00). No table, cache, export or snapshot holds a CSC 330 distribution, mean or N.
- **AC-16.6** Given a finalized program snapshot containing CSC 330, when the purge runs on re-finalization, then the snapshot is reissued without the section, with an audited note "amended under the small-population rule", and the original is deleted.
- **AC-16.7** Given a backup taken before the purge, when it is restored and the purge ledger is replayed, then no CSC 330 evidence remains.

#### US-17 — Apply normalization and exceptional-data rules

*As the institution, we want every score treated by the same approved rules, so that results are comparable and defensible.*

Requirements: IMP-010, CAL-001 – CAL-004, EVD-003, EVD-004. Rules: BR-R01, BR-R02.

- **AC-17.1** 7/10 normalizes to 3.50. On a rubric with levels 1 – 4, a score of 3 normalizes to (3 − 1)/(4 − 1) × 5 = 10/3 (displayed 3.33).
- **AC-17.2** An extra-credit score of 11/10 is stored raw as 11, counted as 5.00, and reported in the capped count. A negative score is floored at 0.00 and counted.
- **AC-17.3** A component with a maximum of 0 or no maximum is rejected as non-assessable.
- **AC-17.4** Given the R-02 example (1 Test Student, 1 withdrawn, 1 excused, 2 flagged missing with an auto-assigned 0, 1 flagged missing and blank, 1 submitted and ungraded, 1 earned 0, and 8/10/7 students scoring 10/8/6), then N = 28, T = 101, attainment 101/28 (3.61), and the distribution is 5.00 × 8, 4.00 × 10, 3.00 × 7, 0.00 × 3. Exclusions are tallied as 1 test student, 1 withdrawn, 1 excused, 1 missing and 1 ungraded.
- **AC-17.5** Raw and maximum scores are stored as exact decimals. Evidence metadata records counts of valid, missing and excluded observations by reason, the source, the timestamp and the rules applied.

### 4.3 Mapping

#### US-18 — Map components to CLOs with an exclusive selection mode

*As an Instructor, I want to map either my exam's total or its questions to CLOs, and to be told the consequences.*

Requirements: CMP-001, CMP-002, CMP-005, CMP-008, CAL-027. Rule: BR-R03.

- **AC-18.1** Given an instrument in Items mode, when the instructor maps its total-level component, then the mapping is rejected, with a message naming the current mode. The reverse also holds.
- **AC-18.2** Changing mode requires explicit confirmation, removes the instrument's mappings, is audited, and is possible only while the assessment is a draft or returned for revision.
- **AC-18.3** A component can map to several CLOs, and a CLO can have several components.
- **AC-18.4** Given an item mapped to CLO 1 and CLO 2, both mapped to PLO 1, then its N is counted once in PLO 1.
- **AC-18.5** Given the R-01 example (30 exam takers; exam mean 4.50; capstone N 30, mean 2.00), then:
  - Items mode (10 questions): PLO attainment 1410/330 (4.27); exam share 300/330;
  - Total mode: PLO attainment 195/60 (3.25); exam share 30/60.

  The contribution analysis shows each instrument's mode, mapped item count, observations and share.

#### US-19 — Reuse mappings across sections

*As a Director or Instructor, I want to apply one section's mappings to other sections of the course in the same term.*

Requirements: CMP-006.

- **AC-19.1** Given mappings for CSC 201-01, when they are applied to CSC 201-02, then each target mapping is validated against the target's instruments and BR-R03. Unmatched components are reported, not silently dropped.
- **AC-19.2** Cross-term reuse is not in the MVP (CMP-007).

#### US-20 — Preview attainment before submission

*As an Instructor, I want to see my section's CLO attainment and distributions before I submit.*

Requirements: CMP-010.

- **AC-20.1** The preview shows section CLO attainment, N, the distribution and contribution by instrument, labelled "preliminary", using the same engine as official results.

### 4.4 Calculation

#### US-21 — Calculate section and course CLO attainment

*As a Director, I want correct CLO attainment for each section and course.*

Requirements: CAL-005 – CAL-007, CAL-014, CAL-016, EVD-001, EVD-002, EVD-005, EVD-006, NFR-INT-003.

- **AC-21.1** Component attainment is T/N. With N = 0, the result is "not calculable", never 0.
- **AC-21.2** Section CLO attainment is ΣT/ΣN over the section's distinct eligible datasets mapped to the CLO.
- **AC-21.3** Course CLO attainment pools the sections' unrounded T and N. It never averages section means.
- **AC-21.4** Given observations whose exact attainment is 0.44/0.55 × 5 = 4, compared with a 4.00 threshold, then the threshold is met. (Binary floating point gives 3.9999999999999996, which would fail.)
- **AC-21.5** Section, course, PLO and accreditation calculations use one engine and differ only in the evidence they select (CAL-016).
- **AC-21.6** Evidence is stored independently of mappings. Its identity derives from provenance (source, component, section, version), never from score values.

#### US-22 — Calculate PLO attainment from distinct evidence

*As a Director, I want PLO attainment computed directly from the underlying evidence, so that it is never inflated by mapping paths.*

Requirements: CAL-008 – CAL-010, CAL-013, CAL-015, NFR-PRF-002, NFR-INT-001. Rules: BR-R04, BR-R05.

- **AC-22.1** Given dataset Q1 (N 20, mean 4.00) mapped to CLO 1 and CLO 2, and Q2 (N 20, mean 3.00) mapped to CLO 2, with both CLOs → PLO 1, then PLO 1 = (80 + 60)/40 = 3.50, not 220/60 = 3.67.
- **AC-22.2** Given CSC 201 shared by CS and Mathematics, then each program's PLO results use the same evidence through that program's own mappings, without duplicating evidence.
- **AC-22.3** Only finalized assessments, term-effective mappings and direct evidence are included in official results. Preliminary results are labelled as such.
- **AC-22.4** Every result records its methodology version, rules, and evidence and mapping versions.

#### US-23 — Distinguish coverage and status

*As a Director, I want to know whether a low or missing result means low attainment, missing evidence or incomplete coverage.*

Requirements: CAL-017, CAL-018.

- **AC-23.1** Each outcome result is one of: not assessed, insufficient evidence, incomplete coverage, or a calculated attainment (which may be below target).
- **AC-23.2** A PLO result reports "assessed CLOs *n* of *m* mapped" and, where expected-evidence designations exist, "*n* of *e* expected".
- **AC-23.3** Withheld sections (US-15) are listed in coverage separately from sections never imported.

#### US-24 — Equal-weighted CLO diagnostic

*As a Director, I want a diagnostic that weights each CLO equally, to see whether a few large instruments dominate the official result.*

Requirements: CAL-019, CAL-020. Rule: BR-R12.

- **AC-24.1** Given the R-01 Items-mode example, with exam items mapped to CLO 1 (N 300, mean 4.50) and the capstone to CLO 2 (N 30, mean 2.00), both → PLO 1, then official = 4.27, diagnostic = (4.50 + 2.00)/2 = 3.25, the difference of 1.02 is flagged (≥ 0.50), and "2 of 2 mapped CLOs assessed" is shown.
- **AC-24.2** A CLO whose N is below the low-N threshold (default 10) carries a low-N marker and is not excluded. A CLO with no valid observations is excluded and counted as not assessed.
- **AC-24.3** The diagnostic is always labelled as diagnostic and never replaces official attainment.
- **AC-24.4** Given the diagnostic-difference threshold set to 1.10 and the low-N threshold set to 40, then in the AC-24.1 example the difference of 1.02 is not flagged, the capstone CLO (N 30) carries a low-N marker, and official attainment remains 4.27. Each threshold change is audited. Each result records the values it used, and a finalized snapshot keeps the values recorded at finalization (CAL-020, AS-09). *(v0.2, REV-005)*

#### US-25 — Contribution analysis and warnings

*As a Director, I want to see what drives each outcome's result.*

Requirements: CAL-022, CAL-023, CAL-027, CAL-028. Rule: BR-R13.

- **AC-25.1** For each outcome, the analysis lists the contributing datasets, N, instruments, courses, sections, CLOs and component means, with each instrument's and course's share of distinct observations.
- **AC-25.2** In the AC-24.1 example, the exam's 90.9% share triggers the instrument warning (≥ 50%). If the two instruments belong to different courses, the exam's course also triggers the course warning (≥ 60%).
- **AC-25.3** CLO-level contributions, which can overlap, are not presented as shares summing to 100%.
- **AC-25.4** An instrument declared group-graded is flagged, and its observations are disclosed (one per student as recorded).
- **AC-25.5** Given the instrument-share threshold set to 95%, then the exam's 90.9% share in AC-25.2 is not flagged; at the default of 50% it is. A threshold change is audited and never changes official attainment (CAL-023, AS-09). *(v0.2, REV-005)*
- **AC-25.6** Given an outcome whose datasets include a 1-point question (valid observations 0.00 ×12 and 5.00 ×18) among 70 other observations, then the analysis reports a dichotomous share of 30/100 = 30.00%. A dataset counts as dichotomous only if all its valid observations are 0.00 or 5.00 (D-082; methodology MR-41). *(v1.1)*

#### US-26 — Statistics, pooled distributions and targets

*As a Director, I want correct descriptive statistics and target comparisons with each result.*

Requirements: STA-001 – STA-007, STA-010, STA-011. Rules: BR-R10, BR-R11.

- **AC-26.1** For the AC-17.4 distribution:
  - N 28; mean 3.61; median 4.00; Q1 3.00; Q3 5.00;
  - population SD 1.45; minimum 0.00; maximum 5.00;
  - 25/28 = 89.29% of observations at or above 3.00.

  The mean target (3.50) and the percentage target (75%) are both met.
- **AC-26.2** Pooled distributions are produced at the component, instrument, section CLO, course CLO and PLO levels. The pooled distribution of every reported outcome has a mean exactly equal to its official attainment (STA-004, STA-005, property-tested). *(Levels added v0.3.)*
- **AC-26.3** Reports say "observations", never "students". No unique-student counts are shown.
- **AC-26.4** Histograms are display aids. Official means are computed from the exact data.
- **AC-26.5** Reports include the statistical-limitations statement, and no inferential statistics are shown.
- **AC-26.6** An exact value of 3.125 is displayed as 3.13, and 3.135 as 3.14: half-up rounding of the exact value, not of a binary approximation (STA-002). *(v0.2, REV-005)*

### 4.5 Workflow

#### US-27 — Submit, review, return and finalize a section assessment

*As an Instructor and Director, we want a clear, protected path from draft to finalized.*

Requirements: WKF-001 – WKF-007, USR-010. Rule: BR-R15.

- **AC-27.1** A section's status is one of: Not Started, In Progress, Submitted, Returned for Revision, Finalized or Not Required. Each transition is audited.
- **AC-27.2** The instructor can save drafts and submit. The Director can return the assessment with comments, or finalize it. The Director cannot edit the instructor's evidence.
- **AC-27.3** A Director who submitted an assessment themselves cannot finalize it; a different authorized person must.
- **AC-27.4** Reopening a finalized assessment requires a Director of the course's responsible program or an Administrator and a reason, and creates a new version. The previous finalized version is retained, except under BR-R08.
- **AC-27.5** A course used by several programs has one workflow per section.
- **AC-27.6** A Director or Administrator can reassign a section's assessment to another instructor, with an audited reason.
- **AC-27.7** Users see an in-app task list of their pending actions. Email notifications are not in the MVP.
- **AC-27.8** *(D-076.)* Given CSC 201, owned by the synthetic Department of Computing and included in the CS and Mathematics curricula, with CS recorded as its responsible program, then only a Director with manage scope over CS (directly, or through its department or college) can finalize or reopen a CSC 201 section; an Administrator can also reopen. A Mathematics Director cannot. Given that every eligible CS Director submitted the assessment themselves, or none is assigned, then an Administrator finalizes it (WKF-007). *(v0.2, REV-005)*

#### US-28 — Finalize a program report and reproduce it

*As a Director, I want to finalize the program's report for a period, so that the official record cannot change silently.*

Requirements: WKF-008, RPT-014, RPT-015, HIS-001 – HIS-003. Decisions: D-036, D-055, D-070.

- **AC-28.1** Finalizing a program report for a period creates an immutable snapshot that records the period's terms, sections, versions, methodology, targets, rules and date.
- **AC-28.2** Given a finalized snapshot, when a PLO, mapping or target is later revised, then the snapshot is unchanged, and recomputing it from its recorded versions gives exactly the same results.
- **AC-28.3** Results from different definitions or methodology versions are labelled when they are shown together.
- **AC-28.4** The only permitted change to a finalized snapshot is reissue under BR-R08 (AC-16.6).

### 4.6 Reporting, Findings and Export

#### US-29 — Section and course reports

*As an Instructor or Director, I want section and course reports with clear visualizations.*

Requirements: RPT-001 – RPT-004, RPT-010 (partial), RPT-011, RPT-013.

- **AC-29.1** Reports can be produced at any time. Preliminary and finalized results are visually and textually distinguished.
- **AC-29.2** Reports can be filtered by term (with or without its sessions), program, course, section, PLO and CLO. Ranges, years, cycles, unit, instructor, framework and instrument-type filters are post-MVP (RPT-002 partial). *(Corrected v0.2: v0.1 listed filters outside the catalogued MVP scope.)*
- **AC-29.3** The visualizations include a histogram, actual versus target, a contribution chart, and official versus diagnostic. Each states its period, methodology, N and meaning, and has an accessible data-table alternative.
- **AC-29.4** Instructors see course-level aggregates of their course and anonymized comparisons with other sections, subject to BR-R09.
- **AC-29.5** The section report shows, for each CLO: attainment, N, the distribution, contributions by instrument and exclusions by reason, with the section's status. The course report pools the course's sections (AC-21.3) and shows section breakdowns subject to BR-R09. Course trends are post-MVP (RPT-003, RPT-004). *(v0.2, REV-005)*
- **AC-29.6** The course report lists each section's instruments and observation counts. Given CSC 201-01 assessed by a midterm and a lab, and CSC 201-02 by a project only, then the section comparison carries the note "Sections used different instruments; results are not like-for-like" (D-082; methodology MR-45). *(v1.1)*

#### US-30 — Program report with traceability

*As a Director, I want a program report I can trace from any PLO result down to the evidence.*

Requirements: RPT-005 – RPT-007, RPT-016.

- **AC-30.1** The program report shows, for each PLO: official attainment, N, datasets, sections, % at or above the threshold, targets, coverage, the diagnostic and its difference, contributions and indicators.
- **AC-30.2** From a PLO result, the user can navigate to its CLOs, courses, sections, instruments and evidence datasets, subject to BR-R09.
- **AC-30.3** Evidence from shared courses is identified in program reports.
- **AC-30.4** Cross-program comparisons carry a caution and are not offered as rankings.

#### US-31 — Small-population display controls

*As the institution, we want small retained datasets shown only to those entitled to see them, so that results cannot be traced to individuals.*

Requirements: PRV-007, PRV-010, RPT-017. Rule: BR-R09.

- **AC-31.1** Given the AC-15.4 data viewed by a restricted viewer, then CSC 320 (N 4) is suppressed ("fewer than 5 observations"), CSC 310 is also suppressed (complementary), CSC 201 is shown, and the PLO 2 total 3.68 (N 56) is shown. The viewer can derive only the combined mean of CSC 310 and CSC 320 (46/16 = 2.88, over 16 observations).
- **AC-31.2** A full-detail viewer sees CSC 320 (2.50, N 4) with a small-population badge.
- **AC-31.3** In a multi-term aggregate (post-MVP), complementary suppression also covers term units, so one term cannot be recovered by subtraction.
- **AC-31.4** Exports apply the requester's visibility. Exports by full-detail viewers that contain small-population detail are labelled "Contains small-population detail — restricted distribution".

#### US-32 — Record findings

*As an Instructor or Director, I want to record findings that interpret results, linked to the exact results they interpret.*

Requirements: FND-001 – FND-004, PRV-008.

- **AC-32.1** Instructors record findings per section and CLO. Directors record findings per course, CLO, PLO, program and period.
- **AC-32.2** Each finding is linked to the result and report version it interprets, and remains linked after later revisions.
- **AC-32.3** Rule-based indicators (for example, below target or a contribution warning) are shown separately from formal findings.
- **AC-32.4** Findings entry warns against including student information.

#### US-33 — Export results and findings

*As a Director, I want a general export of my program's results and findings to paste into or upload to institutional reporting.*

Requirements: EXP-001, EXP-002, EXP-008, EXP-009. Rule: R-06 (§13.7).

- **AC-33.1** The export package for a program and period contains a Markdown report (with the R-06 contents) and CSV files of PLO results, course-level CLO results, contributions, pooled distributions and findings.
- **AC-33.2** A package from a preliminary report is labelled preliminary.
- **AC-33.3** A cell value beginning with `=`, `+`, `-`, `@`, a tab or a carriage return is neutralized, so that it cannot execute as a spreadsheet formula.
- **AC-33.4** Watermark-specific packaging and PDF are not in the MVP.

### 4.7 Governance and Operations

#### US-34 — Audit trail

*As an Administrator, I want an append-only audit trail of significant actions.*

Requirements: AUD-001 – AUD-004.

- **AC-34.1** The actions listed in spec §5.21 produce audit records with user, timestamp, entity, action, and previous and new values. So do authentication events, eligibility declarations, purges and snapshot reissues.
- **AC-34.2** Audit records contain no student information and cannot be modified or deleted through the application.
- **AC-34.3** Administrators can search and read the audit log.

#### US-35 — Operate, back up and restore

*As the owner-operator, I want documented, testable procedures to deploy, back up, restore and upgrade the system on my own.*

Requirements: NFR-ARC-005, NFR-OPS-001, NFR-OPS-002, NFR-DOC-001.

- **AC-35.1** A documented restore, carried out by the owner on a test server, recovers the system from the latest backup within 1 week (RTO). Backups are taken at least every 4 months (RPO). More frequent backups are recommended. *Exception (D-100):* if off-server backups are not working at go-live, this criterion applies from the day they are; until then, the owner accepts that a loss of the server loses all data.
- **AC-35.2** After a restore, the purge ledger is replayed automatically before the system accepts users (AC-16.7).
- **AC-35.3** Evidence and finalized results are retained for at least 10 years, subject to the DSU records schedule.
- **AC-35.4** Markdown guides exist for Administrators, Directors, Instructors, developers and the operator.

## 5. Nonfunctional Requirements

The NFR requirements in catalogue §4.17 apply. Their verification methods:

| Requirement | Verification | Acceptance |
|---|---|---|
| NFR-SEC-001 | Test | AC-03.4 role matrix; deny-by-default endpoint scan |
| NFR-SEC-002 | Inspection, test | TLS-only endpoints; database, backups and secrets encrypted at rest |
| NFR-SEC-003 | Inspection | No personal access token use anywhere. Any LTI tokens are encrypted, minimally scoped and revocable. |
| NFR-SEC-004 | Test | AC-13.6 |
| NFR-SEC-005 | Test, review | OWASP Top 10 review and automated scanning before release |
| NFR-SEC-006 | Test | AC-13.7 |
| NFR-SEC-007 | Test | AC-02.1 – AC-02.3, AC-02.8 |
| NFR-USA-001 – NFR-USA-003 | Demonstration, usability test | First-time instructors complete import → map → submit with the in-app help only, in a moderated test with synthetic data |
| NFR-USA-004 | Test, audit | WCAG 2.2 AA automated checks plus manual keyboard and screen-reader review |
| NFR-ARC-001 – NFR-ARC-004, NFR-ARC-006 | Inspection | Phase 4 architecture and ADRs; migrations; automated test suite in CI |
| NFR-ARC-005 | Demonstration | AC-35.1 |
| NFR-INT-001 – NFR-INT-003 | Test | Unique constraints; AC-16.1 – AC-16.2; validation before calculation |
| NFR-PRF-001 | Test | Load test at 20 concurrent users and 60 sections × 10 years of synthetic evidence. Response targets are set in Phase 4. |
| NFR-PRF-002 | Test | PLO resolution over complex synthetic mapping graphs within the Phase 4 target |
| NFR-OPS-001 – NFR-OPS-002, NFR-DOC-001 | Inspection, demonstration | US-35 |
| NFR-TST-001 | Test | The 10 calculation properties of spec §7 Phase 8, plus the exact-threshold and deduplication cases (AC-21.4, AC-22.1) |
| NFR-TST-002 | Test | AC-13.1, AC-13.12, AC-15.1, AC-16.5 – AC-16.7 |
| NFR-TST-003 | Test | AC-03.4 |

## 6. External Interface Requirements

| Interface | Requirement |
|---|---|
| User interface | A responsive web UI meeting WCAG 2.2 AA (NFR-USA-001 – NFR-USA-004) |
| Files in | Canvas gradebook CSV; Classic and New Quizzes Student Analysis CSVs and Bulk Download Rubrics CSVs, with their definition files (quiz and item analysis, QTI), subject to confirmation before Phase 7 (AC-13.8, AC-13.9); the standardized anonymous CSV (template provided); manual entry; the bulk section CSV. *(v1.3, REV-012 INT-001-06, D-089.)* |
| Files out | CSV; Markdown export package (US-33) |
| Authentication | Local accounts; OpenID Connect to a configurable provider (US-02) |
| Canvas LTI 1.3 | Not in the MVP. Feasibility is established in Phase 3 (IMP-006). |
| API | A documented internal backend API used by the UI (NFR-ARC-003) |

## 7. Decisions and Approvals

### 7.1 Decisions Required to Approve This SRS

| Item | Who |
|---|---|
| Approval of this SRS, completing Phase 1 | Owner: **approved 2026-11-28 (D-080)**, after reviews REV-005 – REV-007 were addressed; v0.4 was approved without a further follow-up review |

Q-01 – Q-59 are answered (Q-57: Option A, D-076; Q-58: accepted, D-077; Q-59: accepted, D-078). Q-60 is answered (accepted, D-079). No owner questions remain open.

### 7.2 Pending Institutional Actions (Not Blocking Approval)

| Action | Affects |
|---|---|
| OIE ratification of methodology and policy decisions (D-018) — *completed 2026-11-28 (D-084)* | BR-R01 – BR-R05, BR-R10 – BR-R13; Phase 2 |
| DSU IT: a Canvas sandbox and the LTI 1.3 registration (D-045) | US-13, IMP-006; Phase 3 |
| Academic Affairs: faculty-evaluation policy check (D-035) | BR-R09, US-29, US-31 |
| Records management: retention schedule (D-050) | AC-35.3 |

### 7.3 Known Risks Carried Forward

| Risk | Mitigation |
|---|---|
| Evidence from sections with fewer than 5 students is lost, which may bias PLO results | Withheld-evidence record; coverage reporting (AC-23.3) |
| A false eligibility declaration retains prohibited data | Audited attestation; form definition (AS-07) |
| The instrument selection mode changes official attainment substantially (AC-18.5) | Disclosure; contribution warnings (US-25) |
| Group-graded rubrics replicate one piece of work per team member | Flag and disclose (AC-25.4); per-group option analyzed in Phase 2 |
| Canvas exports may lack question-level or rubric data | Phase 3; standardized CSV fallback (US-14) |
| A 4-month RPO can lose a term of imports | More frequent backups recommended (AC-35.1) |
| One person operates the system | Operator documentation and restore drills (US-35) |

## 8. Traceability

Appendix A maps each MVP requirement to the **specific acceptance criteria** that verify it, and states any part not covered in the MVP. `docs/requirements/TRACEABILITY_MATRIX.md` is generated from the catalogue and Appendix A. It maps every catalogue requirement to:

- its specification section;
- its decisions and questions;
- its user stories;
- its acceptance criteria, verification method and any uncovered part;
- its release.

An MVP requirement counts as covered only when Appendix A lists at least one acceptance criterion or a §5 verification for it. *(Revised v0.2, REV-005 SRS-001-06: v0.1 counted story membership, which could hide untested parts of a requirement.)*

## 9. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-11-27 | First draft, for independent review |
| 0.2 | 2026-11-28 | Q-58 accepted (D-077): AS-09 confirmed; BR-R12 and BR-R13 sources updated. Q-57 answered (Option A, D-076): responsible program in BR-R09, BR-R15, AC-06.1, AC-11.8, AC-27.4 and AC-27.8. Revised for REV-005: conditional import preview (AC-13.4, AC-14.7); per-user login controls (AC-02.9 – AC-02.11); bulk course and section import criteria (AC-11.2, AC-11.8, AC-11.9); configurable thresholds (BR-R12, BR-R13, AC-24.4, AC-25.5, AS-09); shared-course authority (AC-27.8); requirement-level traceability (Appendix A), which exposed and closed further coverage gaps (AC-01.6, AC-03.5, AC-04.4, AC-06.4, AC-07.4, AC-07.5, AC-08.3, AC-08.4, AC-09.4, AC-10.5, AC-11.7, AC-12.5, AC-13.9 – AC-13.11, AC-14.6, AC-26.6, AC-29.5); AC-29.2 corrected to the catalogued filter scope |
| 0.3 | 2026-11-28 | Revised for REV-006: in-memory import processing with no file-backed staging (AC-13.11, AC-13.12, AC-14.2); Administrator MFA over OIDC enforced by the application and demonstrated at deployment (AC-02.12; Q-59, D-078); atomic course import and the *pending assignment* state (AC-06.1, AC-06.5, AC-06.6, AC-11.8, BR-R15). Substantive recheck of Appendix A against full requirement text: AC-05.5 added; AC-15.2 and AC-26.2 extended; four Appendix A rows corrected. |
| 0.4 | 2026-11-28 | Revised for REV-007: Administrator OIDC sign-in fails closed without an acceptable MFA claim, even with provider MFA configured (AC-02.12; Q-60, D-079); no finalization of a pending-assignment course until a responsible program is assigned (BR-R15, AC-06.5); story ranges in the matrix regenerated and checked. |
| 1.0 | 2026-11-28 | Approved by the owner (D-080). Content unchanged from v0.4 apart from status and references. |
| 1.1 | 2026-11-28 | Amended by owner decision D-082 (Q-62): AC-25.6 (dichotomous share) and AC-29.6 (per-section instruments in course reports). |
| 1.2 | 2026-11-28 | Amended by owner decision D-086 (Q-63, Phase 3): Canvas quiz and rubric imports take the eligible-student count from the instructor's audited declaration (BR-R07, AC-13.13; PRV-013 added to US-13). |
| 1.3 | 2026-11-28 | Amended by owner decision D-089 (Q-67, PD-045), revised for REV-012: provenance rule for files without a section column (AC-13.5); formats identified in Phase 3 and confirmed before Phase 7 (AC-13.8, Appendix A IMP-004); key-only pairing and exclusion of unmatched items (AC-13.9); quiz and rubric files in the "Files in" interface row. |
| 1.4 | 2026-11-28 | Confirmed by the owner (D-090, Q-68). Revised for REV-013 under D-089: AC-13.14 (quiz attempt selection, traced to IMP-004); Appendix A IMP-005 note aligned with AC-13.9. |
| 1.5 | 2026-11-29 | Amended by owner decision D-093 (Q-70, PD-046): AC-13.11 and AC-13.12 reworded for browser-side sanitization with no file-upload endpoint (ADR-003). |
| 1.6 | 2026-11-29 | Amended by owner decision D-100 (Q-76 (d), superseding Q-75): AC-35.1 exception while off-server backups are not yet working at go-live. |

## Appendix A. Requirement-to-Acceptance-Criteria Map

Each MVP requirement (full or partial) is listed with the acceptance criteria that verify it. *§5* means the NFR verification table. **Not covered in the MVP** states any part of the requirement outside the MVP scope or completed in a later phase. `TRACEABILITY_MATRIX.md` is generated from this table.

| Requirement | Acceptance criteria | Not covered in the MVP |
|---|---|---|
| ORG-001 | AC-04.4 | — |
| ORG-002 | AC-04.1 | — |
| ORG-003 | AC-04.2, AC-04.4 | Merging and reorganizing units and programs: post-MVP |
| ORG-004 | AC-09.1 | — |
| ORG-005 | AC-04.3 | — |
| USR-001 | AC-01.1, AC-01.4, AC-01.6 | — |
| USR-002 | AC-01.1, AC-01.3 | — |
| USR-003 | AC-01.1, AC-03.1, AC-03.3, AC-03.5 | — |
| USR-004 | AC-03.1, AC-03.4 | — |
| USR-005 | AC-01.2 | — |
| USR-006 | AC-03.2 | — |
| USR-007 | AC-03.3 | — |
| USR-008 | AC-02.1 – AC-02.5, AC-02.12 | — |
| USR-010 | AC-27.3, AC-27.6 | — |
| USR-011 | AC-01.5, AC-02.5, AC-02.11 | — |
| USR-012 | AC-02.6 | Self-service email reset: post-MVP |
| USR-013 | AC-01.4, AC-02.7, AC-02.8 – AC-02.10 | — |
| TRM-001 | AC-05.1, AC-05.4, AC-05.5 | — |
| TRM-002 | AC-05.1, AC-05.4 | — |
| TRM-003 | AC-05.4 | — |
| TRM-004 | AC-05.1, AC-11.6 | — |
| TRM-005 | AC-05.2 | Academic years and named cycles: post-MVP |
| TRM-006 | AC-05.1, AC-05.3 | — |
| PLO-001 | AC-07.4 | — |
| PLO-002 | AC-07.1 | — |
| PLO-003 | AC-07.2, AC-28.3 | — |
| CLO-001 | AC-08.3 | — |
| CLO-002 | AC-08.4 | — |
| CLO-003 | AC-08.1 | — |
| CLO-004 | AC-08.2 | — |
| ACR-001 | AC-09.1 | — |
| ACR-002 | AC-09.4 | — |
| ACR-003 | AC-09.2 | — |
| CRS-001 | AC-06.1, AC-06.5, AC-06.6, AC-11.8 | — |
| CRS-002 | AC-06.1 | — |
| CRS-003 | AC-06.1, AC-06.6, AC-11.8 | — |
| CRS-004 | AC-06.2 | — |
| CRS-005 | AC-06.3 | — |
| CRS-006 | AC-06.4 | — |
| SCT-001 | AC-11.1 | — |
| SCT-002 | AC-11.7 | — |
| SCT-003 | AC-11.5 | — |
| SCT-004 | AC-11.6 | — |
| SCT-005 | AC-11.3 | — |
| SCT-006 | AC-11.4 | — |
| SCT-007 | AC-11.2, AC-11.8, AC-11.9 | — |
| MAP-001 | AC-10.1 | — |
| MAP-002 | AC-10.1 | — |
| MAP-003 | AC-10.5 | — |
| MAP-004 | AC-10.2 | — |
| MAP-005 | AC-10.3 | — |
| MAP-006 | AC-10.4 | — |
| INS-001 | AC-12.5 | — |
| INS-002 | AC-12.1 | — |
| INS-003 | AC-12.4 | — |
| INS-004 | AC-12.3 | — |
| CMP-001 | AC-18.1, AC-18.3, AC-18.5 | — |
| CMP-002 | AC-18.3, AC-18.5 | — |
| CMP-004 | AC-12.2 | — |
| CMP-005 | AC-18.3 | — |
| CMP-006 | AC-19.1 | Cross-term reuse (CMP-007): post-MVP |
| CMP-008 | AC-18.1, AC-18.2, AC-19.1 | — |
| CMP-010 | AC-20.1 | — |
| IMP-001 | AC-14.1, AC-14.2 | — |
| IMP-002 | AC-14.6 | — |
| IMP-004 | AC-13.1, AC-13.8, AC-13.14 | File formats beyond the gradebook CSV are identified in Phase 3 and confirmed before Phase 7 (AS-01, AS-02, D-087) |
| IMP-005 | AC-13.9 | Candidate file pairs are identified in Phase 3 and become supported when test-only files show a stable item key (D-087, D-089) |
| IMP-007 | AC-11.2, AC-13.6, AC-14.3, AC-14.4, AC-17.3 | — |
| IMP-008 | AC-13.10 | — |
| IMP-009 | AC-16.1, AC-16.2 | — |
| IMP-010 | AC-17.4 | — |
| IMP-011 | AC-13.5 | — |
| PRV-001 | AC-13.1 | — |
| PRV-002 | AC-13.1, AC-13.2 | — |
| PRV-003 | AC-13.1 | — |
| PRV-004 | AC-13.3 | — |
| PRV-005 | AC-13.11, AC-13.12 | — |
| PRV-007 | AC-15.5, AC-31.1, AC-31.2 | — |
| PRV-008 | AC-32.4, AC-34.2 | — |
| PRV-009 | AC-16.3 | — |
| PRV-010 | AC-31.1, AC-31.3, AC-31.4 | — |
| PRV-011 | AC-13.4, AC-13.11, AC-13.12, AC-14.3, AC-14.7, AC-15.1 – AC-15.3, AC-16.5 – AC-16.7, AC-35.2 | — |
| PRV-012 | AC-15.1, AC-15.4, AC-23.3 | — |
| PRV-013 | AC-13.13, AC-14.2 – AC-14.5, AC-15.3 | — |
| EVD-001 | AC-21.6 | — |
| EVD-002 | AC-13.3, AC-17.4, AC-17.5 | — |
| EVD-003 | AC-17.5 | — |
| EVD-004 | AC-17.4, AC-17.5 | — |
| EVD-005 | AC-26.2 | — |
| EVD-006 | AC-21.6 | — |
| EVD-007 | AC-16.2, AC-16.4 | — |
| CAL-001 | AC-17.1 | — |
| CAL-002 | AC-17.1 | — |
| CAL-003 | AC-17.2 | — |
| CAL-004 | AC-17.4, AC-21.1 | — |
| CAL-005 | AC-21.1 | — |
| CAL-006 | AC-21.2 | — |
| CAL-007 | AC-21.3 | — |
| CAL-008 | AC-22.1 | — |
| CAL-009 | AC-18.4, AC-22.1 | — |
| CAL-010 | AC-22.2 | — |
| CAL-013 | AC-22.3 | — |
| CAL-014 | AC-21.4, AC-26.6 | — |
| CAL-015 | AC-22.4, AC-24.4 | — |
| CAL-016 | AC-21.5 | — |
| CAL-017 | AC-23.1 | — |
| CAL-018 | AC-23.2 | — |
| CAL-019 | AC-24.1 – AC-24.3 | — |
| CAL-020 | AC-24.1, AC-24.4 | — |
| CAL-022 | AC-25.1, AC-25.3, AC-25.6 | — |
| CAL-023 | AC-25.2, AC-25.5 | — |
| CAL-027 | AC-18.5, AC-25.1 | — |
| CAL-028 | AC-25.4 | — |
| STA-001 | AC-26.1, AC-30.1 | — |
| STA-002 | AC-26.1, AC-26.6 | — |
| STA-003 | AC-26.3 | — |
| STA-004 | AC-26.2 | Accreditation-outcome level: with accreditation calculation, post-MVP (CAL-011) |
| STA-005 | AC-26.2 | — |
| STA-006 | AC-26.4 | — |
| STA-007 | AC-07.3, AC-07.5, AC-26.1 | — |
| STA-010 | AC-26.5 | — |
| STA-011 | AC-26.5 | — |
| WKF-001 | AC-27.1 | — |
| WKF-002 | AC-27.2 | — |
| WKF-003 | AC-27.2 | — |
| WKF-004 | AC-27.2 | — |
| WKF-005 | AC-16.4, AC-27.4 | — |
| WKF-006 | AC-27.5 | — |
| WKF-007 | AC-06.5, AC-27.3, AC-27.4, AC-27.8 | — |
| WKF-008 | AC-28.1 | — |
| RPT-001 | AC-29.1 | — |
| RPT-002 | AC-29.2 | Ranges, years, cycles, unit, instructor, framework and instrument-type filters: post-MVP |
| RPT-003 | AC-29.5 | — |
| RPT-004 | AC-29.4 – AC-29.6 | Trends: post-MVP |
| RPT-005 | AC-30.1 | — |
| RPT-006 | AC-30.2 | — |
| RPT-007 | AC-30.3 | — |
| RPT-010 | AC-11.5 | MVP covers completion status only; target, coverage, disproportion and diagnostic dashboards are post-MVP |
| RPT-011 | AC-29.3 | — |
| RPT-013 | AC-29.3 | — |
| RPT-014 | AC-28.1 | — |
| RPT-015 | AC-28.2, AC-28.4 | — |
| RPT-016 | AC-30.4 | — |
| RPT-017 | AC-03.2, AC-31.1 | — |
| FND-001 | AC-32.1 | — |
| FND-002 | AC-32.1 | Accreditation-outcome findings: post-MVP (R-07) |
| FND-003 | AC-32.2 | — |
| FND-004 | AC-32.3 | — |
| EXP-001 | AC-33.1 | — |
| EXP-002 | AC-33.1 | — |
| EXP-008 | AC-33.3 | — |
| EXP-009 | AC-33.1, AC-33.2 | — |
| HIS-001 | AC-04.2, AC-28.2 | — |
| HIS-002 | AC-07.1, AC-08.4, AC-11.6, AC-28.2 | — |
| HIS-003 | AC-28.3 | — |
| AUD-001 | AC-34.1 | — |
| AUD-002 | AC-34.1 | — |
| AUD-003 | AC-34.2 | — |
| AUD-004 | AC-34.3 | — |
| NFR-SEC-001 | AC-03.4; §5 | — |
| NFR-SEC-002 | §5 | — |
| NFR-SEC-003 | §5 | — |
| NFR-SEC-004 | AC-13.6; §5 | — |
| NFR-SEC-005 | §5 | — |
| NFR-SEC-006 | AC-13.7; §5 | — |
| NFR-SEC-007 | AC-02.1 – AC-02.3, AC-02.8; §5 | — |
| NFR-USA-001 | §5 | — |
| NFR-USA-002 | AC-11.2, AC-19.1; §5 | — |
| NFR-USA-003 | AC-27.7; §5 | — |
| NFR-USA-004 | AC-29.3; §5 | — |
| NFR-ARC-001 | §5 | — |
| NFR-ARC-002 | §5 | — |
| NFR-ARC-003 | §5 | — |
| NFR-ARC-004 | §5 | — |
| NFR-ARC-005 | AC-35.1, AC-35.2; §5 | — |
| NFR-ARC-006 | §5 | — |
| NFR-INT-001 | AC-06.1, AC-11.2, AC-11.8; §5 | — |
| NFR-INT-002 | AC-16.1, AC-16.2; §5 | — |
| NFR-INT-003 | AC-26.2; §5 | — |
| NFR-PRF-001 | §5 | Response-time targets are set in Phase 4 |
| NFR-PRF-002 | §5 | Target set in Phase 4 |
| NFR-OPS-001 | AC-35.1, AC-35.4; §5 | — |
| NFR-OPS-002 | AC-35.3; §5 | — |
| NFR-DOC-001 | AC-35.4; §5 | — |
| NFR-TST-001 | AC-21.4, AC-22.1, AC-26.2; §5 | — |
| NFR-TST-002 | AC-13.1, AC-13.12, AC-15.1, AC-16.5 – AC-16.7; §5 | — |
| NFR-TST-003 | AC-03.4; §5 | — |
