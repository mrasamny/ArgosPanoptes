# Requirements Prioritization — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` |
| Version | 0.11 (v0.10: editorial clarifications after review REV-005; CRS-001 and WKF-007 updated for D-076; CAL-020 and CAL-023 for D-077; USR-008 for D-078 and D-079; STA-008, CAL-022 and RPT-004 for D-081 and D-082); v0.11: PRV-013 amended for D-086 |
| Date | 2026-11-24 (v0.1); 2026-11-27 (v0.2 – v0.9); 2026-11-28 (v0.10, v0.11) |
| Phase | Phase 1 — Requirements Analysis |
| Source | `docs/PROJECT_SPECIFICATION.md` (commit `e7afc48`); `docs/requirements/REQUIREMENTS_REVIEW.md` |
| Status | Approved with the requirements analysis (D-075) and the SRS (D-080). Identifiers are **baselined**. |

## 1. Purpose

This document extracts the requirements in the project specification into a catalogue with provisional identifiers, and classifies each requirement as:

- mandatory, desirable, future or out of scope;
- in or out of the candidate MVP.

It is the seed for requirements traceability. Architecture, design, implementation and tests will reference these identifiers once the SRS is approved. User stories and acceptance criteria will be written in the SRS after the Tier A questions in `OPEN_QUESTIONS.md` are resolved.

## 2. Classification Scheme

| Class | Meaning |
|---|---|
| **M — Mandatory** | Required for the first production release (v1.0). Derived from "must" language in the specification or from a fundamental principle in `CLAUDE.md`. |
| **D — Desirable** | Valuable. Planned for v1.x if time permits. Derived from "should" or "may" language, or recommended by the review. |
| **F — Future** | The architecture must accommodate it, but it is not planned for v1.x. |
| **X — Out of scope** | Explicitly excluded. Listed so that the exclusion itself is traceable. |
| **R — Rejected** | Proposed in the review and rejected by the owner. Retained for traceability only (v0.2). |

**MVP column.**

- **Yes**: in the candidate MVP.
- **Partial**: a reduced form in the MVP; the remainder in a later release.
- **No**: after the MVP.
- **TBD (Q-xx)**: depends on an open question.

The MVP is a *candidate*. It is finalized in Phase 7 (implementation planning), after Canvas feasibility is established (spec §7 Phase 6).

**Status.**

- *Spec*: taken from the specification.
- *Review*: added or refined by the requirements review.
- *Pending Q-xx*: content depends on an open question.
- *Approved (Q-xx, D-xxx)*: decided by the owner (v0.2). Methodology and policy items also await OIE ratification (see `DECISION_LOG.md`).
- *Proposed (R-xx)* / *Proposed (PD-xxx)*: an operational rule or proposal awaiting approval. R-01 – R-07 were all approved in v0.3 (D-059, D-060, D-065); PD-032 remains proposed.

## 3. Prioritization Principles

1. **The specification's 16-item MVP list is the baseline.** Everything needed for a complete, correct, privacy-preserving end-to-end assessment of one program for one term is in the MVP.
2. **Correctness and privacy before convenience.** Calculation, deduplication, versioning-for-finalized-results and sanitization requirements are mandatory and in the MVP. Productivity features (Excel import, bulk operations, rich dashboards) are not, unless the pilot scale requires them.
3. **Remove external dependencies from the critical path.** The standardized file import and the Canvas *file* import come first. The Canvas API and Watermark API follow (SIMP-01).
4. **Defer breadth, not depth.** Accreditation outcome attainment is cheap once PLO attainment is correct (SIMP-03), so it is a candidate MVP item if the pilots are accredited (Q-31). Multi-term aggregation and trend reporting follow the MVP.

---

## 4. Requirements Catalogue

### 4.1 Institutional and Academic Structure (ORG)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| ORG-001 | Maintain academic units (colleges, departments) and their hierarchy | 5.1 | M | Yes | Spec |
| ORG-002 | Maintain academic programs with a unique internal identifier, owning unit and level (undergraduate or graduate) | 5.1 | M | Yes | Spec |
| ORG-003 | Support renaming, merging, reorganizing and discontinuing units and programs without altering historical results | 5.1 | M | Partial (rename and discontinue) | Spec |
| ORG-004 | Maintain accreditation agencies and versioned frameworks (agency, designation, commission, version, effective period) | 5.1, 5.5 | M | Yes | Spec; MVP per R-07 (D-060) |
| ORG-005 | The application is not a Student Information System and contains no student entity | 5.1, 4.1 | M | Yes | Spec (constraint) |

### 4.2 Users, Roles and Access Control (USR)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| USR-001 | The Administrator creates, modifies and deactivates user accounts | 5.2.1 | M | Yes | Spec |
| USR-002 | Three roles (Administrator, Director, Instructor); a user may hold several | 5.2 | M | Yes | Spec |
| USR-003 | Permissions are scoped to academic resources: Director → program, department or college; Instructor → section. Access level is manage or read-only. | 5.2 | M | Yes | Approved (Q-17, D-034) |
| USR-004 | Authorization is enforced in both the user interface and the backend API | 5.2 | M | Yes | Spec |
| USR-005 | A Director creates or provisions instructor accounts within scope | 5.2.2 | M | Yes | Spec |
| USR-006 | A cross-program Director sees course-level aggregates of other units' courses in the curriculum; no section-level detail and no modify rights | 5.2.2 | M | Yes | Approved (Q-18, D-035) |
| USR-007 | Read-only stakeholder access (deans, OIE, accreditation liaisons) through read-only scope | 5.2 | M | Yes | Approved (Q-17, D-034) |
| USR-008 | Authentication by local accounts **and** an external OAuth 2.0/OIDC provider (for example, self-hosted Authentik), both on one internal user record. No dependency on a DSU SSO trust. MFA for Administrators. | 6.1 | M | Yes | Approved (Q-25, D-042); rules R-05 approved (D-065); Administrator OIDC MFA checked by the application, failing closed (Q-59, Q-60; D-078, D-079) |
| USR-009 | Bulk user provisioning from CSV | 6.2 | D | No | Review |
| USR-010 | A Director or Administrator may reassign a section's assessment, with an audited reason. Self-submitted assessments are finalized by a different authorized person. | 5.16 | M | Yes | Approved (Q-20, D-037) |
| USR-011 | Account linking: an external identity is linked only by an Administrator, or by a verified email matching exactly one provisioned user; no self-registration | 6.1 | M | Yes | Approved (R-05, D-065) |
| USR-012 | Administrator-initiated password reset (one-time credential, forced change, audited); self-service email reset later | 6.1 | M | Yes | Approved (R-05, D-065) |
| USR-013 | Disable local or OIDC login per user; disable local login globally (keeping a break-glass Administrator); deactivation ends all sessions *(v0.10: aligned with R-05 rule 7, which defines global disablement for local login only; no change of meaning)* | 6.1 | M | Yes | Approved (R-05, D-065) |

### 4.3 Academic Terms and Periods (TRM)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| TRM-001 | Administrator-defined terms and sessions: code, name, type, academic year (assigned), start and end dates (may overlap), status, submission deadline | 5.3 | M | Yes | Approved (Q-13, D-030); details R-04 approved (D-065) |
| TRM-002 | Term codes are identifiers only. Ordering uses an Administrator-assigned sequence; sessions inherit their parent's sequence. Dates are never used for ordering or membership. | 5.3 | M | Yes | Approved (R-04, D-065) |
| TRM-003 | Create, update, activate, close and reopen terms | 5.3 | M | Yes | Spec |
| TRM-004 | Terms define the effective periods of entities, mappings and records | 5.3 | M | Yes | Spec |
| TRM-005 | Reporting periods as explicit term sets (a parent term with or without its sessions, academic years, named cycles), never date ranges | 5.14.14 | M | Partial (single term with its sessions) | Approved (Q-13); R-04 approved (D-065) |
| TRM-006 | Optional single-level parent-term relationship for sessions; versions effective by sequence, so sessions use their parent's versions | 5.3 | M | Yes | Approved (R-04, D-065) |

### 4.4 Outcomes (PLO, CLO, ACR)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| PLO-001 | Directors maintain PLOs (code, title, description, effective terms, status, target) | 5.4 | M | Yes | Spec |
| PLO-002 | PLO revisions never overwrite the versions used by prior assessments | 5.4 | M | Yes | Spec |
| PLO-003 | Distinguish correction, revision, replacement and discontinuation; record comparability | 5.4, 5.20 | M | Partial | Approved (Q-15, D-032) |
| CLO-001 | CLOs per course (code, description, effective terms, status, target) | 5.7 | M | Yes | Spec |
| CLO-002 | CLO versioning; no retroactive change to completed assessments | 5.7 | M | Yes | Spec |
| CLO-003 | CLOs are maintained by the owning unit; other programs map to them without modifying them | 5.7 | M | Yes | Spec |
| CLO-004 | Revision of a shared CLO flags other programs' mappings for confirmation | 5.7, 5.8 | M | Yes | Approved (Q-21, D-038) |
| ACR-001 | Maintain accreditation outcomes within versioned frameworks | 5.5 | M | Yes | Spec; MVP per R-07 (D-060) |
| ACR-002 | Many-to-many, effective-dated PLO ↔ accreditation outcome mappings | 5.5 | M | Yes | Spec; MVP per R-07 (D-060) |
| ACR-003 | Adopt framework outcomes as PLOs without duplication (1:1 mapping created from the framework text); needed for the CS pilot's ABET outcomes | 5.5 | M | Yes | Spec + Review (SIMP-02); R-07 (D-060) |
| ACR-004 | Cross-program institutional or general-education frameworks | 2.1 | F | No | Approved (Q-16, D-033) |

### 4.5 Courses, Curricula and Sections (CRS, SCT)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| CRS-001 | Courses (subject, number, title, credits, owning unit, **responsible program** (D-076), effective terms, status); no duplication across programs | 5.6 | M | Yes | Spec |
| CRS-002 | Distinguish course ownership from inclusion in a curriculum | 5.6 | M | Yes | Spec |
| CRS-003 | Effective-dated program–course associations | 5.6 | M | Yes | Spec |
| CRS-004 | Required or elective designation of program–course associations | 5.6 | D | Yes | Spec ("where applicable") |
| CRS-005 | Identify courses contributing evidence to a program | 5.6 | M | Yes | Spec |
| CRS-006 | Not a curriculum management system; minimal curriculum data only | 5.6 | M | Yes | Spec (constraint) |
| SCT-001 | Sections: course, term, alphanumeric section number with leading zeros preserved, instructors, Canvas ID, CRN, assessment status | 5.9 | M | Yes | Spec |
| SCT-002 | Directors create and modify sections and assign one or more instructors | 5.9 | M | Yes | Spec |
| SCT-003 | Monitor progress; identify sections without completed assessments | 5.9 | M | Yes | Spec |
| SCT-004 | Each section is bound to the applicable CLO versions and mapping versions | 5.9 | M | Yes | Spec |
| SCT-005 | Section groups for combined Canvas shells of the same course | 5.9 | M | Yes | Approved (Q-04, D-021) |
| SCT-006 | "Assessment required" flag per section | 5.14.13 | M | Yes | Approved (Q-12, D-029) |
| SCT-007 | Bulk import of courses, sections and **instructor** assignments from CSV *(v0.10: "assignments" clarified per MIS-05, its source; no change of meaning)* | 6.2 | D | Yes | Approved (Q-34, Q-44; D-051, D-061): about 50 sections per term |
| SCT-008 | Automated SIS section import | 5.9 | F | No | Spec |

### 4.6 Curriculum Mapping (MAP)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| MAP-001 | Many-to-many, program-specific CLO → PLO mappings | 5.8 | M | Yes | Spec |
| MAP-002 | Effective-dated or versioned mappings with history preserved | 5.8 | M | Yes | Spec |
| MAP-003 | Curriculum map views: course–program, course–CLO, CLO–PLO, PLO–accreditation outcome | 5.8 | M | Partial (tabular matrices) | Spec |
| MAP-004 | Gap analysis: unmapped PLOs and CLOs, contributing courses, insufficient coverage, multiple mapping paths | 5.8 | M | Yes | Spec |
| MAP-005 | Distinguish "addressed in the curriculum" from "evidence collected" | 5.8 | M | Yes | Spec |
| MAP-006 | Expected-evidence designation per program and term or cycle | 5.14.13 | M | Yes | Approved (Q-12, D-029) |
| MAP-007 | Introduced / Reinforced / Mastered attribute (descriptive only; usable as a report breakdown) | 5.8 | D | No | Approved (Q-39, D-056) |
| MAP-008 | Curriculum mapping heatmap visualization | 5.17.6 | D | No | Spec |
| MAP-009 | Alternative weighting on mappings | 5.8 | F | No | Spec |

### 4.7 Assessment Instruments and Component Mapping (INS, CMP)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| INS-001 | Instruments per section: name, type, date, source system, external ID, maximum score, import and revision information | 5.10 | M | Yes | Spec |
| INS-002 | Components: code or title, description, maximum score, minimum score (for nonzero-minimum rubrics), type, and **level** (total-level or item-level). No general parent/child hierarchy. | 5.10 | M | Yes | Approved (Q-06, D-023; amends spec §5.10); R-01 approved (D-065) |
| INS-003 | Instruments, components, evidence and mappings are distinct entities | 5.10 | M | Yes | Spec |
| INS-004 | Evidence classification: direct or indirect | — | M | Yes | Approved (Q-11, D-028) |
| CMP-001 | Map an instrument's overall score to one or more CLOs | 5.12 | M | Yes | Spec |
| CMP-002 | Map individual questions or rubric criteria to one or more CLOs | 5.12 | M | Yes (where the source provides item data) | Spec |
| CMP-003 | Grouped components (summed per student, transient linkage only; a group is item-level) | 5.12 | M | No | Approved (Q-07, D-024) |
| CMP-004 | Distinguish the overall assignment score from the overall rubric score | 5.12 | M | Yes | Spec |
| CMP-005 | Many-to-many component ↔ CLO mappings | 5.12 | M | Yes | Spec |
| CMP-006 | Reuse mappings across sections in a term, with validation | 5.12 | M | Yes | Spec |
| CMP-007 | Reuse mappings across terms (mapping templates matched to new Canvas IDs) | 5.12, 6.2 | M | No | Review (MIS-13) |
| CMP-008 | **Exclusive selection mode per instrument:** map either one total-level component or any item-level components, never both. Mixed mappings are rejected; changing mode clears the mappings (draft only, audited); templates are validated. | 5.12 | M | Yes | Approved (Q-05/Q-06, D-022); details R-01 approved (D-065) |
| CMP-009 | Granularity guidance and warnings | 5.14.10 | R | — | Rejected (Q-05, D-022) |
| CMP-010 | Preview attainment before submission | 5.12 | M | Yes | Spec |

### 4.8 Import (IMP)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| IMP-001 | Standardized CSV import of instruments, components, maximum scores and anonymous scores or frequencies, with a downloadable template and instructions | 5.11.3 | M | Yes | Spec |
| IMP-002 | Manual entry of scores and of score frequencies | 5.11.3 | M | Yes | Spec |
| IMP-003 | Excel (XLSX) import | 5.11.3 | D | No | Spec |
| IMP-004 | Canvas file import (formats determined in Phase 3; at least the gradebook CSV; both New and Classic Quizzes must be supported) | 5.11.2 | M | Yes (per Phase 3) | Spec; Q-29 (D-046) |
| IMP-005 | Associate definition files with performance files | 5.11.2 | M | Partial | Spec |
| IMP-006 | Canvas integration through an **LTI 1.3 registration only** (DSU constraint). No REST developer key, no personal access tokens. Data obtainable via LTI to be verified in P3. | 5.11.1 | D | No | Approved (Q-28, D-045) |
| IMP-007 | Validate imports and give clear feedback on missing or inconsistent data | 5.11.2 | M | Yes | Spec |
| IMP-008 | Modular import adapters feeding one standardized internal representation | 5.11.5 | M | Yes | Spec |
| IMP-009 | Reimport handling: detect exact duplicates automatically, propose revisions, and have the user declare new administrations; observation counts never inflated | 5.11.6 | M | Yes | Spec + Review (AMB-14) |
| IMP-010 | Apply the exceptional-data rules during import: an auto-assigned zero is valid; missing, excused, ungraded, withdrawn and test-student records are excluded and tallied by reason | 5.14.13 | M | Yes | Approved (Q-10, D-027); precedence R-02 approved (Q-42, D-059) |
| IMP-011 | Split combined-shell data by section during transient processing | 5.11.4 | M | Yes | Approved (Q-04, D-021) |
| IMP-012 | Import of LMS platforms other than Canvas | 5.11.5 | F | No | Spec |
| IMP-013 | Import of Canvas Outcomes / Learning Mastery Gradebook results (planned program-wide use at DSU) | — | F | No | Review (Q-29, D-046) |

### 4.9 Privacy (PRV)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| PRV-001 | No student names, institutional IDs, Canvas user IDs, emails, demographics, pseudonymous IDs or submission IDs persisted | 4.1 | M | Yes | Spec |
| PRV-002 | Identifiers are discarded before persistence; original files are not retained | 4.1 | M | Yes | Spec |
| PRV-003 | No identifiers in the database, file stores, logs, error reports, caches, queues, surviving temporary files or backups | 5.11.4 | M | Yes | Spec |
| PRV-004 | No preserved ordering or relationships that would allow an individual record to be reconstructed | 5.11.4 | M | Yes | Spec |
| PRV-005 | Transient processing has access control, retention limits and secure disposal | 5.11.4 | M | Yes | Spec |
| PRV-006 | Prefer client-side sanitization where practical (a preference; location decided in P4) | 5.11.4 | D | TBD (P4) | Approved (Q-24, D-041) |
| PRV-007 | Small-population controls: *k* = 5 (fixed); full-detail and restricted viewer classes; display suppression for restricted viewers of retained datasets with fewer than *k* observations | 6.1 | M | Yes | Approved (Q-02, Q-48; D-019, D-065); amended by D-064, D-066; details confirmed (Q-52, D-069); *k* fixed at 5, no setting (D-071) |
| PRV-008 | No student information in findings or audit records (guidance and warnings) | 5.18, 5.21 | M | Yes | Spec + Review (SEC-05) |
| PRV-009 | Duplicate-detection fingerprints are computed only from sanitized data | 6.4 | M | Yes | Review (SEC-10) |
| PRV-010 | Complementary suppression across disjoint parts and term units for restricted viewers; exports apply the requester's visibility and are labelled when they contain small-population detail | 6.1 | M | Yes | Approved (R-03, D-065). Active for retained datasets with fewer than 5 observations (D-066). |
| PRV-011 | **Non-retention below *k* students:** evidence from a section (or section group) with fewer than *k* students is processed in memory only. It is never written to the database, logs, temporary files, backups or exports, and contributes to no calculation. Sections with *k* or more students are retained in full, including datasets with fewer than *k* observations. The import preview states that a section will be withheld, without showing scores. An accepted correction that brings a section below *k* **purges all its evidence versions** and derived statistics, adds a withheld record, and reissues affected finalized snapshots without the section; a purge ledger is replayed after any backup restore. Each retained section's student count is stored. | 4.1, 6.1 | M | Yes | Approved (Q-47, Q-49; D-064, D-066); details and SA-02 approved (Q-52, D-069); corrections purge all versions (D-070); retained sections store their student count (D-071) |
| PRV-012 | Record of withheld evidence (section, instruments, reason, audit details; no student count, observation count or score). Reports and coverage state that withheld evidence is excluded. | 6.1 | M | Yes | Approved (Q-50, D-067) |
| PRV-013 | **Retention eligibility by import path:** Gradebook CSV imports count eligible rows in memory; Canvas quiz Student Analysis and rubric CSV imports (D-086) and anonymous imports (frequency CSV, manual entry) require the importer's audited declaration of the section's **eligible** students (definition shown on the form), no smaller than the largest component N; withheld if no declaration is given. No enrollment figure from another source establishes eligibility. | 4.1, 5.11.3 | M | Yes | Approved (Q-55, Q-56; D-072, D-073); amended (Q-63, D-086) |

### 4.10 Evidence Storage (EVD)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| EVD-001 | Evidence is stored independently of outcome mappings | 4.3, 5.13 | M | Yes | Spec |
| EVD-002 | Exact anonymous score-frequency distributions per component × section × evidence version | 5.13.1 | M | Yes | Spec |
| EVD-003 | Raw scores and maximum scores retained as exact decimals | 5.13.1 | M | Yes | Spec + Review (METH-06) |
| EVD-004 | Evidence metadata: counts of valid, missing and excluded observations (by reason); source; timestamp; data-handling rules applied; status | 5.13.2 | M | Yes | Spec |
| EVD-005 | Derived statistics are consistent with the evidence (whether computed, cached or persisted is decided in P4) | 5.13.2 | M | Yes | Spec |
| EVD-006 | Evidence identity comes from provenance (source, component, section, version), never from score values | 5.13.4 | M | Yes | Spec |
| EVD-007 | Evidence versioning; finalized versions are immutable | 5.11.6 | M | Yes | Spec |
| EVD-008 | Labelled summary-only (legacy) evidence class, excluded from official results | — | F | No | Approved (Q-23, Q-32) |
| EVD-009 | An assessment context other than a section (program-level administrations) | — | F | No | Approved (Q-03, D-020) |

### 4.11 Calculation Engine (CAL)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| CAL-001 | Normalize as raw / max × 5 (default) | 5.14.2 | M | Yes | Spec |
| CAL-002 | Normalization rule for nonzero-minimum scales: (b) min–max, (score − min) / (max − min) × 5 | 5.14.2 | M | Yes | Approved (Q-08, Q-41; D-025, D-058) |
| CAL-003 | Cap and floor rules for extra-credit and negative scores, with counts reported | 5.14.2 | M | Yes | Approved (Q-09, D-026) |
| CAL-004 | An actual zero is a valid observation; missing data is never zero | 5.14.13 | M | Yes | Spec |
| CAL-005 | Component attainment = T/N; no valid observations → "not calculable" | 5.14.3 | M | Yes | Spec |
| CAL-006 | Section CLO attainment = ΣT/ΣN over distinct eligible evidence | 5.14.4 | M | Yes | Spec |
| CAL-007 | Course CLO attainment across sections from unrounded sums | 5.14.5 | M | Yes | Spec |
| CAL-008 | PLO attainment directly from distinct underlying evidence, never from CLO means | 5.14.6 | M | Yes | Spec |
| CAL-009 | Deduplicate repeated mapping paths at every level | 5.14.7 | M | Yes | Spec |
| CAL-010 | Shared-course evidence reused across programs through each program's mappings | 5.14.8 | M | Yes | Spec |
| CAL-011 | Accreditation outcome attainment from distinct evidence (per program) | 5.14.9 | M | No (first post-MVP release) | Spec; R-07 (D-060) |
| CAL-012 | Multi-term aggregation with compatibility checks, using term-effective mappings | 5.14.14 | M | No | Approved (Q-15, D-032) |
| CAL-013 | Official eligibility rules (finalized, term-effective curriculum and mappings, direct evidence) | 5.14.6 | M | Yes | Approved (Q-14, D-031) |
| CAL-014 | Exact arithmetic; rounding only at presentation; exact threshold comparisons | 5.14.15 | M | Yes | Spec + Review (METH-06) |
| CAL-015 | Each result records its methodology version, rules and evidence versions | 5.14.15 | M | Yes | Spec |
| CAL-016 | A single reusable engine; levels differ only in their eligibility queries | 5.14.16, 6.3 | M | Yes | Spec |
| CAL-017 | Distinguish not assessed, insufficient evidence, incomplete coverage and low attainment | 5.14.13 | M | Yes | Spec |
| CAL-018 | Report assessed CLOs relative to mapped CLOs (and to expected CLOs) | 5.14.13 | M | Yes | Spec + Review |
| CAL-019 | Equal-weighted CLO diagnostic (definition per AMB-05) | 5.14.11 | M | Yes | Approved (Q-22, D-039) |
| CAL-020 | Configurable threshold for the official-versus-diagnostic difference (default 0.50) | 5.14.11 | D | Yes | Approved (Q-22, D-039); institution-wide Administrator setting (Q-58, D-077) |
| CAL-021 | Equal-weighted-instrument diagnostic | — | R | — | Rejected (Q-05, D-022) |
| CAL-022 | Contribution analysis: datasets, N, instruments, courses, sections, CLOs, component means, relative shares, coverage | 5.14.12 | M | Partial (dataset, course and instrument shares; dichotomous share, D-082) | Spec; Q-62 (D-082) |
| CAL-023 | Disproportionate-contribution warnings (defaults: instrument 50%, course 60%) | 5.14.12 | M | Yes | Spec; defaults approved (Q-22, D-039); institution-wide Administrator settings (Q-58, D-077) |
| CAL-024 | Overlap detection and disclosure at each aggregation level | 5.12 | R | — | Rejected (Q-06, D-023); within-instrument overlap is prevented by CMP-008 |
| CAL-025 | Alternative official methodologies (equal CLO, course or instrument weighting; configurable weights) | 5.14.11 | F | No | Spec |
| CAL-026 | Retrospective analysis under a different methodology, never overwriting the original | 5.20 | F | No | Spec |
| CAL-027 | Contribution analysis discloses each instrument's selection mode, mapped item count, observations and share | 5.14.12 | M | Yes | Approved (R-01, D-065) |
| CAL-028 | Identify group-graded instruments (one observation per student, as recorded) and disclose their observations | 5.14.10 | M | Yes | Approved (Q-46, D-063) |

### 4.12 Statistics and Distributions (STA)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| STA-001 | Statistics: N, number of datasets, mean, median, standard deviation, minimum and maximum, quartiles, frequencies, % ≥ threshold | 5.15 | M | Yes | Spec |
| STA-002 | Documented conventions (population SD, type-7 quantiles, inclusive thresholds, half-up rounding) | 5.15 | M | Yes | Approved (Q-40, D-057) |
| STA-003 | Distinguish observations, valid scores and unique students; never claim unique students | 5.15 | M | Yes | Spec |
| STA-004 | Pooled distributions at the component, instrument, section CLO, course CLO, PLO and accreditation outcome levels | 5.15.1 | M | Yes (accreditation per Q-31) | Spec |
| STA-005 | Each pooled-distribution mean equals the official attainment exactly | 5.15.1 | M | Yes | Spec |
| STA-006 | Histograms are for display only; official means come from exact data | 5.15.1 | M | Yes | Spec |
| STA-007 | Three distinct target measures (mean target, observation threshold, % target) with precedence | 5.15.2 | M | Yes | Approved (Q-22, D-039) |
| STA-008 | Configurable performance categories, set per program by Directors and updatable without changing finalized results; initial values per D-081 | 5.15.2 | D | No | Spec; Q-61 amended (D-081) |
| STA-009 | Diagnostic distributions (of CLO, section and course attainment) | 5.15.3 | D | No | Spec |
| STA-010 | No inferential statistics unless their assumptions are justified | 5.15.4 | M | Yes | Spec (constraint) |
| STA-011 | Statistical limitations are communicated in reports | 5.15.4 | M | Yes | Spec |

### 4.13 Submission Workflow (WKF)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| WKF-001 | Statuses: Not Started, In Progress, Submitted, Returned for Revision, Finalized (plus "Not Required") | 5.16 | M | Yes | Spec + Review |
| WKF-002 | Save drafts | 5.16 | M | Yes | Spec |
| WKF-003 | Submit; Director review; return for revision | 5.16 | M | Yes | Spec |
| WKF-004 | Directors cannot modify instructor evidence | 5.16 | M | Yes | Spec |
| WKF-005 | Finalized assessments are protected; corrections create new versions | 5.16 | M | Yes | Spec |
| WKF-006 | One workflow per section, regardless of how many programs use the course | 5.16 | M | Yes | Spec |
| WKF-007 | Finalization and reopening authority | 5.16 | M | Yes | Approved (Q-19, D-036); shared courses use the course's responsible program (Q-57, D-076) |
| WKF-008 | Program-level report finalization for a period, creating an immutable snapshot | 5.17.7 | M | Yes | Approved (Q-19, D-036) |
| WKF-009 | Email notifications | — | D | No | Approved (Q-35, D-052) |

### 4.14 Reporting and Visualization (RPT)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| RPT-001 | Reports at any time, with preliminary and finalized results clearly distinguished | 5.17 | M | Yes | Spec |
| RPT-002 | Report filters (term, range, year, cycle, unit, program, course, section, instructor, PLO, CLO, framework, instrument type) | 5.17 | M | Partial (term, program, course, section, outcome) | Spec |
| RPT-003 | Section-level report | 5.17.1 | M | Yes | Spec |
| RPT-004 | Course-level report, including per-section instruments and observation counts (D-082) | 5.17.2 | M | Yes (excluding trends) | Spec; Q-62 (D-082) |
| RPT-005 | Program-level report, including the diagnostic, contributions and coverage | 5.17.3 | M | Yes (excluding trends) | Spec |
| RPT-006 | Traceability from a PLO result to CLOs, courses, sections, instruments and evidence | 5.17.3 | M | Yes | Spec |
| RPT-007 | Identify shared-course evidence in program reports | 5.17.3 | M | Yes | Spec |
| RPT-008 | Accreditation reports | 5.17.4 | M | No (first post-MVP release) | Spec; R-07 (D-060) |
| RPT-009 | Historical trend reporting | 5.17.2, 5.17.3 | M | No | Spec |
| RPT-010 | Dashboards (completion, targets, coverage, disproportion, diagnostic gaps) | 5.17.5 | D | Partial (completion status) | Spec |
| RPT-011 | Core visualizations: histogram, actual versus target, contribution chart, official versus diagnostic comparison | 5.17.6 | M | Yes | Review (selection) |
| RPT-012 | Other visualizations (box plots, stacked distributions, section comparisons, heatmaps, trends) | 5.17.6 | D | No | Spec |
| RPT-013 | Every visualization states its period, methodology, N and meaning; accessible data-table alternatives | 5.17.6, 6.2 | M | Yes | Spec + Review |
| RPT-014 | Finalized report metadata (period, sections, versions, methodology, targets, rules, date) | 5.17.7 | M | Yes | Spec |
| RPT-015 | Reproduce finalized reports (snapshot plus verified recomputation) | 5.17.7 | M | Yes | Approved (Q-38, D-055) |
| RPT-016 | Avoid misleading cross-program comparisons | 5.17.5 | M | Yes | Spec |
| RPT-017 | Section-level detail visibility rules for cross-program viewers | 5.2.2 | M | Yes | Approved (Q-18, D-035) |

### 4.15 Findings and Export (FND, EXP)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| FND-001 | Instructor findings per section and CLO | 5.18 | M | Yes | Spec |
| FND-002 | Director findings per course, CLO, PLO, program, accreditation outcome and period | 5.18 | M | Yes (accreditation-outcome findings post-MVP per R-07) | Spec |
| FND-003 | Findings are linked to the results and report versions they interpret | 5.18 | M | Yes | Spec |
| FND-004 | Rule-based indicators, distinguished from formal findings | 5.18 | D | Partial (the warnings from CAL-020 and CAL-023) | Spec |
| EXP-001 | CSV export of results | 5.19 | M | Yes | Spec |
| EXP-002 | Markdown or plain-text export of findings and summaries (for pasting into Watermark) | 5.19 | M | Yes | Spec |
| EXP-003 | Watermark-specific assessment package | 5.19 | F | No | Deferred (Q-30, D-047); depends on DSU's Watermark modules |
| EXP-004 | PDF export | 5.19 | D | TBD | Spec ("evaluate") |
| EXP-005 | Excel export | 5.19 | D | No | Spec |
| EXP-006 | JSON export | 5.19 | D | No | Spec |
| EXP-007 | Watermark API integration | 5.19 | F | No | Spec (optional enhancement) |
| EXP-008 | Exports are safe against spreadsheet formula injection | 6.1 | M | Yes | Review (SEC-04) |
| EXP-009 | General results and findings export package (Markdown report plus CSV files; contents per review §13.7) | 5.19 | M | Yes | Approved (Q-30, D-047); contents R-06 approved (D-065) |

### 4.16 History and Audit (HIS, AUD)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| HIS-001 | Changes to any entity listed in §5.20 never alter finalized results | 5.20 | M | Yes | Spec |
| HIS-002 | Versioning strategy (immutable versions, effective dating and snapshots, scoped per SIMP-04) | 5.20 | M | Yes | Spec; designed in P4/P5 |
| HIS-003 | Results from different definitions or methodologies are labelled when shown together | 5.20 | M | Yes | Spec |
| AUD-001 | Audit trail of the actions listed in §5.21 | 5.21 | M | Yes | Spec |
| AUD-002 | Audit records: user, timestamp, entity, action, previous and new values | 5.21 | M | Yes | Spec |
| AUD-003 | Audit records contain no student information; append-only | 5.21 | M | Yes | Spec + Review (SEC-07) |
| AUD-004 | Administrators can access audit logs | 5.2.1 | M | Yes | Spec |

### 4.17 Nonfunctional Requirements (NFR)

| ID | Requirement | Spec § | Class | MVP | Status |
|---|---|---|---|---|---|
| NFR-SEC-001 | Secure authentication and authorization; least privilege; deny by default | 6.1 | M | Yes | Spec |
| NFR-SEC-002 | TLS in transit; encryption at rest for the database, backups and secrets | 6.1 | M | Yes | Spec + Review (CON-01) |
| NFR-SEC-003 | Canvas credentials: personal access tokens are not used (not permitted at DSU); any LTI 1.3 tokens are encrypted, minimally scoped and revocable | 6.1 | M | When LTI is used | Approved (Q-28, D-045) |
| NFR-SEC-004 | Hardened file handling: XML external entities, zip bombs, zip slip, size and type limits, macro-enabled files rejected | 6.1 | M | Yes | Review (SEC-04) |
| NFR-SEC-005 | Protection against the OWASP Top 10 classes of vulnerability | 6.1 | M | Yes | Spec |
| NFR-SEC-006 | Privacy-safe logging and error reporting (no request bodies on import endpoints) | 5.11.4 | M | Yes | Review (SEC-02) |
| NFR-SEC-007 | Local password security: Argon2id (or equivalent) hashing, minimum 12 characters, breached-password check, throttling and lockout, secure session handling | 6.1 | M | Yes | Approved (R-05, D-065) |
| NFR-USA-001 | An intuitive, responsive web interface for infrequent users | 6.2 | M | Yes | Spec |
| NFR-USA-002 | Minimal repetitive entry; reusable mappings; bulk operations | 6.2 | M | Partial | Spec |
| NFR-USA-003 | Clear status, validation messages and explanations of duplication and weighting | 6.2 | M | Yes | Spec |
| NFR-USA-004 | WCAG 2.2 Level AA | 6.2 | M | Yes | Spec ("should target"; treated as mandatory) |
| NFR-ARC-001 | Modular monolith with separated UI, business logic, data access, calculation and integrations | 6.3 | M | Yes | Spec |
| NFR-ARC-002 | Relational database with integrity constraints and migrations | 6.3 | M | Yes | Spec |
| NFR-ARC-003 | Documented backend API (internal consumers in the MVP) | 6.3 | M | Yes | Spec + Review (MIS-16) |
| NFR-ARC-004 | Automated testing; configuration; logging; error handling | 6.3 | M | Yes | Spec |
| NFR-ARC-005 | Backup and recovery: RPO 4 months, RTO 1 week; a documented restore procedure the owner can run | 6.3 | M | Yes | Approved (Q-45, D-062) |
| NFR-ARC-006 | A justified technology stack; avoid proprietary dependencies. The owner is familiar with Python/Flask, React and MySQL; any different stack requires the owner's permission. | 6.3 | M | Yes | Approved (Q-27, D-044) |
| NFR-INT-001 | Referential integrity; no duplicate academic entities | 6.4 | M | Yes | Spec |
| NFR-INT-002 | Duplicate-import prevention; no inflation of observation counts | 6.4 | M | Yes | Spec |
| NFR-INT-003 | Validation before calculation; consistency between evidence and derived statistics | 6.4 | M | Yes | Spec |
| NFR-PRF-001 | Supports university-wide scale (multiple colleges, years of history, concurrent users). Sizing target: about 20 users and 60 sections per term; response-time targets set in P4 | 6.5 | M | Partial (pilot scale) | Approved sizing (Q-45, D-062) |
| NFR-PRF-002 | Efficient distinct-evidence resolution over complex mappings | 6.5 | M | Yes | Spec |
| NFR-OPS-001 | Deployment on an existing server in DSU's cloud tenancy; operated and supported by the owner, so deployment, backup, restore and upgrade must be documented for a single operator | — | M | Yes | Approved (Q-26, Q-45; D-043, D-062) |
| NFR-OPS-002 | Retain evidence and finalized results for at least 10 years, subject to the DSU records schedule | — | M | Yes | Approved (Q-33, D-050) |
| NFR-DOC-001 | Markdown documentation for Administrators, Directors, Instructors, developers and system administrators | 7 (Phase 8) | M | Partial (Instructor and Director quick guides) | Spec |
| NFR-TST-001 | Calculation property tests (the 10 properties in spec §7 Phase 8), plus overlap and exact-threshold cases | 7 (Phase 8) | M | Yes | Spec + Review |
| NFR-TST-002 | Privacy tests: seeded synthetic identifiers must not be recoverable from any storage, log or temporary location | 7 (Phase 8) | M | Yes | Spec |
| NFR-TST-003 | Tests for the role and permission matrix | 7 (Phase 8) | M | Yes | Spec |

### 4.18 Explicitly Out of Scope (X)

| ID | Exclusion | Source |
|---|---|---|
| X-001 | Student records, student entities or student-level tracking | §4.1 |
| X-002 | Student Information System functionality | §5.1 |
| X-003 | Curriculum management system functionality | §5.6 |
| X-004 | Corrective action planning, resource requests, implementation tracking, closing the loop | §2.5, §5.18 |
| X-005 | Student-level or cohort attainment; unique-student attainment rates | §5.15.4 |
| X-006 | Replacing Watermark | §2.5 |
| X-007 | A full assessment-plan module (PLO rotation schedules, methods, responsibilities) | Approved (Q-12, D-029) |
| X-008 | Storage of student work samples or artifacts | Review (implied by §4.1; confirm) |
| X-009 | Inferential statistics or significance claims without justified assumptions | §5.15.4 |
| X-010 | Additional primary roles | §4.6; Approved (Q-17, D-034) |

---

## 5. Candidate MVP Summary

This is a mapping of the specification's MVP list (§7 Phase 6) to the catalogue, with the review's proposed adjustments.

| # | Spec MVP item | Catalogue IDs | Notes |
|---|---|---|---|
| 1 | Establish a program | ORG-001, ORG-002 | |
| 2 | Establish PLOs | PLO-001, PLO-002 | |
| 3 | Courses and CLOs | CRS-001 – CRS-003, CLO-001 – CLO-003 | |
| 4 | CLO → PLO mappings | MAP-001, MAP-002, MAP-004, MAP-005 | |
| 5 | Sections and instructors | SCT-001 – SCT-004, SCT-006, USR-005 | Bulk import SCT-007 in the MVP (D-061) |
| 6 | Import scores (at least one mechanism) | IMP-001, IMP-002, IMP-004, IMP-007 – IMP-010, PRV-* | Standardized CSV, manual entry and Canvas gradebook CSV |
| 7 | Map instruments and components to CLOs | CMP-001, CMP-002, CMP-004 – CMP-006, CMP-008, CMP-010 | Exclusive selection mode (D-022); grouping excluded (D-024) |
| 8 | Score-frequency storage | EVD-001 – EVD-007 | |
| 9 | Section and course CLO attainment | CAL-001 – CAL-007, CAL-014 – CAL-017 | |
| 10 | PLO attainment from distinct evidence | CAL-008 – CAL-010, CAL-013 | |
| 11 | No duplicate inflation | CAL-009, CMP-008, IMP-009, NFR-TST-001 | |
| 12 | Reports and pooled distributions | RPT-001, RPT-003 – RPT-007, RPT-011, RPT-013, STA-001 – STA-007 | |
| 13 | Basic contribution information | CAL-022 (partial), CAL-023, CAL-027 | |
| 14 | Equal-weighted diagnostic | CAL-019, CAL-020 | |
| 15 | Document and export findings | FND-001 – FND-003, EXP-001, EXP-002, EXP-008, EXP-009 | General export (D-047); Watermark packaging deferred |
| 16 | Preserve finalized records | HIS-001 – HIS-003, WKF-005, WKF-008, RPT-014, RPT-015, AUD-* | |
| **Addition** | ABET framework and 1:1 adoption for the CS pilot | ORG-004, ACR-001 – ACR-003 | R-07 approved (D-060). Accreditation calculation and reports (CAL-011, RPT-008) in the first post-MVP release. |
| **Addition** | Small-population controls | PRV-007, PRV-010 – PRV-012 | Approved (D-019, D-064 – D-067); sections with fewer than 5 students withheld and recorded; details confirmed (Q-52, D-069) |
| **Addition** | Expected-evidence designation | MAP-006, SCT-006 | Approved (D-029) |
| **Addition** | Program report finalization | WKF-008 | Approved (D-036) |
| **Addition** | Local and OIDC authentication | USR-008, USR-011 – USR-013, NFR-SEC-007 | Approved (D-042); R-05 approved (D-065) |
| **Addition** | Administrator-defined terms and sessions | TRM-001, TRM-002, TRM-005, TRM-006 | Approved (D-030); R-04 approved (D-065) |

**First post-MVP release (candidate):** multi-term aggregation and trends (CAL-012, RPT-009, the remainder of TRM-005); accreditation-organized calculation and reports (CAL-011, RPT-008); cross-term mapping reuse (CMP-007); Excel import and export; PDF export; additional visualizations and dashboards; email notifications (WKF-009); self-service password reset; and LTI 1.3 integration, if DSU approves it and Phase 3 shows it to be useful.

## 6. Counts

| Class | Count |
|---|---:|
| Mandatory (M) | 188 |
| Desirable (D) | 18 |
| Future (F) | 11 |
| Out of scope (X) | 10 |
| Rejected (R) | 3 |
| **Total catalogued** | **230** |

These are exact counts of this draft catalogue. They will change as open questions are resolved and the SRS is finalized.
