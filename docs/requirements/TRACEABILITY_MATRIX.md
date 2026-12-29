# Requirements Traceability Matrix — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/requirements/TRACEABILITY_MATRIX.md` |
| Version | 1.6 (accompanies SRS v1.6); §5 Requirement to Test added in Phase 8 (I-0, 2026-12-02; I-1, 2026-12-03; I-2, 2026-12-05) |
| Date | 2026-11-27 (v0.1); 2026-11-28 (v0.2 – v0.4, v1.0 – v1.4); 2026-11-29 (v1.5, v1.6) |
| Generated from | `REQUIREMENTS_PRIORITIZATION.md` v0.11 (requirements, classes, sources) and `SRS.md` v1.6 (stories; requirement-to-AC map, Appendix A; NFR verification, §5) |

## 1. How to Read This Matrix

- **Source** gives the specification section and the decisions (D-), questions (Q-), rules (R-) and proposals (PD-) cited in the catalogue's status column.
- **Stories** lists the SRS user stories that cover the requirement. Their acceptance criteria are in `SRS.md` §4.
- **Acceptance criteria** lists the specific criteria that verify the requirement (SRS Appendix A). For NFRs, the method stated in SRS §5 follows.
- **Not covered in the MVP** states any part of the requirement outside the MVP or completed in a later phase.
- A requirement counts as covered only when it has at least one acceptance criterion or a §5 verification. Story membership alone does not count (changed in v0.2 after REV-005 SRS-001-06).
- **Release** is MVP, MVP (partial), Post-MVP, Future, Excluded or Rejected.
- Later phases append columns for design elements (P4 – P6) and test cases (P8 – P9).

## 2. Coverage Summary

| Measure | Count |
|---|---:|
| Catalogued requirements | 230 |
| In the MVP (full or partial) | 187 |
| MVP requirements with specific acceptance criteria or a §5 verification | 187 |
| MVP requirements with a stated uncovered part | 13 |
| MVP requirements without coverage | 0 |
| User stories | 35 |
| Acceptance criteria | 186 |

## 3. Matrix


### 4.1 Institutional and Academic Structure (ORG)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| ORG-001 | Maintain academic units (colleges, departments) and their hierarchy | §5.1 | M | MVP | US-04 | AC-04.4 | — |
| ORG-002 | Maintain academic programs with a unique internal identifier, owning unit and level (undergraduate or gradu… | §5.1 | M | MVP | US-04 | AC-04.1 | — |
| ORG-003 | Support renaming, merging, reorganizing and discontinuing units and programs without altering historical re… | §5.1 | M | MVP (partial) | US-04 | AC-04.2, AC-04.4 | Merging and reorganizing units and programs: post-MVP |
| ORG-004 | Maintain accreditation agencies and versioned frameworks (agency, designation, commission, version, effecti… | §5.1, 5.5 ; D-060, R-07 | M | MVP | US-09 | AC-09.1 | — |
| ORG-005 | The application is not a Student Information System and contains no student entity | §5.1, 4.1 | M | MVP | US-04 | AC-04.3 | — |

### 4.2 Users, Roles and Access Control (USR)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| USR-001 | The Administrator creates, modifies and deactivates user accounts | §5.2.1 | M | MVP | US-01 | AC-01.1, AC-01.4, AC-01.6 | — |
| USR-002 | Three roles (Administrator, Director, Instructor); a user may hold several | §5.2 | M | MVP | US-01 | AC-01.1, AC-01.3 | — |
| USR-003 | Permissions are scoped to academic resources: Director → program, department or college; Instructor → secti… | §5.2 ; D-034, Q-17 | M | MVP | US-03 | AC-01.1, AC-03.1, AC-03.3, AC-03.5 | — |
| USR-004 | Authorization is enforced in both the user interface and the backend API | §5.2 | M | MVP | US-03 | AC-03.1, AC-03.4 | — |
| USR-005 | A Director creates or provisions instructor accounts within scope | §5.2.2 | M | MVP | US-01 | AC-01.2 | — |
| USR-006 | A cross-program Director sees course-level aggregates of other units' courses in the curriculum; no section… | §5.2.2 ; D-035, Q-18 | M | MVP | US-03 | AC-03.2 | — |
| USR-007 | Read-only stakeholder access (deans, OIE, accreditation liaisons) through read-only scope | §5.2 ; D-034, Q-17 | M | MVP | US-03 | AC-03.3 | — |
| USR-008 | Authentication by local accounts and an external OAuth 2.0/OIDC provider (for example, self-hosted Authenti… | §6.1 ; D-042, D-065, D-078, D-079, Q-25, Q-59, Q-60, R-05 | M | MVP | US-02 | AC-02.1 – AC-02.5, AC-02.12 | — |
| USR-009 | Bulk user provisioning from CSV | §6.2 | D | Post-MVP | US-01 | — (not in MVP) | — |
| USR-010 | A Director or Administrator may reassign a section's assessment, with an audited reason. Self-submitted ass… | §5.16 ; D-037, Q-20 | M | MVP | US-27 | AC-27.3, AC-27.6 | — |
| USR-011 | Account linking: an external identity is linked only by an Administrator, or by a verified email matching e… | §6.1 ; D-065, R-05 | M | MVP | US-02 | AC-01.5, AC-02.5, AC-02.11 | — |
| USR-012 | Administrator-initiated password reset (one-time credential, forced change, audited); self-service email re… | §6.1 ; D-065, R-05 | M | MVP | US-02 | AC-02.6 | Self-service email reset: post-MVP |
| USR-013 | Disable local or OIDC login per user; disable local login globally (keeping a break-glass Administrator); d… | §6.1 ; D-065, R-05 | M | MVP | US-02 | AC-01.4, AC-02.7, AC-02.8 – AC-02.10 | — |

### 4.3 Academic Terms and Periods (TRM)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| TRM-001 | Administrator-defined terms and sessions: code, name, type, academic year (assigned), start and end dates (… | §5.3 ; D-030, D-065, Q-13, R-04 | M | MVP | US-05 | AC-05.1, AC-05.4, AC-05.5 | — |
| TRM-002 | Term codes are identifiers only. Ordering uses an Administrator-assigned sequence; sessions inherit their p… | §5.3 ; D-065, R-04 | M | MVP | US-05 | AC-05.1, AC-05.4 | — |
| TRM-003 | Create, update, activate, close and reopen terms | §5.3 | M | MVP | US-05 | AC-05.4 | — |
| TRM-004 | Terms define the effective periods of entities, mappings and records | §5.3 | M | MVP | US-05 | AC-05.1, AC-11.6 | — |
| TRM-005 | Reporting periods as explicit term sets (a parent term with or without its sessions, academic years, named… | §5.14.14 ; D-065, Q-13, R-04 | M | MVP (partial) | US-05 | AC-05.2 | Academic years and named cycles: post-MVP |
| TRM-006 | Optional single-level parent-term relationship for sessions; versions effective by sequence, so sessions us… | §5.3 ; D-065, R-04 | M | MVP | US-05 | AC-05.1, AC-05.3 | — |

### 4.4 Outcomes (PLO, CLO, ACR)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| PLO-001 | Directors maintain PLOs (code, title, description, effective terms, status, target) | §5.4 | M | MVP | US-07 | AC-07.4 | — |
| PLO-002 | PLO revisions never overwrite the versions used by prior assessments | §5.4 | M | MVP | US-07 | AC-07.1 | — |
| PLO-003 | Distinguish correction, revision, replacement and discontinuation; record comparability | §5.4, 5.20 ; D-032, Q-15 | M | MVP (partial) | US-07 | AC-07.2, AC-28.3 | — |
| CLO-001 | CLOs per course (code, description, effective terms, status, target) | §5.7 | M | MVP | US-08 | AC-08.3 | — |
| CLO-002 | CLO versioning; no retroactive change to completed assessments | §5.7 | M | MVP | US-08 | AC-08.4 | — |
| CLO-003 | CLOs are maintained by the owning unit; other programs map to them without modifying them | §5.7 | M | MVP | US-08 | AC-08.1 | — |
| CLO-004 | Revision of a shared CLO flags other programs' mappings for confirmation | §5.7, 5.8 ; D-038, Q-21 | M | MVP | US-08 | AC-08.2 | — |
| ACR-001 | Maintain accreditation outcomes within versioned frameworks | §5.5 ; D-060, R-07 | M | MVP | US-09 | AC-09.1 | — |
| ACR-002 | Many-to-many, effective-dated PLO ↔ accreditation outcome mappings | §5.5 ; D-060, R-07 | M | MVP | US-09 | AC-09.4 | — |
| ACR-003 | Adopt framework outcomes as PLOs without duplication (1:1 mapping created from the framework text); needed… | §5.5 ; D-060, R-07 | M | MVP | US-09 | AC-09.2 | — |
| ACR-004 | Cross-program institutional or general-education frameworks | §2.1 ; D-033, Q-16 | F | Future | — | — (not in MVP) | — |

### 4.5 Courses, Curricula and Sections (CRS, SCT)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| CRS-001 | Courses (subject, number, title, credits, owning unit, responsible program (D-076), effective terms, status… | §5.6 | M | MVP | US-06, US-11 | AC-06.1, AC-06.5, AC-06.6, AC-11.8 | — |
| CRS-002 | Distinguish course ownership from inclusion in a curriculum | §5.6 | M | MVP | US-06 | AC-06.1 | — |
| CRS-003 | Effective-dated program–course associations | §5.6 | M | MVP | US-06 | AC-06.1, AC-06.6, AC-11.8 | — |
| CRS-004 | Required or elective designation of program–course associations | §5.6 | D | MVP | US-06 | AC-06.2 | — |
| CRS-005 | Identify courses contributing evidence to a program | §5.6 | M | MVP | US-06 | AC-06.3 | — |
| CRS-006 | Not a curriculum management system; minimal curriculum data only | §5.6 | M | MVP | US-06 | AC-06.4 | — |
| SCT-001 | Sections: course, term, alphanumeric section number with leading zeros preserved, instructors, Canvas ID, C… | §5.9 | M | MVP | US-11 | AC-11.1 | — |
| SCT-002 | Directors create and modify sections and assign one or more instructors | §5.9 | M | MVP | US-11 | AC-11.7 | — |
| SCT-003 | Monitor progress; identify sections without completed assessments | §5.9 | M | MVP | US-11 | AC-11.5 | — |
| SCT-004 | Each section is bound to the applicable CLO versions and mapping versions | §5.9 | M | MVP | US-11 | AC-11.6 | — |
| SCT-005 | Section groups for combined Canvas shells of the same course | §5.9 ; D-021, Q-04 | M | MVP | US-11 | AC-11.3 | — |
| SCT-006 | "Assessment required" flag per section | §5.14.13 ; D-029, Q-12 | M | MVP | US-11 | AC-11.4 | — |
| SCT-007 | Bulk import of courses, sections and instructor assignments from CSV *(v0.10: "assignments" clarified per M… | §6.2 ; D-051, D-061, Q-34, Q-44 | D | MVP | US-11 | AC-11.2, AC-11.8, AC-11.9 | — |
| SCT-008 | Automated SIS section import | §5.9 | F | Future | — | — (not in MVP) | — |

### 4.6 Curriculum Mapping (MAP)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| MAP-001 | Many-to-many, program-specific CLO → PLO mappings | §5.8 | M | MVP | US-10 | AC-10.1 | — |
| MAP-002 | Effective-dated or versioned mappings with history preserved | §5.8 | M | MVP | US-10 | AC-10.1 | — |
| MAP-003 | Curriculum map views: course–program, course–CLO, CLO–PLO, PLO–accreditation outcome | §5.8 | M | MVP (partial) | US-10 | AC-10.5 | — |
| MAP-004 | Gap analysis: unmapped PLOs and CLOs, contributing courses, insufficient coverage, multiple mapping paths | §5.8 | M | MVP | US-10 | AC-10.2 | — |
| MAP-005 | Distinguish "addressed in the curriculum" from "evidence collected" | §5.8 | M | MVP | US-10 | AC-10.3 | — |
| MAP-006 | Expected-evidence designation per program and term or cycle | §5.14.13 ; D-029, Q-12 | M | MVP | US-10 | AC-10.4 | — |
| MAP-007 | Introduced / Reinforced / Mastered attribute (descriptive only; usable as a report breakdown) | §5.8 ; D-056, Q-39 | D | Post-MVP | US-10 | — (not in MVP) | — |
| MAP-008 | Curriculum mapping heatmap visualization | §5.17.6 | D | Post-MVP | US-10 | — (not in MVP) | — |
| MAP-009 | Alternative weighting on mappings | §5.8 | F | Future | — | — (not in MVP) | — |

### 4.7 Assessment Instruments and Component Mapping (INS, CMP)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| INS-001 | Instruments per section: name, type, date, source system, external ID, maximum score, import and revision i… | §5.10 | M | MVP | US-12 | AC-12.5 | — |
| INS-002 | Components: code or title, description, maximum score, minimum score (for nonzero-minimum rubrics), type, a… | §5.10 ; D-023, D-065, Q-06, R-01 | M | MVP | US-12 | AC-12.1 | — |
| INS-003 | Instruments, components, evidence and mappings are distinct entities | §5.10 | M | MVP | US-12 | AC-12.4 | — |
| INS-004 | Evidence classification: direct or indirect | — ; D-028, Q-11 | M | MVP | US-12 | AC-12.3 | — |
| CMP-001 | Map an instrument's overall score to one or more CLOs | §5.12 | M | MVP | US-18 | AC-18.1, AC-18.3, AC-18.5 | — |
| CMP-002 | Map individual questions or rubric criteria to one or more CLOs | §5.12 | M | MVP | US-18 | AC-18.3, AC-18.5 | — |
| CMP-003 | Grouped components (summed per student, transient linkage only; a group is item-level) | §5.12 ; D-024, Q-07 | M | Post-MVP | — | — (not in MVP) | — |
| CMP-004 | Distinguish the overall assignment score from the overall rubric score | §5.12 | M | MVP | US-12 | AC-12.2 | — |
| CMP-005 | Many-to-many component ↔ CLO mappings | §5.12 | M | MVP | US-18 | AC-18.3 | — |
| CMP-006 | Reuse mappings across sections in a term, with validation | §5.12 | M | MVP | US-19 | AC-19.1 | Cross-term reuse (CMP-007): post-MVP |
| CMP-007 | Reuse mappings across terms (mapping templates matched to new Canvas IDs) | §5.12, 6.2 | M | Post-MVP | — | — (not in MVP) | — |
| CMP-008 | Exclusive selection mode per instrument: map either one total-level component or any item-level components,… | §5.12 ; D-022, D-065, Q-05, Q-06, R-01 | M | MVP | US-18 | AC-18.1, AC-18.2, AC-19.1 | — |
| CMP-009 | Granularity guidance and warnings | §5.14.10 ; D-022, Q-05 | R | Rejected | — | — (not in MVP) | — |
| CMP-010 | Preview attainment before submission | §5.12 | M | MVP | US-20 | AC-20.1 | — |

### 4.8 Import (IMP)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| IMP-001 | Standardized CSV import of instruments, components, maximum scores and anonymous scores or frequencies, wit… | §5.11.3 | M | MVP | US-14 | AC-14.1, AC-14.2 | — |
| IMP-002 | Manual entry of scores and of score frequencies | §5.11.3 | M | MVP | US-14 | AC-14.6 | — |
| IMP-003 | Excel (XLSX) import | §5.11.3 | D | Post-MVP | — | — (not in MVP) | — |
| IMP-004 | Canvas file import (formats determined in Phase 3; at least the gradebook CSV; both New and Classic Quizzes… | §5.11.2 ; D-046, Q-29 | M | MVP | US-13 | AC-13.1, AC-13.8, AC-13.14 | File formats beyond the gradebook CSV are identified in Phase 3 and confirmed before Phase 7 (AS-01, AS-02, D-087) |
| IMP-005 | Associate definition files with performance files | §5.11.2 | M | MVP (partial) | US-13 | AC-13.9 | Candidate file pairs are identified in Phase 3 and become supported when test-only files show a stable item key (D-087, D-089) |
| IMP-006 | Canvas integration through an LTI 1.3 registration only (DSU constraint). No REST developer key, no persona… | §5.11.1 ; D-045, Q-28 | D | Post-MVP | — | — (not in MVP) | — |
| IMP-007 | Validate imports and give clear feedback on missing or inconsistent data | §5.11.2 | M | MVP | US-13 | AC-11.2, AC-13.6, AC-14.3, AC-14.4, AC-17.3 | — |
| IMP-008 | Modular import adapters feeding one standardized internal representation | §5.11.5 | M | MVP | US-13 | AC-13.10 | — |
| IMP-009 | Reimport handling: detect exact duplicates automatically, propose revisions, and have the user declare new… | §5.11.6 | M | MVP | US-16 | AC-16.1, AC-16.2 | — |
| IMP-010 | Apply the exceptional-data rules during import: an auto-assigned zero is valid; missing, excused, ungraded,… | §5.14.13 ; D-027, D-059, Q-10, Q-42, R-02 | M | MVP | US-17 | AC-17.4 | — |
| IMP-011 | Split combined-shell data by section during transient processing | §5.11.4 ; D-021, Q-04 | M | MVP | US-13 | AC-13.5 | — |
| IMP-012 | Import of LMS platforms other than Canvas | §5.11.5 | F | Future | — | — (not in MVP) | — |
| IMP-013 | Import of Canvas Outcomes / Learning Mastery Gradebook results (planned program-wide use at DSU) | — ; D-046, Q-29 | F | Future | — | — (not in MVP) | — |

### 4.9 Privacy (PRV)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| PRV-001 | No student names, institutional IDs, Canvas user IDs, emails, demographics, pseudonymous IDs or submission… | §4.1 | M | MVP | US-13 | AC-13.1 | — |
| PRV-002 | Identifiers are discarded before persistence; original files are not retained | §4.1 | M | MVP | US-13 | AC-13.1, AC-13.2 | — |
| PRV-003 | No identifiers in the database, file stores, logs, error reports, caches, queues, surviving temporary files… | §5.11.4 | M | MVP | US-13 | AC-13.1 | — |
| PRV-004 | No preserved ordering or relationships that would allow an individual record to be reconstructed | §5.11.4 | M | MVP | US-13 | AC-13.3 | — |
| PRV-005 | Transient processing has access control, retention limits and secure disposal | §5.11.4 | M | MVP | US-13 | AC-13.11, AC-13.12 | — |
| PRV-006 | Prefer client-side sanitization where practical (a preference; location decided in P4) | §5.11.4 ; D-041, Q-24 | D | TBD | — | — (not in MVP) | — |
| PRV-007 | Small-population controls: *k* = 5 (fixed); full-detail and restricted viewer classes; display suppression… | §6.1 ; D-019, D-064, D-065, D-066, D-069, D-071, Q-02, Q-48, Q-52 | M | MVP | US-31 | AC-15.5, AC-31.1, AC-31.2 | — |
| PRV-008 | No student information in findings or audit records (guidance and warnings) | §5.18, 5.21 | M | MVP | US-32 | AC-32.4, AC-34.2 | — |
| PRV-009 | Duplicate-detection fingerprints are computed only from sanitized data | §6.4 | M | MVP | US-13 | AC-16.3 | — |
| PRV-010 | Complementary suppression across disjoint parts and term units for restricted viewers; exports apply the re… | §6.1 ; D-065, D-066, R-03 | M | MVP | US-31 | AC-31.1, AC-31.3, AC-31.4 | — |
| PRV-011 | Non-retention below *k* students: evidence from a section (or section group) with fewer than *k* students i… | §4.1, 6.1 ; D-064, D-066, D-069, D-070, D-071, Q-47, Q-49, Q-52 | M | MVP | US-15, US-16 | AC-13.4, AC-13.11, AC-13.12, AC-14.3, AC-14.7, AC-15.1 – AC-15.3, AC-16.5 – AC-16.7, AC-35.2 | — |
| PRV-012 | Record of withheld evidence (section, instruments, reason, audit details; no student count, observation cou… | §6.1 ; D-067, Q-50 | M | MVP | US-15 | AC-15.1, AC-15.4, AC-23.3 | — |
| PRV-013 | Retention eligibility by import path: Gradebook CSV imports count eligible rows in memory; Canvas quiz Stud… | §4.1, 5.11.3 ; D-072, D-073, D-086, Q-55, Q-56, Q-63 | M | MVP | US-13, US-14 | AC-13.13, AC-14.2 – AC-14.5, AC-15.3 | — |

### 4.10 Evidence Storage (EVD)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| EVD-001 | Evidence is stored independently of outcome mappings | §4.3, 5.13 | M | MVP | US-21 | AC-21.6 | — |
| EVD-002 | Exact anonymous score-frequency distributions per component × section × evidence version | §5.13.1 | M | MVP | US-21 | AC-13.3, AC-17.4, AC-17.5 | — |
| EVD-003 | Raw scores and maximum scores retained as exact decimals | §5.13.1 | M | MVP | US-17 | AC-17.5 | — |
| EVD-004 | Evidence metadata: counts of valid, missing and excluded observations (by reason); source; timestamp; data-… | §5.13.2 | M | MVP | US-17 | AC-17.4, AC-17.5 | — |
| EVD-005 | Derived statistics are consistent with the evidence (whether computed, cached or persisted is decided in P4) | §5.13.2 | M | MVP | US-21 | AC-26.2 | — |
| EVD-006 | Evidence identity comes from provenance (source, component, section, version), never from score values | §5.13.4 | M | MVP | US-21 | AC-21.6 | — |
| EVD-007 | Evidence versioning; finalized versions are immutable | §5.11.6 | M | MVP | US-16 | AC-16.2, AC-16.4 | — |
| EVD-008 | Labelled summary-only (legacy) evidence class, excluded from official results | — ; Q-23, Q-32 | F | Future | — | — (not in MVP) | — |
| EVD-009 | An assessment context other than a section (program-level administrations) | — ; D-020, Q-03 | F | Future | — | — (not in MVP) | — |

### 4.11 Calculation Engine (CAL)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| CAL-001 | Normalize as raw / max × 5 (default) | §5.14.2 | M | MVP | US-17 | AC-17.1 | — |
| CAL-002 | Normalization rule for nonzero-minimum scales: (b) min–max, (score − min) / (max − min) × 5 | §5.14.2 ; D-025, D-058, Q-08, Q-41 | M | MVP | US-17 | AC-17.1 | — |
| CAL-003 | Cap and floor rules for extra-credit and negative scores, with counts reported | §5.14.2 ; D-026, Q-09 | M | MVP | US-17 | AC-17.2 | — |
| CAL-004 | An actual zero is a valid observation; missing data is never zero | §5.14.13 | M | MVP | US-17 | AC-17.4, AC-21.1 | — |
| CAL-005 | Component attainment = T/N; no valid observations → "not calculable" | §5.14.3 | M | MVP | US-21 | AC-21.1 | — |
| CAL-006 | Section CLO attainment = ΣT/ΣN over distinct eligible evidence | §5.14.4 | M | MVP | US-21 | AC-21.2 | — |
| CAL-007 | Course CLO attainment across sections from unrounded sums | §5.14.5 | M | MVP | US-21 | AC-21.3 | — |
| CAL-008 | PLO attainment directly from distinct underlying evidence, never from CLO means | §5.14.6 | M | MVP | US-22 | AC-22.1 | — |
| CAL-009 | Deduplicate repeated mapping paths at every level | §5.14.7 | M | MVP | US-22 | AC-18.4, AC-22.1 | — |
| CAL-010 | Shared-course evidence reused across programs through each program's mappings | §5.14.8 | M | MVP | US-22 | AC-22.2 | — |
| CAL-011 | Accreditation outcome attainment from distinct evidence (per program) | §5.14.9 ; D-060, R-07 | M | Post-MVP | — | — (not in MVP) | — |
| CAL-012 | Multi-term aggregation with compatibility checks, using term-effective mappings | §5.14.14 ; D-032, Q-15 | M | Post-MVP | — | — (not in MVP) | — |
| CAL-013 | Official eligibility rules (finalized, term-effective curriculum and mappings, direct evidence) | §5.14.6 ; D-031, Q-14 | M | MVP | US-22 | AC-22.3 | — |
| CAL-014 | Exact arithmetic; rounding only at presentation; exact threshold comparisons | §5.14.15 | M | MVP | US-21 | AC-21.4, AC-26.6 | — |
| CAL-015 | Each result records its methodology version, rules and evidence versions | §5.14.15 | M | MVP | US-22 | AC-22.4, AC-24.4 | — |
| CAL-016 | A single reusable engine; levels differ only in their eligibility queries | §5.14.16, 6.3 | M | MVP | US-21 | AC-21.5 | — |
| CAL-017 | Distinguish not assessed, insufficient evidence, incomplete coverage and low attainment | §5.14.13 | M | MVP | US-23 | AC-23.1 | — |
| CAL-018 | Report assessed CLOs relative to mapped CLOs (and to expected CLOs) | §5.14.13 | M | MVP | US-23 | AC-23.2 | — |
| CAL-019 | Equal-weighted CLO diagnostic (definition per AMB-05) | §5.14.11 ; D-039, Q-22 | M | MVP | US-24 | AC-24.1 – AC-24.3 | — |
| CAL-020 | Configurable threshold for the official-versus-diagnostic difference (default 0.50) | §5.14.11 ; D-039, D-077, Q-22, Q-58 | D | MVP | US-24 | AC-24.1, AC-24.4 | — |
| CAL-021 | Equal-weighted-instrument diagnostic | — ; D-022, Q-05 | R | Rejected | — | — (not in MVP) | — |
| CAL-022 | Contribution analysis: datasets, N, instruments, courses, sections, CLOs, component means, relative shares,… | §5.14.12 ; D-082, Q-62 | M | MVP (partial) | US-25 | AC-25.1, AC-25.3, AC-25.6 | — |
| CAL-023 | Disproportionate-contribution warnings (defaults: instrument 50%, course 60%) | §5.14.12 ; D-039, D-077, Q-22, Q-58 | M | MVP | US-25 | AC-25.2, AC-25.5 | — |
| CAL-024 | Overlap detection and disclosure at each aggregation level | §5.12 ; D-023, Q-06 | R | Rejected | — | — (not in MVP) | — |
| CAL-025 | Alternative official methodologies (equal CLO, course or instrument weighting; configurable weights) | §5.14.11 | F | Future | — | — (not in MVP) | — |
| CAL-026 | Retrospective analysis under a different methodology, never overwriting the original | §5.20 | F | Future | — | — (not in MVP) | — |
| CAL-027 | Contribution analysis discloses each instrument's selection mode, mapped item count, observations and share | §5.14.12 ; D-065, R-01 | M | MVP | US-18, US-25 | AC-18.5, AC-25.1 | — |
| CAL-028 | Identify group-graded instruments (one observation per student, as recorded) and disclose their observations | §5.14.10 ; D-063, Q-46 | M | MVP | US-25 | AC-25.4 | — |

### 4.12 Statistics and Distributions (STA)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| STA-001 | Statistics: N, number of datasets, mean, median, standard deviation, minimum and maximum, quartiles, freque… | §5.15 | M | MVP | US-26 | AC-26.1, AC-30.1 | — |
| STA-002 | Documented conventions (population SD, type-7 quantiles, inclusive thresholds, half-up rounding) | §5.15 ; D-057, Q-40 | M | MVP | US-26 | AC-26.1, AC-26.6 | — |
| STA-003 | Distinguish observations, valid scores and unique students; never claim unique students | §5.15 | M | MVP | US-26 | AC-26.3 | — |
| STA-004 | Pooled distributions at the component, instrument, section CLO, course CLO, PLO and accreditation outcome l… | §5.15.1 | M | MVP | US-26 | AC-26.2 | Accreditation-outcome level: with accreditation calculation, post-MVP (CAL-011) |
| STA-005 | Each pooled-distribution mean equals the official attainment exactly | §5.15.1 | M | MVP | US-26 | AC-26.2 | — |
| STA-006 | Histograms are for display only; official means come from exact data | §5.15.1 | M | MVP | US-26 | AC-26.4 | — |
| STA-007 | Three distinct target measures (mean target, observation threshold, % target) with precedence | §5.15.2 ; D-039, Q-22 | M | MVP | US-26 | AC-07.3, AC-07.5, AC-26.1 | — |
| STA-008 | Configurable performance categories, set per program by Directors and updatable without changing finalized… | §5.15.2 ; D-081, Q-61 | D | Post-MVP | — | — (not in MVP) | — |
| STA-009 | Diagnostic distributions (of CLO, section and course attainment) | §5.15.3 | D | Post-MVP | — | — (not in MVP) | — |
| STA-010 | No inferential statistics unless their assumptions are justified | §5.15.4 | M | MVP | US-26 | AC-26.5 | — |
| STA-011 | Statistical limitations are communicated in reports | §5.15.4 | M | MVP | US-26 | AC-26.5 | — |

### 4.13 Submission Workflow (WKF)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| WKF-001 | Statuses: Not Started, In Progress, Submitted, Returned for Revision, Finalized (plus "Not Required") | §5.16 | M | MVP | US-27 | AC-27.1 | — |
| WKF-002 | Save drafts | §5.16 | M | MVP | US-27 | AC-27.2 | — |
| WKF-003 | Submit; Director review; return for revision | §5.16 | M | MVP | US-27 | AC-27.2 | — |
| WKF-004 | Directors cannot modify instructor evidence | §5.16 | M | MVP | US-27 | AC-27.2 | — |
| WKF-005 | Finalized assessments are protected; corrections create new versions | §5.16 | M | MVP | US-16, US-27 | AC-16.4, AC-27.4 | — |
| WKF-006 | One workflow per section, regardless of how many programs use the course | §5.16 | M | MVP | US-27 | AC-27.5 | — |
| WKF-007 | Finalization and reopening authority | §5.16 ; D-036, D-076, Q-19, Q-57 | M | MVP | US-27 | AC-06.5, AC-27.3, AC-27.4, AC-27.8 | — |
| WKF-008 | Program-level report finalization for a period, creating an immutable snapshot | §5.17.7 ; D-036, Q-19 | M | MVP | US-28 | AC-28.1 | — |
| WKF-009 | Email notifications | — ; D-052, Q-35 | D | Post-MVP | — | — (not in MVP) | — |

### 4.14 Reporting and Visualization (RPT)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| RPT-001 | Reports at any time, with preliminary and finalized results clearly distinguished | §5.17 | M | MVP | US-29 | AC-29.1 | — |
| RPT-002 | Report filters (term, range, year, cycle, unit, program, course, section, instructor, PLO, CLO, framework,… | §5.17 | M | MVP (partial) | US-29 | AC-29.2 | Ranges, years, cycles, unit, instructor, framework and instrument-type filters: post-MVP |
| RPT-003 | Section-level report | §5.17.1 | M | MVP | US-29 | AC-29.5 | — |
| RPT-004 | Course-level report, including per-section instruments and observation counts (D-082) | §5.17.2 ; D-082, Q-62 | M | MVP | US-29 | AC-29.4 – AC-29.6 | Trends: post-MVP |
| RPT-005 | Program-level report, including the diagnostic, contributions and coverage | §5.17.3 | M | MVP | US-30 | AC-30.1 | — |
| RPT-006 | Traceability from a PLO result to CLOs, courses, sections, instruments and evidence | §5.17.3 | M | MVP | US-30 | AC-30.2 | — |
| RPT-007 | Identify shared-course evidence in program reports | §5.17.3 | M | MVP | US-30 | AC-30.3 | — |
| RPT-008 | Accreditation reports | §5.17.4 ; D-060, R-07 | M | Post-MVP | — | — (not in MVP) | — |
| RPT-009 | Historical trend reporting | §5.17.2, 5.17.3 | M | Post-MVP | — | — (not in MVP) | — |
| RPT-010 | Dashboards (completion, targets, coverage, disproportion, diagnostic gaps) | §5.17.5 | D | MVP (partial) | US-29 | AC-11.5 | MVP covers completion status only; target, coverage, disproportion and diagnostic dashboards are post-MVP |
| RPT-011 | Core visualizations: histogram, actual versus target, contribution chart, official versus diagnostic compar… | §5.17.6 | M | MVP | US-29 | AC-29.3 | — |
| RPT-012 | Other visualizations (box plots, stacked distributions, section comparisons, heatmaps, trends) | §5.17.6 | D | Post-MVP | — | — (not in MVP) | — |
| RPT-013 | Every visualization states its period, methodology, N and meaning; accessible data-table alternatives | §5.17.6, 6.2 | M | MVP | US-29 | AC-29.3 | — |
| RPT-014 | Finalized report metadata (period, sections, versions, methodology, targets, rules, date) | §5.17.7 | M | MVP | US-28 | AC-28.1 | — |
| RPT-015 | Reproduce finalized reports (snapshot plus verified recomputation) | §5.17.7 ; D-055, Q-38 | M | MVP | US-28 | AC-28.2, AC-28.4 | — |
| RPT-016 | Avoid misleading cross-program comparisons | §5.17.5 | M | MVP | US-30 | AC-30.4 | — |
| RPT-017 | Section-level detail visibility rules for cross-program viewers | §5.2.2 ; D-035, Q-18 | M | MVP | US-31 | AC-03.2, AC-31.1 | — |

### 4.15 Findings and Export (FND, EXP)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| FND-001 | Instructor findings per section and CLO | §5.18 | M | MVP | US-32 | AC-32.1 | — |
| FND-002 | Director findings per course, CLO, PLO, program, accreditation outcome and period | §5.18 | M | MVP | US-32 | AC-32.1 | Accreditation-outcome findings: post-MVP (R-07) |
| FND-003 | Findings are linked to the results and report versions they interpret | §5.18 | M | MVP | US-32 | AC-32.2 | — |
| FND-004 | Rule-based indicators, distinguished from formal findings | §5.18 | D | MVP (partial) | US-32 | AC-32.3 | — |
| EXP-001 | CSV export of results | §5.19 | M | MVP | US-33 | AC-33.1 | — |
| EXP-002 | Markdown or plain-text export of findings and summaries (for pasting into Watermark) | §5.19 | M | MVP | US-33 | AC-33.1 | — |
| EXP-003 | Watermark-specific assessment package | §5.19 ; D-047, Q-30 | F | Future | — | — (not in MVP) | — |
| EXP-004 | PDF export | §5.19 | D | TBD | — | — (not in MVP) | — |
| EXP-005 | Excel export | §5.19 | D | Post-MVP | — | — (not in MVP) | — |
| EXP-006 | JSON export | §5.19 | D | Post-MVP | — | — (not in MVP) | — |
| EXP-007 | Watermark API integration | §5.19 | F | Future | — | — (not in MVP) | — |
| EXP-008 | Exports are safe against spreadsheet formula injection | §6.1 | M | MVP | US-33 | AC-33.3 | — |
| EXP-009 | General results and findings export package (Markdown report plus CSV files; contents per review §13.7) | §5.19 ; D-047, D-065, Q-30, R-06 | M | MVP | US-33 | AC-33.1, AC-33.2 | — |

### 4.16 History and Audit (HIS, AUD)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| HIS-001 | Changes to any entity listed in §5.20 never alter finalized results | §5.20 | M | MVP | US-28 | AC-04.2, AC-28.2 | — |
| HIS-002 | Versioning strategy (immutable versions, effective dating and snapshots, scoped per SIMP-04) | §5.20 | M | MVP | US-28 | AC-07.1, AC-08.4, AC-11.6, AC-28.2 | — |
| HIS-003 | Results from different definitions or methodologies are labelled when shown together | §5.20 | M | MVP | US-28 | AC-28.3 | — |
| AUD-001 | Audit trail of the actions listed in §5.21 | §5.21 | M | MVP | US-34 | AC-34.1 | — |
| AUD-002 | Audit records: user, timestamp, entity, action, previous and new values | §5.21 | M | MVP | US-34 | AC-34.1 | — |
| AUD-003 | Audit records contain no student information; append-only | §5.21 | M | MVP | US-34 | AC-34.2 | — |
| AUD-004 | Administrators can access audit logs | §5.2.1 | M | MVP | US-34 | AC-34.3 | — |

### 4.17 Nonfunctional Requirements (NFR)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| NFR-SEC-001 | Secure authentication and authorization; least privilege; deny by default | §6.1 | M | MVP | US-03 | AC-03.4; Test: AC-03.4 role matrix; deny-by-default endpoint scan | — |
| NFR-SEC-002 | TLS in transit; encryption at rest for the database, backups and secrets | §6.1 | M | MVP | — | Inspection, test: TLS-only endpoints; database, backups and secrets encrypted at rest | — |
| NFR-SEC-003 | Canvas credentials: personal access tokens are not used (not permitted at DSU); any LTI 1.3 tokens are encr… | §6.1 ; D-045, Q-28 | M | MVP | — | Inspection: No personal access token use anywhere. Any LTI tokens are encrypted, minimally scoped and revocable. | — |
| NFR-SEC-004 | Hardened file handling: XML external entities, zip bombs, zip slip, size and type limits, macro-enabled fil… | §6.1 | M | MVP | US-13 | AC-13.6; Test: AC-13.6 | — |
| NFR-SEC-005 | Protection against the OWASP Top 10 classes of vulnerability | §6.1 | M | MVP | — | Test, review: OWASP Top 10 review and automated scanning before release | — |
| NFR-SEC-006 | Privacy-safe logging and error reporting (no request bodies on import endpoints) | §5.11.4 | M | MVP | US-13 | AC-13.7; Test: AC-13.7 | — |
| NFR-SEC-007 | Local password security: Argon2id (or equivalent) hashing, minimum 12 characters, breached-password check,… | §6.1 ; D-065, R-05 | M | MVP | US-02 | AC-02.1 – AC-02.3, AC-02.8; Test: AC-02.1 – AC-02.3, AC-02.8 | — |
| NFR-USA-001 | An intuitive, responsive web interface for infrequent users | §6.2 | M | MVP | — | Demonstration, usability test: First-time instructors complete import → map → submit with the in-app help only, in a moderated test with synthetic data | — |
| NFR-USA-002 | Minimal repetitive entry; reusable mappings; bulk operations | §6.2 | M | MVP (partial) | — | AC-11.2, AC-19.1; Demonstration, usability test: First-time instructors complete import → map → submit with the in-app help only, in a moderated test with synthetic data | — |
| NFR-USA-003 | Clear status, validation messages and explanations of duplication and weighting | §6.2 | M | MVP | — | AC-27.7; Demonstration, usability test: First-time instructors complete import → map → submit with the in-app help only, in a moderated test with synthetic data | — |
| NFR-USA-004 | WCAG 2.2 Level AA | §6.2 | M | MVP | — | AC-29.3; Test, audit: WCAG 2.2 AA automated checks plus manual keyboard and screen-reader review | — |
| NFR-ARC-001 | Modular monolith with separated UI, business logic, data access, calculation and integrations | §6.3 | M | MVP | — | Inspection: Phase 4 architecture and ADRs; migrations; automated test suite in CI | — |
| NFR-ARC-002 | Relational database with integrity constraints and migrations | §6.3 | M | MVP | — | Inspection: Phase 4 architecture and ADRs; migrations; automated test suite in CI | — |
| NFR-ARC-003 | Documented backend API (internal consumers in the MVP) | §6.3 | M | MVP | — | Inspection: Phase 4 architecture and ADRs; migrations; automated test suite in CI | — |
| NFR-ARC-004 | Automated testing; configuration; logging; error handling | §6.3 | M | MVP | — | Inspection: Phase 4 architecture and ADRs; migrations; automated test suite in CI | — |
| NFR-ARC-005 | Backup and recovery: RPO 4 months, RTO 1 week; a documented restore procedure the owner can run | §6.3 ; D-062, Q-45 | M | MVP | US-35 | AC-35.1, AC-35.2; Demonstration: AC-35.1 | — |
| NFR-ARC-006 | A justified technology stack; avoid proprietary dependencies. The owner is familiar with Python/Flask, Reac… | §6.3 ; D-044, Q-27 | M | MVP | — | Inspection: Phase 4 architecture and ADRs; migrations; automated test suite in CI | — |
| NFR-INT-001 | Referential integrity; no duplicate academic entities | §6.4 | M | MVP | US-22 | AC-06.1, AC-11.2, AC-11.8; Test: Unique constraints; AC-16.1 – AC-16.2; validation before calculation | — |
| NFR-INT-002 | Duplicate-import prevention; no inflation of observation counts | §6.4 | M | MVP | US-16 | AC-16.1, AC-16.2; Test: Unique constraints; AC-16.1 – AC-16.2; validation before calculation | — |
| NFR-INT-003 | Validation before calculation; consistency between evidence and derived statistics | §6.4 | M | MVP | US-21 | AC-26.2; Test: Unique constraints; AC-16.1 – AC-16.2; validation before calculation | — |
| NFR-PRF-001 | Supports university-wide scale (multiple colleges, years of history, concurrent users). Sizing target: abou… | §6.5 ; D-062, Q-45 | M | MVP (partial) | — | Test: Load test at 20 concurrent users and 60 sections × 10 years of synthetic evidence. Response targets are set in Phase 4. | Response-time targets are set in Phase 4 |
| NFR-PRF-002 | Efficient distinct-evidence resolution over complex mappings | §6.5 | M | MVP | US-22 | Test: PLO resolution over complex synthetic mapping graphs within the Phase 4 target | Target set in Phase 4 |
| NFR-OPS-001 | Deployment on an existing server in DSU's cloud tenancy; operated and supported by the owner, so deployment… | — ; D-043, D-062, Q-26, Q-45 | M | MVP | US-35 | AC-35.1, AC-35.4; Inspection, demonstration: US-35 | — |
| NFR-OPS-002 | Retain evidence and finalized results for at least 10 years, subject to the DSU records schedule | — ; D-050, Q-33 | M | MVP | US-35 | AC-35.3; Inspection, demonstration: US-35 | — |
| NFR-DOC-001 | Markdown documentation for Administrators, Directors, Instructors, developers and system administrators | §7 (Phase 8) | M | MVP (partial) | US-35 | AC-35.4; Inspection, demonstration: US-35 | — |
| NFR-TST-001 | Calculation property tests (the 10 properties in spec §7 Phase 8), plus overlap and exact-threshold cases | §7 (Phase 8) | M | MVP | — | AC-21.4, AC-22.1, AC-26.2; Test: The 10 calculation properties of spec §7 Phase 8, plus the exact-threshold and deduplication cases (AC-21.4, AC-22.1) | — |
| NFR-TST-002 | Privacy tests: seeded synthetic identifiers must not be recoverable from any storage, log or temporary loca… | §7 (Phase 8) | M | MVP | US-13 | AC-13.1, AC-13.12, AC-15.1, AC-16.5 – AC-16.7; Test: AC-13.1, AC-13.12, AC-15.1, AC-16.5 – AC-16.7 | — |
| NFR-TST-003 | Tests for the role and permission matrix | §7 (Phase 8) | M | MVP | US-03 | AC-03.4; Test: AC-03.4 | — |

### 4.18 Explicitly Out of Scope (X)

| ID | Requirement (summary) | Source | Class | Release | Stories | Acceptance criteria / verification | Not covered in the MVP |
|---|---|---|---|---|---|---|---|
| X-001 | Student records, student entities or student-level tracking | — | X | Excluded | — | — (not in MVP) | — |
| X-002 | Student Information System functionality | — | X | Excluded | — | — (not in MVP) | — |
| X-003 | Curriculum management system functionality | — | X | Excluded | — | — (not in MVP) | — |
| X-004 | Corrective action planning, resource requests, implementation tracking, closing the loop | — | X | Excluded | — | — (not in MVP) | — |
| X-005 | Student-level or cohort attainment; unique-student attainment rates | — | X | Excluded | — | — (not in MVP) | — |
| X-006 | Replacing Watermark | — | X | Excluded | — | — (not in MVP) | — |
| X-007 | A full assessment-plan module (PLO rotation schedules, methods, responsibilities) | — ; D-029, Q-12 | X | Excluded | — | — (not in MVP) | — |
| X-008 | Storage of student work samples or artifacts | — | X | Excluded | — | — (not in MVP) | — |
| X-009 | Inferential statistics or significance claims without justified assumptions | — | X | Excluded | — | — (not in MVP) | — |
| X-010 | Additional primary roles | — ; D-034, Q-17 | X | Excluded | — | — (not in MVP) | — |

## 4. Story Index

| Story | Title | Requirements | Acceptance criteria |
|---|---|---|---|
| US-01 | Manage users and role assignments | USR-001, USR-002, USR-005, USR-009 | AC-01.1 – AC-01.6 (6) |
| US-02 | Sign in with a local account or OIDC | NFR-SEC-007, USR-008, USR-011, USR-012, USR-013 | AC-02.1 – AC-02.12 (12) |
| US-03 | Scoped authorization | NFR-SEC-001, NFR-TST-003, USR-003, USR-004, USR-006, USR-007 | AC-03.1 – AC-03.5 (5) |
| US-04 | Maintain units and programs | ORG-001, ORG-002, ORG-003, ORG-005 | AC-04.1 – AC-04.4 (4) |
| US-05 | Define terms, sessions and periods | TRM-001, TRM-002, TRM-003, TRM-004, TRM-005, TRM-006 | AC-05.1 – AC-05.5 (5) |
| US-06 | Maintain courses and curriculum | CRS-001, CRS-002, CRS-003, CRS-004, CRS-005, CRS-006 | AC-06.1 – AC-06.6 (6) |
| US-07 | Maintain PLOs and targets | PLO-001, PLO-002, PLO-003 | AC-07.1 – AC-07.5 (5) |
| US-08 | Maintain CLOs | CLO-001, CLO-002, CLO-003, CLO-004 | AC-08.1 – AC-08.4 (4) |
| US-09 | Maintain the ABET framework and adopt its outcomes | ACR-001, ACR-002, ACR-003, ORG-004 | AC-09.1 – AC-09.4 (4) |
| US-10 | Map CLOs to PLOs and review the curriculum map | MAP-001, MAP-002, MAP-003, MAP-004, MAP-005, MAP-006, MAP-007, MAP-008 | AC-10.1 – AC-10.5 (5) |
| US-11 | Set up sections and instructors | CRS-001, SCT-001, SCT-002, SCT-003, SCT-004, SCT-005, SCT-006, SCT-007 | AC-11.1 – AC-11.9 (9) |
| US-12 | Define instruments and components | CMP-004, INS-001, INS-002, INS-003, INS-004 | AC-12.1 – AC-12.5 (5) |
| US-13 | Import a Canvas gradebook export | IMP-004, IMP-005, IMP-007, IMP-008, IMP-011, NFR-SEC-004, NFR-SEC-006, NFR-TST-002, PRV-001, PRV-002, PRV-003, PRV-004, PRV-005, PRV-009, PRV-013 | AC-13.1 – AC-13.14 (14) |
| US-14 | Enter anonymous evidence (standardized CSV or manual entry) | IMP-001, IMP-002, PRV-013 | AC-14.1 – AC-14.7 (7) |
| US-15 | Withhold evidence from small sections | PRV-011, PRV-012 | AC-15.1 – AC-15.5 (5) |
| US-16 | Reimport, revise and correct evidence | EVD-007, IMP-009, NFR-INT-002, PRV-011, WKF-005 | AC-16.1 – AC-16.7 (7) |
| US-17 | Apply normalization and exceptional-data rules | CAL-001, CAL-002, CAL-003, CAL-004, EVD-003, EVD-004, IMP-010 | AC-17.1 – AC-17.5 (5) |
| US-18 | Map components to CLOs with an exclusive selection mode | CAL-027, CMP-001, CMP-002, CMP-005, CMP-008 | AC-18.1 – AC-18.5 (5) |
| US-19 | Reuse mappings across sections | CMP-006 | AC-19.1 – AC-19.2 (2) |
| US-20 | Preview attainment before submission | CMP-010 | AC-20.1 – AC-20.1 (1) |
| US-21 | Calculate section and course CLO attainment | CAL-005, CAL-006, CAL-007, CAL-014, CAL-016, EVD-001, EVD-002, EVD-005, EVD-006, NFR-INT-003 | AC-21.1 – AC-21.6 (6) |
| US-22 | Calculate PLO attainment from distinct evidence | CAL-008, CAL-009, CAL-010, CAL-013, CAL-015, NFR-INT-001, NFR-PRF-002 | AC-22.1 – AC-22.4 (4) |
| US-23 | Distinguish coverage and status | CAL-017, CAL-018 | AC-23.1 – AC-23.3 (3) |
| US-24 | Equal-weighted CLO diagnostic | CAL-019, CAL-020 | AC-24.1 – AC-24.4 (4) |
| US-25 | Contribution analysis and warnings | CAL-022, CAL-023, CAL-027, CAL-028 | AC-25.1 – AC-25.6 (6) |
| US-26 | Statistics, pooled distributions and targets | STA-001, STA-002, STA-003, STA-004, STA-005, STA-006, STA-007, STA-010, STA-011 | AC-26.1 – AC-26.6 (6) |
| US-27 | Submit, review, return and finalize a section assessment | USR-010, WKF-001, WKF-002, WKF-003, WKF-004, WKF-005, WKF-006, WKF-007 | AC-27.1 – AC-27.8 (8) |
| US-28 | Finalize a program report and reproduce it | HIS-001, HIS-002, HIS-003, RPT-014, RPT-015, WKF-008 | AC-28.1 – AC-28.4 (4) |
| US-29 | Section and course reports | RPT-001, RPT-002, RPT-003, RPT-004, RPT-010, RPT-011, RPT-013 | AC-29.1 – AC-29.6 (6) |
| US-30 | Program report with traceability | RPT-005, RPT-006, RPT-007, RPT-016 | AC-30.1 – AC-30.4 (4) |
| US-31 | Small-population display controls | PRV-007, PRV-010, RPT-017 | AC-31.1 – AC-31.4 (4) |
| US-32 | Record findings | FND-001, FND-002, FND-003, FND-004, PRV-008 | AC-32.1 – AC-32.4 (4) |
| US-33 | Export results and findings | EXP-001, EXP-002, EXP-008, EXP-009 | AC-33.1 – AC-33.4 (4) |
| US-34 | Audit trail | AUD-001, AUD-002, AUD-003, AUD-004 | AC-34.1 – AC-34.3 (3) |
| US-35 | Operate, back up and restore | NFR-ARC-005, NFR-DOC-001, NFR-OPS-001, NFR-OPS-002 | AC-35.1 – AC-35.4 (4) |

## 5. Requirement to Test (Phase 8)

Added in Phase 8 (implementation plan §10.1, item 5). Each increment appends the tests that verify the criteria it accepts or partly accepts (implementation plan §10.2, §10.2b). Paths are relative to `backend/` unless they start with `frontend/`.

### 5.1 I-0 Foundations

| Criterion | Accepted at I-0 | Tests |
|---|---|---|
| AC-02.1 | Complete (local) | `tests/api/test_auth.py`: `test_eleven_characters_rejected_twelve_accepted_no_composition_rule`, `test_password_change_enforces_policy` |
| AC-02.2 | Complete | `tests/api/test_auth.py`: `test_common_or_breached_password_rejected`, `test_password_change_enforces_policy`; `tests/db/test_break_glass.py`: `test_refuses_a_weak_password` |
| AC-02.3 | Complete | `tests/api/test_auth.py`: `test_failure_responses_do_not_reveal_whether_account_exists`, `test_lockout_after_threshold`, `test_lockout_expires`, `test_throttle_never_stores_attempted_username` |
| AC-02.8 | Complete for password change; deactivation and method disablement are tested again when their screens arrive (I-2) | `tests/api/test_auth.py`: `test_password_stored_as_argon2id`, `test_sign_in_sets_secure_httponly_cookie`, `test_session_token_not_stored`, `test_idle_timeout`, `test_absolute_timeout`, `test_password_change_invalidates_every_session`, `test_deactivated_user_session_ends`, `test_session_reports_the_server_idle_deadline`, `test_rejected_sign_out_leaves_the_session_and_successful_one_ends_it`; `frontend/src/App.test.tsx`: sign-out confirmed by the server only, idle deadline moved only by a confirmed renewal (REV-028); `frontend/e2e/shell.spec.ts`: "sign in, use the shell, sign out" (cookie attributes in a real browser) |
| AC-03.1 | Part (decision function, with fixtures); completed at I-5 | `tests/api/test_authorization.py`: `test_instructor_of_one_section_cannot_reach_another`, `test_director_scope_follows_the_responsible_program` |
| AC-03.4 | Complete for the I-0 operations; every later operation is covered by the same checks | `tests/api/test_authorization.py`: `test_every_operation_declares_a_known_action`, `test_an_undeclared_operation_fails_the_check`, `test_unauthenticated_requests_are_refused_everywhere_but_public`, `test_unknown_action_is_denied` |
| AC-34.2 | Complete | `tests/db/test_schema.py`: `test_app_account_cannot_update_or_delete_audit`, `test_audit_triggers_refuse_even_with_privileges`, `test_audit_event_about_a_unit_has_no_reason`; `tests/db/test_audit.py` |
| AC-34.1 | Part: sign-in, failed and throttled sign-in, sign-out, password change, break-glass creation (implementation plan §10.1, item 8) | `tests/api/test_auth.py`: `test_sign_in_attempts_are_audited`; `tests/db/test_break_glass.py`: `test_creates_one_audited_administrator`; `tests/db/test_audit.py` |
| AC-03.5 | Assigned to I-2; supporting test written early | `tests/api/test_authorization.py`: `test_program_added_to_department_later_is_covered` |
| AC-04.3 | Assigned to I-2; supporting test written early | `tests/db/test_schema.py`: `test_no_student_concept_in_schema`, `test_column_catalogue_matches_schema` |
| Database design §15 (schema, triggers, privileges, revision clock) | Complete for I-0; the purge transaction itself is I-10 | `tests/db/test_schema.py` (33 tests: structure, no floating point, trigger presence, immutability, purge guard and its failure path, same-unit links, eligibility below 5, component replacement, instrument identity, finalized cycles, privileges, column catalogue); `tests/db/test_triggers.py` (each of the 50 triggers: every protected column refused, every allowed exception exercised, purge-guarded deletes; REV-028 I0-003; version primary keys protected and a key change on an unreferenced row refused, REV-029 I0-004); `tests/db/test_revision_clock.py` |
| NFR-USA-004 (accessibility, I-0 screens) | Sign-in, home and password screens | `frontend/e2e/shell.spec.ts` (axe-core, WCAG 2.2 AA tags; keyboard-only sign-in) |

### 5.2 I-1 Calculation Engine

Paths are under `tests/engine/`. Expected values are hand-derived fractions recorded in the tests.

| Criterion | Accepted at I-1 | Tests |
|---|---|---|
| AC-17.1 | Complete | `test_normalization.py`: `test_ac_17_1_point_score_and_nonzero_minimum_rubric`, `test_example_1_normalization` |
| AC-17.2 | Complete | `test_normalization.py`: `test_ac_17_2_extra_credit_is_capped_and_a_penalty_floored_both_counted`; `test_properties.py`: `test_capped_and_floored_observations_are_counted` |
| AC-17.3 | Complete | `test_normalization.py`: `test_ac_17_3_a_component_without_a_positive_maximum_is_rejected` |
| AC-17.4 | Engine part (N, T, attainment, distribution); classification and exclusion tally tested and accepted at I-5 with the adapters (D-117) | `test_examples.py`: `test_ac_17_4_and_ac_26_1_statistics_and_targets`, `test_example_9_empty_component_and_small_section` |
| AC-21.1 | Complete | `test_normalization.py`: `test_ac_21_1_no_observations_is_not_calculable_never_zero`; `test_properties.py`: property 8 |
| AC-21.4 | Complete | `test_normalization.py`: `test_ac_21_4_exact_attainment_of_four_meets_a_four_threshold`, `test_floats_are_refused` |
| AC-22.1 | Complete at engine level | `test_examples.py`: `test_example_5_ac_22_1_a_dataset_on_two_paths_counts_once`; `test_properties.py`: property 3 |
| AC-24.1, AC-24.3 | Part: computed by the engine; display at I-7 | `test_examples.py`: `test_ac_24_1_items_mode_official_diagnostic_flag_and_coverage`, `test_ac_24_3_the_diagnostic_is_separate_and_labelled` |
| AC-24.2 | Complete | `test_examples.py`: `test_ac_24_2_low_n_clos_are_marked_and_kept_unassessed_ones_excluded`, `test_ac_24_2_low_n_means_strictly_below_the_threshold` |
| AC-24.4 | Part: thresholds as inputs, values recorded; audit at I-2, snapshot at I-8 | `test_examples.py`: `test_ac_24_4_thresholds_change_only_the_flag_and_marker_and_are_recorded`; `test_result.py`: `test_mr_40_a_result_records_the_values_it_used` |
| AC-25.2 | Complete | `test_examples.py`: `test_ac_25_2_instrument_and_course_warnings`, `test_example_8_total_mode` |
| AC-25.1 | Part (contributing CLOs exclude CLOs with no valid observations, REV-030 I1-001); full analysis display at I-7 | `test_result.py`: `test_mr_41_an_unassessed_clo_is_not_listed_as_contributing` |
| AC-25.5 | Part: threshold as input; audit at I-2 | `test_examples.py`: `test_ac_25_5_instrument_threshold_95_does_not_flag_and_never_changes_attainment` |
| AC-25.6 | Complete | `test_examples.py`: `test_ac_25_6_dichotomous_share` |
| AC-26.1 | Complete | `test_examples.py`: `test_ac_17_4_and_ac_26_1_statistics_and_targets`, `test_example_12_pooled_distribution_reproduces_attainment`; `test_statistics.py` (reference implementations) |
| AC-26.2 | Complete | `test_properties.py`: property 1 (every level uses `outcome_result`/`pool`) |
| AC-26.3 – AC-26.5 | Part: observations only, no inferential statistics, means independent of bins; wording at I-7 | `test_result.py`: `test_ac_26_3_counts_are_observations_never_students`, `test_ac_26_5_no_inferential_statistics`; `test_examples.py`: `test_example_12_pooled_distribution_reproduces_attainment` (histogram) |
| AC-26.6 | Complete | `test_normalization.py`: `test_ac_26_6_half_up_rounding_of_the_exact_value`, `test_ac_26_6_binary_rounding_would_differ` |
| NFR-TST-001 (ten properties, engine level) | Engine level; completed at I-5, I-7, I-8 | `test_properties.py`: `test_1_…` to `test_10_…` |
| Methodology §5 Examples 1 – 12; MR-25; MR-26; MR-44 | Complete at engine level | `test_normalization.py`: `test_example_1_normalization`; `test_examples.py`: `test_example_2_…` to `test_example_12_…`, `test_mr_25_…`, category tests; `test_result.py`: `test_mr_26_…`, `test_mr_44_…` |

### 5.3 I-2 Administration and Structure

Backend paths are under `tests/api/` unless stated. "Matrix" is the I-2 slice of the role × scope × access test (architecture §7; NFR-TST-003).

| Criterion | Accepted at I-2 | Tests |
|---|---|---|
| AC-01.1 | Complete | `test_users.py`: `test_ac_01_1_create_a_director_scoped_to_one_program`; `frontend/src/admin/admin.test.tsx`: "creates a user and shows the one-time password once"; `frontend/e2e/admin.spec.ts` |
| AC-01.3 | Complete | `test_users.py`: `test_ac_01_3_director_and_instructor_permissions_both_apply` |
| AC-01.4 | Complete (local and OIDC) | `test_users.py`: `test_ac_01_4_deactivation_ends_sessions_and_refuses_sign_in`; `test_oidc.py`: `test_a_deactivated_user_is_refused_through_oidc`; `admin.test.tsx`: "confirms deactivation, states its effect and sends the version" |
| AC-01.5 | Complete | `test_users.py`: `test_ac_01_5_there_is_no_self_registration`; `test_oidc.py`: `test_ac_02_5_an_unlinked_identity_is_denied` |
| AC-01.6 | Complete | `test_users.py`: `test_ac_01_6_detail_and_role_changes_apply_next_request_and_are_audited`, `test_updates_need_the_current_version` |
| AC-02.4 | Complete | `test_totp.py`: `test_ac_02_4_admin_without_totp_must_enrol_before_any_access`, `test_ac_02_4_enrolled_admin_verifies_and_the_session_is_replaced`, `test_a_totp_code_cannot_be_replayed`, `test_totp_guessing_is_throttled`, `test_granting_administrator_to_a_signed_in_user_requires_totp_next`; `admin.test.tsx`: "Administrator TOTP (AC-02.4)"; `frontend/e2e/admin.spec.ts` |
| AC-02.5 | Complete | `test_oidc.py`: `test_ac_02_5_an_unlinked_identity_is_denied`, `test_ac_02_5_a_verified_email_matching_one_active_user_is_linked_and_audited`, `test_ac_02_5_ambiguous_or_unverified_email_is_denied` (two users, unverified, no match) |
| AC-02.6 | Complete | `test_users.py`: `test_ac_02_6_reset_issues_a_one_time_password_that_must_be_changed` |
| AC-02.7 | Complete | `test_totp.py`: `test_ac_02_7_global_disablement_leaves_only_break_glass`; `admin.test.tsx`: "keeps local sign-in behind a break-glass disclosure" |
| AC-02.8 | Completed for deactivation and method disablement (I-0 accepted password change) | `test_users.py`: `test_ac_01_4_…`, `test_ac_02_9_and_02_10_…`, `test_ac_02_6_…` |
| AC-02.9, AC-02.10 | Complete | `test_users.py`: `test_ac_02_9_and_02_10_disabling_one_method_ends_only_its_sessions` (both methods); `test_oidc.py`: `test_ac_02_10_oidc_disabled_for_one_user`; `admin.test.tsx`: "states that turning off one sign-in method ends only its sessions" |
| AC-02.11 | Complete | `test_users.py`: `test_ac_02_11_link_and_unlink_an_identity`; `test_oidc.py`: `test_a_linked_identity_signs_in` |
| AC-02.12 | Part: the application's claim check against a test provider; the provider demonstration is I-12 | `test_oidc.py`: `test_ac_02_12_admin_token_must_assert_a_second_factor` (amr `pwd`, none, Authentik's default acr, amr `mfa`), `test_ac_02_12_an_allow_listed_acr_is_accepted`, `test_ac_02_12_a_director_without_mfa_is_unaffected`, `test_ac_02_12_authentik_default_acr_cannot_be_allow_listed`, `test_a_token_failing_verification_is_refused` (key, audience, issuer, expiry, state, PKCE) |
| AC-03.3 | Complete for every state-changing endpoint so far | `test_admin_reference.py`: `test_ac_03_3_only_administrators_change_administration_data` (Director manage and read, stakeholder, instructor) |
| AC-03.4 | Re-run for every I-2 operation; the decision now precedes request parsing | `test_authorization.py`: `test_every_operation_declares_a_known_action`, `test_unauthenticated_requests_are_refused_everywhere_but_public`; `test_admin_reference.py`: `test_read_matrix` |
| AC-03.5 | Complete | `test_users.py`: `test_ac_03_5_department_scope_covers_a_program_added_later`; `test_authorization.py`: `test_program_added_to_department_later_is_covered` |
| AC-04.1 | Complete | `test_admin_reference.py`: `test_ac_04_4_and_04_1_colleges_departments_and_programs` |
| AC-04.2 | Part: rename and discontinuation keep their audited history; the finalized report is I-8 | `test_admin_reference.py`: `test_ac_04_2_rename_and_discontinue_keep_their_history` |
| AC-04.3 | Complete (inspection, automated) | `tests/db/test_schema.py`: `test_no_student_concept_in_schema`, `test_column_catalogue_matches_schema` |
| AC-04.4 | Complete | `test_admin_reference.py`: `test_ac_04_4_and_04_1_colleges_departments_and_programs`; `frontend/e2e/admin.spec.ts` |
| AC-05.1 | Complete | `test_admin_reference.py`: `test_ac_05_1_sessions_inherit_the_term_sequence_and_its_versions` |
| AC-05.3 | Complete | `test_admin_reference.py`: `test_ac_05_3_a_session_cannot_have_sessions`; `tests/db/test_triggers.py` (session parent trigger) |
| AC-05.4 | Complete | `test_admin_reference.py`: `test_ac_05_4_term_lifecycle_is_audited_and_ordered_by_sequence` |
| AC-05.5 | Complete | `test_admin_reference.py`: `test_ac_05_5_a_term_records_its_attributes`; `frontend/e2e/admin.spec.ts` |
| AC-09.1 | Complete | `test_admin_reference.py`: `test_ac_09_1_agency_framework_version_and_outcomes` |
| AC-24.4 | Part: threshold changes audited (I-1: inputs and recorded values); the snapshot is I-8 | `test_admin_reference.py`: `test_ac_25_5_and_24_4_threshold_changes_are_audited_and_never_change_attainment` |
| AC-25.5 | Complete | `test_admin_reference.py`: `test_ac_25_5_and_24_4_…` (flag at 50%, none at 95%, attainment 215/55 unchanged, change audited); `admin.test.tsx`: "changes a setting from a chosen term" |
| AC-34.1 | Part: every I-2 action (user, role, identity, sign-in control, reset, TOTP, OIDC sign-in and refusal, unit, program, term, period, framework, setting) | Audit assertions in `test_users.py`, `test_totp.py`, `test_oidc.py`, `test_admin_reference.py` |
| AC-34.3 | Complete | `test_admin_reference.py`: `test_ac_34_3_administrators_search_the_audit_log`; `frontend/e2e/admin.spec.ts` (audit screen) |
| NFR-USA-004 (I-2 screens) | axe-core: no violations | `frontend/e2e/admin.spec.ts` (TOTP, Admin home, organization, terms, users, user detail, frameworks, settings, audit) |

### 5.4 I-3 Curriculum

Backend paths are under `tests/api/` unless stated. "Unit" is `frontend/src/curriculum/curriculum.test.tsx`.

| Criterion | Accepted at I-3 | Tests |
|---|---|---|
| AC-06.1 | Complete | `test_curriculum.py`: `test_ac_06_1_06_2_06_5_06_6_courses_inclusions_and_responsible_program` (stored once, several curricula, responsible program in the curriculum, Administrator only, audited); `test_directors_manage_courses_only_in_their_curricula`; `frontend/e2e/admin.spec.ts` (curriculum journey) |
| AC-06.2 | Complete | `test_curriculum.py`: `test_ac_06_1_06_2_…` (required to elective by a new version, history kept) |
| AC-06.4 | Complete (inspection, automated) | `test_curriculum.py`: `test_ac_06_4_a_course_holds_only_its_attributes` |
| AC-06.5 | Part: a pending course can be included and have CLOs | `test_curriculum.py`: `test_ac_06_1_06_2_…`, `test_ac_11_8_and_11_9_bulk_course_import` (Director import created pending); Unit: "shows a pending course and the owning unit's CLO control" |
| AC-06.6 | Complete | `test_curriculum.py`: `test_ac_06_1_06_2_…` (refused while responsible; allowed after clearing) |
| AC-07.1 | Part: a revision creates a new version; the earlier term reads the earlier one | `test_curriculum.py`: `test_ac_07_4_and_07_2_plos_and_the_change_dialog` |
| AC-07.2 | Complete | `test_curriculum.py`: `test_ac_07_4_and_07_2_…` (correction, revision with term and comparability, replacement, discontinuation; justification kept); Unit: "classifies a PLO change and sends a revision from a later term" |
| AC-07.3 | Complete | `test_curriculum.py`: `test_ac_07_3_and_07_5_target_precedence` (institutional values with nothing set; clearing falls back); `tests/db/test_schema.py` (seeded 3.50, 3.00, 75) |
| AC-07.4 | Complete | `test_curriculum.py`: `test_ac_07_4_and_07_2_…` (manage Director creates; read-only and other-program Directors refused before validation); `frontend/e2e/admin.spec.ts` (curriculum journey) |
| AC-07.5 | Complete | `test_curriculum.py`: `test_ac_07_3_and_07_5_target_precedence` (PLO 2 at 4.00, PLO 1 at the program's 3.75, threshold from the institution, versioned by term); Unit: "shows target sources …" |
| AC-08.1 | Complete (D-120) | `test_curriculum.py`: `test_ac_08_1_to_08_4_clos_shared_and_confirmations` (owning unit changes; Mathematics maps but cannot change), `test_i3_001_d_120_program_grant_covers_clos_only_in_its_curriculum` (same unit outside the curriculum, other unit, department grant) |
| AC-08.2 | Complete (D-121) | `test_curriculum.py`: `test_ac_08_1_to_08_4_…` (MATH flagged from spring, CS not; IT, a same-unit program, flagged; CS responsible not flagged; excluded until confirmed; old and new text; confirmed version bound to the revision; audited); Unit: "confirms a flagged mapping …", "marks shared CLOs and mappings needing confirmation …"; `test_i3_003_a_scheduled_end_does_not_hide_a_needed_confirmation`, `test_i3_003_a_later_scheduled_mapping_is_flagged_too` |
| AC-08.3 | Complete | `test_curriculum.py`: `test_ac_08_1_to_08_4_…` (CLO target applies in another program's view) |
| AC-08.4 | Part: a revision creates a new version; fall reads version 1 | `test_curriculum.py`: `test_ac_08_1_to_08_4_…` |
| AC-09.2 | Complete | `test_curriculum.py`: `test_ac_09_2_to_09_4_adoption_and_outcome_mappings` (PLOs from the framework text, 1:1 mapping, adopted once, framework text then locked) |
| AC-09.3 | Part: no accreditation-organized calculation or report | `test_curriculum.py`: `test_ac_09_3_no_accreditation_organized_calculation` |
| AC-09.4 | Complete | `test_curriculum.py`: `test_ac_09_2_to_09_4_…` (a PLO to two outcomes, an outcome to two PLOs, ended by term, history kept) |
| AC-10.1 | Complete | `test_curriculum.py`: `test_ac_10_1_10_2_10_5_mappings_map_and_gaps` (several PLOs per CLO and CLOs per PLO, program-specific, ended by term with history); Unit: "marks shared CLOs …"; `frontend/e2e/admin.spec.ts` (curriculum journey) |
| AC-10.2 | Complete | `test_curriculum.py`: `test_ac_10_1_10_2_10_5_…` (all four lists); `frontend/e2e/admin.spec.ts` (curriculum journey) |
| AC-10.3 | Part: "addressed in the curriculum" | `test_curriculum.py`: `test_ac_10_1_10_2_10_5_…` |
| AC-10.4 | Part: designation for a term or period | `test_curriculum.py`: `test_ac_10_4_expected_evidence`, `test_i3_004_expected_evidence_checks_the_term_curriculum` |
| AC-10.5 | Complete | `test_curriculum.py`: `test_ac_10_1_10_2_10_5_…` (course–program, course–CLO, CLO–PLO, PLO–outcome for a term), `test_ac_09_2_to_09_4_…` |
| AC-11.8 | Complete (courses) | `test_curriculum.py`: `test_ac_11_8_and_11_9_bulk_course_import` (the SRS example rows CSC 410 – CSC 413, unknown unit, repeats, a Director's row outside scope, atomic rows); Unit: "reads rows in the browser and flags missing fields and repeats" |
| AC-11.9 | Complete (courses) | `test_curriculum.py`: `test_ac_11_8_and_11_9_bulk_course_import` (counts audited; stakeholder refused) |
| MR-44 | Categories by term, checked, audited; the initial set | `test_curriculum.py`: `test_mr_44_performance_categories_by_term`; Unit: "… checks performance categories before saving" |
| AC-03.4 | Re-run for every I-3 operation; resource-scoped decisions precede parsing | `test_authorization.py`; `test_curriculum.py` (refusals with empty bodies) |
| AC-34.1 | Part: every I-3 action (course, inclusion, responsible program, CLO and PLO creation and changes, adoption, targets, categories, mappings, confirmations, expected evidence, import) | Audit assertions in `test_curriculum.py` |
| NFR-USA-004 (I-3 screens) | axe-core: no violations | `frontend/e2e/admin.spec.ts` (curriculum journey) (Curriculum home, courses, add course, course page, CLO change dialog, program PLOs, targets, categories, expected evidence, map, confirmations) |

### 5.5 I-4 Sections

Backend paths are under `tests/api/` unless stated. "Unit" is `frontend/src/sections/sections.test.tsx`.

| Criterion | Accepted at I-4 | Tests |
|---|---|---|
| AC-01.2 | Complete | `test_sections.py`: `test_ac_11_1_11_7_and_01_2_sections_and_instructors` (the account is created and assigned; after the first password change it reads its section only, no other section, program or user; it holds no role; audited), `test_instructor_accounts_and_sections_stay_in_scope` (refused for another program's section; no account created); Unit: "creates an instructor account from the assign dialog …"; `frontend/e2e/admin.spec.ts` (sections journey) |
| AC-11.1 | Complete | `test_sections.py`: `test_ac_11_1_11_7_and_01_2_…` ("01" kept; course, term, CRN, Canvas ID, status); Unit: "lists the term's sections, keeps '01' …" |
| AC-11.2 | Complete | `test_sections.py`: `test_ac_11_2_and_11_9_bulk_section_import` (valid rows with instructors; unknown course or term; existing and repeated sections; an instructor without an account; nothing created for invalid rows; no account created; a Director's out-of-scope row) |
| AC-11.3 | Complete | `test_sections.py`: `test_ac_11_3_groups_of_one_course_and_term` (other term refused; a section in one group only; the group is a reporting unit) |
| AC-11.4 | Complete | `test_sections.py`: `test_ac_11_4_and_11_5_not_required_and_progress` (reason required; status and reason; audit without text; reversible); Unit: "needs a reason to mark an assessment not required …"; `frontend/e2e/admin.spec.ts` (sections journey) |
| AC-11.5 | Part: required sections by status and those not yet finalized | `test_sections.py`: `test_ac_11_4_and_11_5_…`, `test_ac_11_3_…` (groups listed); Unit: "counts required units by status …"; `frontend/e2e/admin.spec.ts` (sections journey) |
| AC-11.6 | Complete | `test_sections.py`: `test_ac_11_6_sections_bind_to_versions_in_effect_at_their_term` (fall version 1, spring version 2, a session its term's; mapping versions), `test_i4_001_bound_mappings_are_only_applicable_paths` (discontinued CLO and ended inclusion left out; needs-confirmation shown); Unit: "… shows bound versions" |
| AC-11.7 | Complete | `test_sections.py`: `test_ac_11_1_11_7_and_01_2_…` (created individually; two instructors; CRN changed; each instructor's access limited; audited) |
| AC-11.9 | Complete (courses, I-3; sections) | `test_sections.py`: `test_ac_11_2_and_11_9_…` (counts audited; stakeholder refused) |
| AC-06.5 | Part: sections of a pending course exist and are identified in the progress view | `test_sections.py`: `test_ac_11_4_and_11_5_…`; Unit: "counts required units …" |
| AC-03.4 | Re-run for every I-4 operation | `test_authorization.py`; `test_sections.py` (refusals with empty bodies) |
| AC-34.1 | Part: every I-4 action (section, instructor assignment and removal, instructor account, group, not required, import) | Audit assertions in `test_sections.py` |
| NFR-USA-004 (I-4 screens) | axe-core: no violations | `frontend/e2e/admin.spec.ts` (sections journey) (sections, add section, section page, assign dialog, account creation and one-time password, not-required dialog, groups, instructors, progress) |

### 5.6 I-5 Anonymous Evidence

Backend paths are under `tests/api/` unless stated; `test_evidence.py` is abbreviated **E**. "Unit" is `frontend/src/assessments/assessments.test.tsx`; "e2e" is `frontend/e2e/evidence.spec.ts`. Inputs at I-5 are the standardized CSV and manual entry; the Canvas adapters are I-11 (plan §10.2a).

| Criterion | Accepted at I-5 | Tests |
|---|---|---|
| AC-03.1 | Complete: another section's evidence refused through the user interface and the API | E: `test_ac_03_1_another_sections_evidence_is_refused` (403 on the unit, its evidence, preview, commit and withheld notice, with the same detail as a unit that does not exist; not in the caller's list; Director R reads, read-only Director refused, Administrator corrects); Unit: "shows another section's refusal and nothing else"; e2e: instructor journey (last step) |
| AC-12.1 | Complete | E: `test_ac_12_14_17_manual_entry_is_stored_exactly` (key, title, maximum, minimum, type, level) |
| AC-12.2 | Complete | E: `test_ac_12_14_17_…` (a score and a rubric total are distinct total-level components); `test_definition_revision_replacement_and_eligibility` (rubric total and criterion) |
| AC-12.3 | Complete (classification stored; only direct evidence counts from I-6/I-7) | E: `test_definition_revision_replacement_and_eligibility` (a change of evidence type is a new instrument version); `test_included_fields_change_the_fingerprint_and_excluded_do_not` |
| AC-12.4 | Complete | E: `test_ac_12_14_17_…` (instrument, component, dataset, version separate; no mapping written) |
| AC-12.5 | Complete | E: `test_ac_12_14_17_…` (name, type, date, source, key, maximum; import and revision information per version) |
| AC-13.3 | Complete | E: `test_ac_16_1_16_2_reimport` (reordered components and scores are the same evidence); Unit: "sends frequencies sorted by value …"; schema: `score_frequency` keyed by (version, raw score) |
| AC-13.6 | Part: malformed, oversized and macro-enabled files rejected, nothing persisted | Unit: "refuses spreadsheets, macro-enabled, oversized, binary and malformed files …", "refuses a spreadsheet before anything is sent"; E: `test_privacy_server_safeguards_and_seeded_value` (a multipart upload is refused) |
| AC-13.7 | Complete | E: `test_privacy_server_safeguards_and_seeded_value` (captured application log holds no seeded value; the access log ran); SQL parameters hidden from exception messages (`db/__init__.py`); e2e: backend log searched after cases 2 and 3 |
| AC-13.10 | Standardized CSV and manual entry | E: `test_ac_13_10_manual_and_standard_csv_are_equivalent` (identical stored evidence apart from the source; one fingerprint); Unit: "gives the same payload as manual entry, apart from the source" |
| AC-13.11 | Server safeguards; browser handling for the standardized CSV | E: `test_privacy_server_safeguards_and_seeded_value` (no upload endpoint; unknown fields refused and not echoed; distributions below 5 or without a declaration refused; N above the count refused); Unit: "withholds below 5 …" (storage and release); e2e: cases 2 and 3 (storage, IndexedDB and caches empty) |
| AC-13.12 | Case 3 (both inputs) and case 2 (standardized CSV), seeded with 7.3141 | E: `test_privacy_server_safeguards_and_seeded_value` (case 3 through the API; a harness dump of every table, the logs and new temporary files searched); e2e: "an anonymous upload with no declaration …" (case 3), "an import abandoned by closing the browser during parsing …" (case 2), each with every browser request captured and `tools/privacy_search.py` over the database, the backend log and temporary files. Case 1 is I-11 |
| AC-14.1 | Complete | Unit: "reads its own template"; e2e: template link; instructions in the workspace and help panel |
| AC-14.2 | Complete | E: `test_ac_12_14_17_…` (declaration stored with user and time; audited without the count), `test_ac_14_3_to_14_7_declarations` (nothing kept without one) |
| AC-14.3 | Complete | E: `test_ac_14_3_to_14_7_declarations` (CSC 340-01: none withheld, 3 rejected, 4 withheld, 6 retained with 6 stored); Unit: "applies the declaration rules …" |
| AC-14.4 | Complete | E: `test_ac_14_3_to_14_7_declarations` (N 7, count 6 rejected; the unit's saved N also checked), `test_i5_001_earlier_administrations_bound_the_declaration`, `test_i5_001_replacing_the_latest_keeps_earlier_administrations_binding` (REV-035); Unit: "previews only after an accepted count …"; e2e: instructor journey |
| AC-14.5 | Complete | No other enrollment source exists or is read: the only count is the declaration (E: `test_ac_14_3_to_14_7_declarations`, no declaration is withheld) |
| AC-14.6 | Complete | E: `test_ac_12_14_17_…` (out-of-range values capped and floored); Unit: "gives the same payload as manual entry …" (frequency table); manual entry also accepts individual scores |
| AC-14.7 | Complete | E: `test_ac_14_3_to_14_7_declarations` (preview refused without an accepted declaration); Unit: "withholds below 5 without showing any number …", "previews only after an accepted count …" |
| AC-15.1 | Complete for anonymous imports | E: `test_ac_15_1_and_15_4_withheld_record` (unit, instruments, reason, user, date; no evidence row), `test_privacy_server_safeguards_and_seeded_value` (no seeded value in any table, log or temporary file); e2e: case 3 |
| AC-15.2 | Complete | E: `test_ac_15_2_students_not_observations` (10 eligible, 4 observations, retained, 10 stored) |
| AC-15.4 | Part: CSC 499 withheld with its record; the other three sections' evidence retained | E: `test_ac_15_1_and_15_4_withheld_record` |
| AC-15.5 | Complete | No setting: `K_MIN` is a constant (`evidence/payload.py`); `test_admin_reference.py` (k listed as fixed at 5); `tests/db/test_schema.py` (CHECK `eligible_count >= 5`) |
| AC-16.1 | Complete | E: `test_ac_16_1_16_2_reimport` (duplicate by another route and order adds nothing); e2e: instructor journey |
| AC-16.2 | Complete | E: `test_ac_16_1_16_2_reimport` (revision proposed; refused without a choice; replace makes version 2 current; new administration only when declared), `test_i5_002_declared_administration_with_identical_scores` (D-124); Unit: "offers a declared separate administration for an exact match …", `test_definition_revision_replacement_and_eligibility`; Unit: "previews only after an accepted count, asks about a change …"; e2e: instructor journey (regrade replaced) |
| AC-16.3 | Complete | E: `test_every_payload_field_is_marked_for_the_fingerprint`, `test_included_fields_change_the_fingerprint_and_excluded_do_not`, `test_ac_13_10_…` (one fingerprint for the same sanitized evidence) |
| AC-16.4 | Part: evidence versions cannot be updated in place | `tests/db/test_triggers.py` (evidence tables refuse updates); E: `test_assessments_list_and_workflow_states` (no evidence change once submitted) |
| AC-17.5 | Complete | E: `test_ac_12_14_17_…` (exact raw and maximum; valid and excluded counts by reason; source; time; rules version; `n_valid` equals the frequencies) |
| AC-17.4 | Complete (engine part at I-1; classification and exclusion tally here, D-117) | Unit: "classifies the R-02 example and keeps only the anonymous tally" (`r02.ts`: 3 × 0 valid including two auto-assigned zeros; 1 test student, 1 withdrawn, 1 excused, 1 missing, 1 ungraded; N 28, T 101); E: `test_ac_17_4_r02_tally_through_the_server` (N 28; 5.00 × 8, 4.00 × 10, 3.00 × 7, 0.00 × 3; exclusions by reason stored) |
| AC-17.1 – AC-17.3 | Re-run at the import boundary (engine: I-1) | E: `test_ac_12_14_17_…` (10/3 shown 3.33; 11/10 capped; negative floored), `test_ac_17_3_non_assessable_and_payload_rules` |
| AC-03.4 | Re-run for every I-5 operation | `test_authorization.py`; E (refusals decided before the body is parsed) |
| AC-34.1 | Part: every I-5 action (evidence saved, declaration, withheld record, assessment started) | Audit assertions in E (identifiers only; no count or score) |
| NFR-USA-004 (I-5 screens) | axe-core: no violations | e2e: instructor journey (assessments list, workspace, manual entry, review, preview, saved evidence, revision choice) |

### 5.7 I-6 Mapping and the Section Workspace

Backend paths are under `tests/api/`; `test_mapping.py` is abbreviated **M**. "Unit" is `frontend/src/assessments/mapping.test.tsx`; "e2e" is `frontend/e2e/mapping.spec.ts`.

| Criterion | Accepted at I-6 | Tests |
|---|---|---|
| AC-18.1 | Complete | M: `test_ac_18_1_and_18_3_the_mode_decides_what_can_be_mapped` (an item refused in Total mode with the mode named; one total only), `test_ac_18_2_…` (the total refused in Items mode); Unit: "shows a refusal with the mode named" |
| AC-18.2 | Part: confirmation, removal of the mappings and audit while a draft or returned | M: `test_ac_18_2_mode_change_confirms_removes_and_is_audited` (refused without confirmation; new instrument version; mappings inactive; audit; refused when submitted, allowed when returned); Unit: "asks before a mode change removes mappings"; e2e: journey |
| AC-18.3 | Complete | M: `test_ac_18_1_and_18_3_…` (one total to two CLOs; coverage), `test_ac_20_1_…` (two components to one CLO) |
| AC-19.1 | Complete | M: `test_ac_19_1_and_19_2_copy_mappings` (proposal writes nothing; matched by identity; unmatched instrument and component reported; mode conflict reported; target's own mapping kept; caller must view the source; audited; idempotent); Unit: "previews a copy …"; e2e: journey |
| AC-19.2 | Complete | M: `test_ac_19_1_and_19_2_…` (a spring section cannot copy from fall) |
| AC-20.1 | Complete | M: `test_ac_20_1_preliminary_section_preview` (147/40 shown 3.68; N 20; distribution; CLO targets; contribution by instrument with mode and share; indirect excluded; insufficient and not assessed, never 0); Unit: "shows preliminary CLO results …"; e2e: journey (3.75 and 5.00) |
| BR-R03 consistency query | Run after each scenario | M: `_consistency()` in every mapping test |
| DB-11 / database design §5.6 step 3 | Complete | M: `test_the_first_mapping_starts_the_assessment_and_retiring_removes_mappings` |
| Architecture §9: affected mappings flagged for review | Complete (REV-036 I6-001) | M: `test_i6_001_definition_changes_flag_each_mapping_until_reviewed`; Unit: "shows a mapping to a CLO no longer active … keeps each flagged mapping on its own" |
| UI design §6.5: an operable grid for mappings to CLOs no longer active | Complete (REV-036 I6-002) | M: `test_i6_002_a_mapping_to_a_discontinued_clo_can_be_removed`; Unit: as above |
| D-126: CLOs are the course's; a section cannot change them | Complete | M: `test_access_to_mapping_and_preview` (the section's instructor is refused creating or discontinuing a CLO) |
| Validation checklist (UI design §6.6) | Complete | M: `test_validation_checklist`; Unit: "collects the checklist on the submit step …" |
| AC-03.1, AC-03.4 | Re-run for every I-6 operation | M: `test_access_to_mapping_and_preview` (403 matching a unit that does not exist; Director R reads the preview, does not map; Administrator corrects) |
| AC-34.1 | Part: every I-6 action (mapping changed, mode changed, mappings copied, mappings removed by a retirement) | Audit assertions in M |
| NFR-USA-004 (I-6 screens) | axe-core: no violations | e2e: mapping grid, mode dialog, review, submit, copy dialog |

### 5.8 I-7 Resolution and Reports

Backend paths are under `tests/api/`; `test_reports.py` is abbreviated **R**. "Unit" is `frontend/src/reports/reports.test.tsx`; "e2e" is `frontend/e2e/reports.spec.ts`. Official results are tested by setting the finalized state directly; finalization itself is I-8.

| Criterion | Accepted at I-7 | Tests |
|---|---|---|
| AC-05.2 | Complete | R: `test_ac_05_2_sessions` (207/57 = 69/19 with sessions; 4.00 without; a session alone refused) |
| AC-15.4 | Complete | R: `test_ac_15_4_31_1_31_2_and_22_3_…` (103/28, 3.68, N 56; 3 sections, 1 withheld) |
| AC-31.1, AC-31.2 | Complete | R: as above (restricted: CSC 320 suppressed, CSC 310 complementary, total shown, no section or instrument detail; full detail: 2.50, N 4, badge); Unit: "renders a filtered PLO card …" |
| AC-22.1, AC-18.4 | Complete | R: `test_ac_22_1_and_18_4_a_dataset_counts_once` (7/2) |
| AC-21.2 | Complete | R: `test_ac_22_1_…` (section report per CLO) |
| AC-21.3, AC-29.5, AC-29.6, AC-03.2, AC-29.4 | Complete | R: `test_ac_21_3_29_4_29_6_03_2_course_report` (169/49 pooled; the note; restricted Director: aggregates only; instructor: own section and anonymized others with suppression) |
| AC-24.1, AC-18.5, AC-25.1, AC-25.2, AC-25.4 | Complete | R: `test_ac_24_1_18_5_25_1_25_2_25_4_items_mode` (47/11, diagnostic 13/4, difference 1.02, coverage 2 of 2, 90.91% share, group-graded flag), `test_ac_18_5_total_mode` (13/4; 50.00%) |
| AC-22.2, AC-30.3, AC-06.3, AC-23.1 – AC-23.3, AC-10.3, AC-10.4, AC-30.4 | Complete | R: `test_ac_22_2_30_3_shared_course_and_coverage` |
| AC-09.3 | Complete | R: `test_ac_09_3_plo_reports_carry_framework_outcome_codes` |
| AC-22.3, AC-29.1 | Part: official = finalized only; preliminary labelled | R: `test_ac_15_4_…` (official "not assessed" before finalization; preliminary 103/28); Unit: "filters by PLO and labels preliminary results" |
| AC-21.5, AC-22.4 | Complete (mapping versions in the I-8 manifest; see §5.9) | Every report calls `outcome_result`; cards record methodology, configured values and evidence versions (R: `test_ac_24_1_…`, `test_ac_15_4_…`) |
| AC-25.3, AC-24.3, AC-26.3 – AC-26.5, AC-29.2, AC-29.3 | Complete | Unit: all three tests (CLOs listed without shares; diagnostic labelled; "observations"; limitations; filters; four charts each with a table); e2e: journey |
| AC-03.4 | Re-run for every I-7 route | R: `test_report_access` (instructors have no program report; a stranger has no course or section report; the scope lists only what the caller may see) |
| REV-037/REV-038 I7-001 (BR-R09: the diagnostic, across reports) | Complete | R: `test_i7_001_the_diagnostic_never_reveals_a_suppressed_clo` (both endpoints as the restricted Director), `test_i7_001_course_and_program_hide_the_same_clos` |
| REV-039 I7-004 / D-129 (BR-R09, AC-31.1 across reports) | Complete | R: `test_ac_15_4_31_1_31_2_and_22_3_…` (program and course reports as the restricted Director), `test_d_129_consistent_suppression_cascades_across_programs` |
| REV-040 I7-005 / D-129 (consistency includes discontinued programs) | Complete | R: `test_ac_15_4_31_1_31_2_and_22_3_…` (the program is discontinued; its report and the course reports keep CSC 310 and CSC 320 hidden) |
| REV-037 I7-002 (MR-39: the diagnostic's evidence) | Complete | R: `test_i7_002_the_diagnostic_uses_only_evidence_that_reaches_the_plo` |
| REV-037 I7-003 (BR-R05: official reports are stable) | Complete | R: `test_i7_003_a_later_discontinuation_does_not_change_an_official_report` |
| NFR-USA-004 (I-7 screens) | axe-core: no violations | e2e: reports page, course report, expanded charts and tables |

### 5.9 I-8 Workflow and Snapshots

Backend paths are under `tests/api/`; `test_workflow.py` is abbreviated **W**. "Unit" is `frontend/src/assessments/workflow.test.tsx`; "e2e" is `frontend/e2e/workflow.spec.ts`. From I-8, official results in W come from the real workflow (submit, then finalize), not from setting the finalized state directly.

| Criterion | Accepted at I-8 | Tests |
|---|---|---|
| AC-27.1 | Complete | W: `test_ac_27_1_27_2_submit_return_finalize_with_history` (five events, five audit records, no comment text in the audit); Unit: history in the review flow; e2e: history table |
| AC-27.2 | Complete | W: as above (a Director cannot submit or change evidence; an Administrator cannot submit or return; return needs a comment; its first line on the instructor's task); Unit: "confirms, sends the note …", "returns with a required comment", "shows the Director's comment …" |
| AC-27.3 | Complete | W: `test_ac_27_3_a_director_cannot_finalize_what_they_submitted`; Unit: "explains, instead of offering Finalize …" |
| AC-27.5 | Complete | W: `test_ac_27_5_a_shared_course_has_one_workflow_per_section` (one cycle; both programs' official reports include it) |
| AC-27.6 | Complete | W: `test_ac_27_6_reassigning_makes_the_assessment_the_assignees` |
| AC-27.7 | Complete for the I-8 tasks (findings at I-9, corrections at I-10) | W: tasks in `test_ac_27_1_…`, `test_ac_27_6_…`, `test_ac_27_8_…`, `test_ac_06_5_…`; Unit: "lists the tasks …"; e2e: the instructor's and the Director's task lists |
| AC-27.8, BR-R15 | Complete | W: `test_ac_27_8_responsible_program_directors_finalize_and_the_administrator_fallback` (Mathematics Director refused; department-level CS Director finalizes; Administrator refused while a Director can act, allowed when vacant or self-submitted; read-only Director refused; the eligible-Director query) |
| AC-27.4 | Part: reopen with a reason, a new cycle, the finalized cycle kept, official results unchanged until refinalized (D-103 (a)); the BR-R08 exception is I-10 | W: `test_ac_27_4_and_16_4_reopening_creates_a_new_version_and_keeps_the_official_result` |
| AC-28.1 | Complete | W: `test_ac_28_1_28_2_a_snapshot_is_immutable_and_reproduces_after_later_changes` (the preview; the manifest's terms, units, revisions, evidence, versions, methodology and exact values), `test_ac_28_1_a_period_spans_one_term` |
| AC-28.2 | Complete | W: as above (after a PLO target, a PLO, CLO and mapping revision, a program rename and discontinuation, and a reopened and refinalized section: the model and hash unchanged, the UPDATE refused, `reproduces: true`), `test_ac_28_2_the_reproduction_check_detects_a_changed_result`; Unit: "shows the snapshot and runs the reproduction check" |
| AC-28.3 | Complete | W: `test_ac_28_3_reports_under_different_definitions_are_labelled` |
| AC-28.4 | Part: no update (trigger); reissue is I-10 | W: `test_ac_28_1_28_2_…` (UPDATE refused) |
| AC-04.2 | Completed here | W: `test_ac_28_1_28_2_…` (the snapshot keeps the program's name and "active" after a rename and discontinuation) |
| AC-06.5 | Completed here | W: `test_ac_06_5_no_one_finalizes_a_section_of_a_course_pending_assignment` |
| AC-07.1, AC-08.4 | Completed here | W: `test_ac_28_1_28_2_…` (PLO and CLO revised from Spring; the Fall snapshot reproduces) |
| AC-11.5 | Completed here | W: `test_ac_11_5_progress_lists_every_status`; the progress view's status and course filters |
| AC-16.4 | Completed here | W: `test_ac_27_4_and_16_4_…` (a write to a finalized assessment refused; after reopening, a new evidence version) |
| AC-18.2 | Completed here | W: `test_ac_18_2_mode_change_is_refused_once_submitted_and_allowed_when_returned` |
| AC-22.3, AC-29.1 | Completed here | W: `test_ac_27_1_…` (official "not assessed" until finalized; the section report labelled official and included), `test_ac_27_4_…` (official and preliminary differ while reopened) |
| AC-24.4 | Completed here | W: `test_ac_28_1_28_2_…` (the snapshot keeps the target at finalization; the live report shows the later PLO target) |
| AC-22.4 | Completed (mapping versions in the manifest) | W: `test_ac_28_1_28_2_…` |
| NFR-TST-001 property 9 ("changes after finalization alter nothing") | System level: the snapshot reproduces after later changes | W: `test_ac_28_1_28_2_…` |
| AC-03.1, AC-03.3, AC-03.4 | Re-run for every I-8 operation | W: refusals throughout; `test_admin_reference.py`: workflow and program-report finalization are Director actions in the AC-03.3 sweep, and every other write still refuses non-Administrators |
| AC-34.1 | Part: every workflow transition and reassignment, and program report finalization | Audit assertions in W |
| NFR-USA-004 (I-8 screens) | axe-core: no violations | e2e: Home with tasks, the submit dialog, the submitted workspace, the review queue, the finalize dialog, the history |
| REV-041 I8-001 (AC-28.2: reproduction after a period edit) | Complete | W: `test_i8_001_reproduction_uses_the_recorded_scope_after_the_period_changes` |
| REV-041 I8-002 (BR-R09, D-129: snapshots and live reports) | Complete | W: `test_i8_002_an_older_snapshot_and_todays_course_report_hide_the_same_courses` |
| REV-041 I8-003 (AC-28.3: replacements and combined versions) | Complete | W: `test_i8_003_a_replaced_plo_and_combined_clo_versions_are_labelled` |
| REV-042 I8-004 (AC-28.1: period name as finalized) | Complete | W: `test_i8_004_a_renamed_period_keeps_the_finalized_name` |
| D-131 (BR-R15: Administrator return in the fallback) | Complete | W: `test_ac_27_8_responsible_program_directors_finalize_and_the_administrator_fallback`, `test_ac_06_5_no_one_finalizes_a_section_of_a_course_pending_assignment` |

### 5.10 I-9 Findings and Export

Backend paths are under `tests/api/`; `test_findings.py` is abbreviated **F**. "Unit" is `frontend/src/findings/findings.test.tsx`; "e2e" is `frontend/e2e/findings.spec.ts`.

| Criterion | Accepted at I-9 | Tests |
|---|---|---|
| AC-32.1 | Complete | F: `test_ac_32_1_who_records_findings_at_which_level` (instructor: section CLO only; CS Director: course, CLO, PLO, program; Mathematics Director: the shared course only; read-only Director and Administrator: read only; invalid targets and text refused; only the author edits); Unit: "lists a result's findings …"; e2e: a PLO finding |
| AC-32.2 | Complete | F: `test_ac_32_2_a_finding_stays_linked_to_the_result_it_interprets` (basis and revision kept after new evidence and finalization; snapshot and period recorded; a newer snapshot starts empty; a rewrite keeps the link; 412 on a stale version); Unit: the link text and the body sent |
| AC-32.3 | Complete | Unit: the panel is apart from the card's indicators; F: indicators under their own label in the export (`test_ac_33_1_33_2_33_3_31_4_the_preliminary_package`) |
| AC-32.4 | Complete | Unit: the warning in the panel; e2e: the warning |
| D-103 – D-105 (needs review) | Complete for display, task and rewrite; the purge that flags is I-10 | F: `test_d_105_flagged_findings_are_listed_and_cleared_by_rewriting`; Unit: "lists your findings with those needing review first …" |
| BR-R09, D-129 (findings on hidden results) | Complete | F: `test_br_r09_findings_on_a_result_hidden_from_the_viewer_are_hidden_too` |
| AC-33.1 | Complete | F: `test_ac_33_1_33_2_33_3_31_4_the_preliminary_package` (six files; the R-06 sections; PLO 2 3.68, N 56; CSC 320 2.50, N 4; the distribution totals 56), `test_ac_33_1_the_finalized_package_and_its_findings`; e2e: the download |
| AC-33.2 | Complete | F: both package tests (Preliminary or Finalized in every CSV row and in the Markdown); Unit: the dialog's notice; e2e: the notice and the file name |
| AC-33.3 | Complete | F: `test_ac_33_3_formula_neutralization` (all six starting characters), and a finding beginning with `=` in the package |
| AC-33.4 | Complete | No Watermark packaging or PDF (D-047, D-088) |
| AC-31.4 | Complete | F: `test_ac_31_4_a_restricted_viewers_package_hides_what_their_report_hides` (suppressed rows without values, no instrument detail, hidden findings left out, no label), and the label on a full-detail package with small-population detail; Unit: the dialog's notice |
| AC-27.7 | Findings tasks added (corrections at I-10) | F: `test_d_105_…` |
| AC-34.1 | Part: finding creation and rewriting, without text | F: `test_ac_32_2_…` |
| AC-03.1, AC-03.3, AC-03.4 | Re-run for every I-9 operation | F: refusals throughout; `test_admin_reference.py`: findings are instructor and Director actions in the AC-03.3 sweep |
| NFR-USA-004 (I-9 screens) | axe-core: no violations | e2e: the Findings panel, the Export dialog, "Your findings" |
| REV-043 I9-001 (BR-R09, D-129: findings on another basis) | Complete | F: `test_i9_001_a_finding_is_never_read_on_another_basis` |
| REV-043 I9-002 (AC-32.2: report revision and sessions; D-133) | Complete | F: `test_i9_002_a_finding_names_the_report_version_and_scope_it_read`; `tests/db/test_schema.py` (the catalogue covers `with_sessions`) |
| REV-043 I9-003 (AC-32.2, AC-33.1: findings in a finalized package; D-134) | Complete | F: `test_i9_003_a_finalized_package_holds_findings_on_its_own_official_results` |
| REV-044 I9-004 (BR-R09, D-129: a result once hidden; D-135) | Complete | F: `test_i9_004_a_finding_on_a_result_once_hidden_stays_hidden_after_refinalization`, `test_br_r09_…` and `test_ac_31_4_…` (CSC 201 for full-detail viewers; CSC 410 visible); Unit: "says when a course finding is shown only to full-detail viewers" |
| REV-044 I9-005 (D-134: a period with only some sessions) | Complete | F: `test_i9_005_no_course_findings_for_a_period_with_only_some_sessions` |

### 5.11 I-10 Purge Protocol and Operations

Backend paths are under `backend/tests/`: `api/test_purge.py` is **P**, `ledger/test_ledger.py` **L**, `ledger/test_collector.py` **C**. "Unit" is `frontend/src/assessments/correction.test.tsx`; "e2e" is `frontend/e2e/purge.spec.ts`; "Drill" is `deploy/drill/run-drill.sh` (also a CI job).

| Criterion | Accepted at I-10 | Tests |
|---|---|---|
| AC-16.5 | Complete | P: `test_ac_16_5_16_6_a_correction_below_5_purges_the_section_and_reissues_the_snapshot` (PLO 2 71/18 → 4, N 40, both bases; no evidence row; the withheld record; the ledger's intent and committed record; no seeded statistic in any table); Drill: no value of the purged section in a later backup |
| AC-16.6 | Complete | P: the same test (reissue without the section, the note, reproduction, names kept, the original gone, findings relinked and flagged, the `snapshot_reissued` audit) |
| AC-16.7 | Complete | P: `test_ac_16_7_35_2_restore_after_production_is_lost`, `test_ac_16_7_local_only_restore_replays_the_mirror_when_the_ledger_volume_is_lost`; Drill: a restore after the whole host is lost |
| AC-35.2 | Complete | P: the restore tests (users kept out until replay; 503; `users_admitted`), `test_the_gate_…`, `test_an_older_consistent_ledger_…`, `test_local_only_mode_is_refused_…` |
| AC-35.1 | Part: restore scripts; a timed restore in the drill. The staging drill and the owner's restore remain | Drill |
| AC-27.4, AC-28.4 (BR-R08 exception, reissue) | Complete | P: the AC-16.5/16.6 test; `tests/db/test_triggers.py` (I-0: deletes only under the guard) |
| AC-34.1 (purges, reissues) | Complete | P: `purge_requested`, `evidence_purged` (system, identifiers and counts) and `snapshot_reissued` audited |
| AC-27.7 (corrections as tasks) | Complete | P: `test_pull_mode_holds_the_section_…` (submitter and Administrators; not the Director), `test_administrators_are_alerted_…`; Unit: the banner and Home |
| AC-13.12, AC-15.1 (a backup made by the backup container, plan §10.2a) | Complete for the standardized CSV and manual entry | Drill: the dump is age ciphertext; the withheld record names the instrument; no value of the purged section in a later backup or after the restore |
| UI design §6.9 (the confirmation) | Complete | Unit: the typed name, the text, cancel; e2e: the journey with axe |
| UI design §7.5 (states by backup mode) | Complete | P: `awaiting_receipt`, `awaiting_local_write` (`test_a_mirror_that_cannot_be_written_…`), `recorded`; `test_a_ledger_volume_that_cannot_be_written_changes_nothing`; Unit: each state's text |
| UI design §10.8 (system status, S-25) | Complete | P: `/admin/system` contents and Administrators only; Unit: the page; e2e: `admin.spec.ts` with axe |
| Database design §15: purge guard failure path | Complete | P: `test_crashes_after_each_step_are_completed_by_replay` (error inside step 3) |
| Database design §15: free text | Complete | P: both AC-16.5 tests (reopen reason, submit note, return comment, findings on the unit, covering findings, snapshot findings) |
| Architecture §9.1: records, envelope, chain, head, mirror | Complete | L: 15 tests (format, tampering, authentication, repair, concurrency, statements) |
| Architecture §9.1: staging's keyless checks; no backups after a failed pull | Complete | C: 11 tests; Drill |
| Architecture §9.1: crashes after each step | Complete | P: `test_crashes_after_each_step_…` |
| Architecture §9.1: staging's narrow access; the temporary restore key | Complete | Drill |
| REV-045 I10-001 (ADR-009, AC-16.7: an intent never purges another section that takes its unit's IDs) | Complete | P: `test_i10_001_an_old_intent_never_purges_a_new_section_with_the_same_ids`, `test_the_intent_records_the_units_creation_time_and_a_restore_still_finds_it` |
| REV-045 I10-002 (architecture §17.4: Authentik's backup) | Deferred to I-12 (D-137) | — |
| REV-046 I10-001 (ADR-009, AC-16.7: identity matching per intent; an old intent stays inert when the new section is corrected) | Complete | P: `test_rev_046_an_old_intent_stays_inert_when_the_new_section_is_corrected` |
| REV-047 I10-003 (plan §10.2, AC-35.1 part: the restore drill on DSU staging) | **Open:** waits for the staging server; I-10 stays open until done (D-139) | Local rehearsal only: `make drill` (CI) |
| ADR-012: encryption at rest (staging and production) | Complete for MySQL | Drill: every application table encrypted |
| NFR-USA-004 (I-10 screens) | axe-core: no violations | e2e: the confirmation, the section after the correction, System status |
