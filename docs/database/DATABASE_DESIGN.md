# Database Design — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/database/DATABASE_DESIGN.md` |
| Version | 1.2 (approved; amended by D-133 and D-135) |
| Date | 2026-12-01 |
| Phase | Phase 5 — Database Design (`CLAUDE.md` numbering, D-054; authorized by D-102) |
| Author | Claude Code (development agent) |
| Baseline | Architecture v1.0 and ADR-001 – ADR-012 (D-101); SRS v1.6; methodology M-1.0; integration feasibility v1.0; decisions D-001 – D-106 |
| Status | **Approved by the owner (D-106).** Phase 5 complete, after reviews REV-020 – REV-022. Q-77 – Q-79 answered (D-103 – D-105). No questions open. Amended by D-133 (`finding.with_sessions`, §5.10; migration 0003) and D-135 (`finding.full_detail_only`, §5.10; migration 0004). |
| New ADR | `docs/decisions/ADR-013-append-only-versions-and-a-global-revision-clock.md` |

## 1. Scope

This document completes the database part of spec §7 Phase 4, which D-054 made a separate checkpoint:

- the entity-relationship diagrams (§4);
- the logical and physical schema, with keys, cardinalities, unique constraints and indexes (§5);
- how versioning is implemented physically (§6);
- the schema-level constraints for evidence and mappings (§5, §6, §7);
- representative SQL for distinct-evidence resolution, without double counting (§8);
- how the schema supports shared courses, program-specific mappings, anonymous evidence, distributions, deduplication and reproducibility (§10);
- database accounts, server configuration and the migration plan (§12, §13).

**No production code is written in this phase.** DDL fragments are illustrative and become Alembic migrations in Phase 8.

**Inputs.** Architecture v1.0, especially §6 (conceptual model), §9 (evidence identity), §9.1 (purge protocol), §10 (resolution and snapshots) and §14 (versioning); SRS v1.6; M-1.0.

## 2. Design Decisions

| ID | Decision | Why |
|---|---|---|
| DB-01 | **Identity and version tables.** Every versioned concept has an identity row and append-only version rows. A version is never updated in its result-affecting columns and never deleted, except by the BR-R08 purge. | ADR-006; architecture §14; REV-015 ARCH-001-02 |
| DB-02 | **No "effective to" column.** The version in effect at a term is the one with the greatest `(effective_from_seq, version_no)` not after that term. Ending or discontinuing something is a new version with `active = false` or status `discontinued`. | Keeps version rows immutable: closing a version never edits it |
| DB-03 | **A global revision clock** stamps every version and every finalization. A finalized section uses the versions with `revision_no` up to its finalization's. | ADR-013. Binds finalized sections to the versions in effect (AC-11.6) without per-section binding tables, and closes a commit-order race (§6.3) |
| DB-04 | **Reporting unit.** Evidence, eligibility, withheld records and the workflow belong to a *reporting unit*: a section or a section group. | Glossary ("Assessment (section)"); MR-25; BR-R07 |
| DB-05 | **"Same course" is declarative.** Composite foreign keys carry `course_id` from reporting unit to instrument, component and component→CLO mapping, so a component can only map to a CLO of its own course. | Core integrity rule; no trigger needed |
| DB-06 | **Exact numbers only.** Raw scores and maxima are `DECIMAL(14,6)`; configured values `DECIMAL(9,4)`. No floating-point column exists. **Exact values inside JSON are strings**, because MySQL stores JSON numbers as doubles. | ADR-004; AC-17.5, AC-21.4 |
| DB-07 | **Purgeable values never leave their tables.** Counts, scores, distributions, fingerprints and eligible counts of evidence are never copied into the audit log, the workflow comments or any other table that the purge does not reach. **Free text about a reporting unit lives only in rows the purge deletes or clears;** audit events about a unit carry no free text (§7.3). | BR-R08, AC-16.5; a fingerprint of a small distribution can be reversed by trying every possibility; REV-020 DB-001-02 |
| DB-08 | **Defense in depth by trigger.** Triggers refuse updates to immutable columns and deletes outside the purge, which they recognize by a **transaction-scoped guard row** (§6.2); database privileges make the audit table insert-only. | Architecture §14 requires the data layer to enforce immutability |
| DB-09 | **No binary log, no general or slow query log** on the production server. | They would keep purged values and imported values outside the tables (§12.2). Approved by the owner (D-103), amending architecture §17.3 (v1.1). |
| DB-10 | **One reporting unit per evidence chain, declaratively.** Datasets, versions, submissions and eligibility declarations carry `reporting_unit_id` (and, below the instrument, `instrument_id`) inside their composite foreign keys, so a link across units or instruments is rejected by the database. | REV-020 DB-001-01: the purge deletes by `reporting_unit_id`, which is only complete if nothing can link across units |
| DB-11 | **Identity rows are immutable.** `instrument` and `component` rows never change in place, apart from descriptive columns. A changed component classification is a **replacement component**, not an edit (§5.6). | REV-020 DB-001-03; ADR-006: result-affecting definition changes must not alter earlier finalized results |

## 3. Conventions

| Topic | Convention |
|---|---|
| Engine and character set | InnoDB; `utf8mb4` with `utf8mb4_0900_ai_ci`; table encryption on (ADR-012) |
| Names | Singular `snake_case` tables; `id` primary keys; foreign keys named `<table>_id` |
| Primary keys | `BIGINT UNSIGNED AUTO_INCREMENT`, except natural keys noted. Purge IDs are random 16-byte values (`BINARY(16)`). |
| Times | `DATETIME(6)` in UTC; the server time zone is `+00:00` |
| Exact numbers | DB-06 |
| Enumerations | `ENUM` for closed sets fixed by approved rules; changing one is a migration |
| Optimistic concurrency | Mutable rows carry `row_version INT UNSIGNED`, checked with `If-Match` (ADR-011) |
| Deletion | Records used in finalized results are deactivated, never deleted (architecture §14). Only the purge deletes evidence. Users are never deleted. |
| Partial uniqueness | MySQL has no filtered index. A generated column that is `NULL` outside the rule's scope carries the unique index. |
| Effective terms | Version rows store `effective_from_term_id` **and** `effective_from_seq`, with a composite foreign key to `term(id, sequence)` `ON UPDATE CASCADE`, so the sequence is indexable and cannot drift (§5.3) |

## 4. Entity-Relationship Diagrams

The model is split into three diagrams. Version tables are drawn next to their identity tables. **There is no Student entity**, no student identifier and no student-linked record (spec §7; AC-04.3).

### 4.1 Organization, Terms and Curriculum

```mermaid
erDiagram
  org_unit ||--o{ org_unit : "college has departments"
  org_unit ||--o{ program : owns
  org_unit ||--o{ course : owns
  term ||--o{ term : "term has sessions"
  period ||--|{ period_term : includes
  term ||--o{ period_term : "is in"
  program ||--o{ program_course : includes
  course ||--o{ program_course : "is included in"
  program_course ||--|{ program_course_version : "effective by term"
  course |o--o| program_course : "responsible program (0..1)"
  course ||--o{ clo : has
  clo ||--|{ clo_version : versions
  program ||--o{ plo : has
  plo ||--|{ plo_version : versions
  program ||--o{ clo_plo_mapping : owns
  clo ||--o{ clo_plo_mapping : "mapped by"
  plo ||--o{ clo_plo_mapping : "mapped to"
  clo_plo_mapping ||--|{ clo_plo_mapping_version : versions
  accreditation_agency ||--o{ framework : publishes
  framework ||--|{ framework_version : versions
  framework_version ||--|{ accreditation_outcome : contains
  plo ||--o{ plo_outcome_mapping : "mapped to"
  accreditation_outcome ||--o{ plo_outcome_mapping : "mapped by"
  plo_outcome_mapping ||--|{ plo_outcome_mapping_version : versions
  program ||--o{ expected_evidence : designates
  clo ||--o{ expected_evidence : "is expected"
```

### 4.2 Sections, Evidence, Mapping and Workflow

```mermaid
erDiagram
  course ||--o{ section : offers
  term ||--o{ section : "is offered in"
  section_group |o--o{ section : groups
  section ||--o{ section_instructor : "taught by"
  user_account ||--o{ section_instructor : teaches
  section |o--|| reporting_unit : "is a"
  section_group |o--|| reporting_unit : "is a"
  reporting_unit ||--o{ instrument : has
  instrument ||--|{ instrument_version : versions
  instrument ||--|{ component : has
  component |o--o| component : "replaces"
  reporting_unit ||--o{ evidence_submission : receives
  component ||--o{ evidence_dataset : "per administration"
  evidence_dataset ||--|{ evidence_version : versions
  evidence_submission ||--|{ evidence_version : produced
  evidence_version ||--|{ score_frequency : "raw score, count"
  evidence_version ||--o{ exclusion_count : "reason, count"
  reporting_unit ||--o{ eligibility_declaration : versions
  reporting_unit ||--o{ withheld_record : records
  reporting_unit |o--o| purge_hold : "held while unconfirmed"
  reporting_unit ||--o{ purges_applied : purged
  component ||--o{ component_clo_mapping : "mapped by"
  clo ||--o{ component_clo_mapping : "mapped to"
  component_clo_mapping ||--|{ component_clo_mapping_version : versions
  reporting_unit ||--|{ unit_assessment : "cycles"
  unit_assessment ||--o{ assessment_event : transitions
```

### 4.3 Identity, Access, Settings, Reports and Audit

```mermaid
erDiagram
  user_account ||--o| local_credential : has
  user_account ||--o| totp_credential : has
  user_account ||--o{ oidc_identity : "linked to"
  user_account ||--o{ user_session : has
  user_account ||--o{ role_assignment : holds
  org_unit |o--o{ role_assignment : "scope"
  program |o--o{ role_assignment : "scope"
  methodology_version ||--o{ program_report_snapshot : "used by"
  program ||--o{ setting_value : "program scope"
  plo |o--o{ setting_value : "outcome scope"
  clo |o--o{ setting_value : "outcome scope"
  program ||--o{ category_set : "versions"
  category_set ||--|{ performance_category : contains
  program ||--o{ program_report_snapshot : finalizes
  period ||--o{ program_report_snapshot : covers
  program_report_snapshot ||--|{ snapshot_reporting_unit : includes
  reporting_unit ||--o{ snapshot_reporting_unit : "is in"
  program_report_snapshot |o--o{ finding : interprets
  user_account ||--o{ finding : writes
  revision ||--o{ audit_event : "context"
```

## 5. Logical and Physical Schema

Each table lists its columns, then its keys and constraints. Types are MySQL 8.4. Unless stated, columns are `NOT NULL`. "Imm." marks a table whose rows are immutable apart from the listed descriptive columns (§6.2).

### 5.1 Identity (`identity` module)

| Table | Columns | Keys and constraints |
|---|---|---|
| `user_account` | `id`; `username VARCHAR(100)`; `display_name VARCHAR(200)`; `email VARCHAR(254) NULL`; `status ENUM('active','deactivated')`; `local_login_enabled BOOL`; `oidc_login_enabled BOOL`; `is_break_glass BOOL`; `break_glass_key TINYINT AS (IF(is_break_glass,1,NULL))`; `created_at`; `updated_at`; `row_version` | UNIQUE (`username`); UNIQUE (`break_glass_key`): at most one break-glass account (AC-02.7); INDEX (`email`). **Email is not unique**: AC-02.5 refuses linking when two users share it. Staff only; no student is ever a user. |
| `local_credential` | `user_id` PK; `password_hash VARCHAR(255)` (Argon2id encoded); `must_change_password BOOL`; `password_changed_at`; `failed_attempts SMALLINT UNSIGNED`; `locked_until DATETIME(6) NULL` | FK `user_id` → `user_account` |
| `totp_credential` | `user_id` PK; `secret_ciphertext VARBINARY(255)`; `key_id VARCHAR(32)` (application key used); `verified_at NULL`; `last_used_step BIGINT NULL` (replay refusal) | FK → `user_account`. The secret is encrypted by the application (ADR-012). |
| `oidc_identity` | `id`; `user_id`; `issuer VARCHAR(255)`; `subject VARCHAR(255)`; `link_method ENUM('administrator','verified_email')`; `linked_at`; `linked_by NULL` | UNIQUE (`issuer`, `subject`); FK → `user_account`. Unlinking deletes the row, and the audit records it (AC-02.11). |
| `user_session` | `id BINARY(32)` (SHA-256 of the cookie token; the token itself is never stored); `user_id`; `auth_method ENUM('local','oidc')`; `mfa_satisfied BOOL`; `csrf_token_hash BINARY(32)`; `created_at`; `last_activity_at`; `absolute_expiry_at` | FK → `user_account` `ON DELETE CASCADE`; INDEX (`user_id`, `auth_method`) for per-method termination (AC-02.9, AC-02.10); INDEX (`absolute_expiry_at`) for cleanup. Expired rows are deleted at login and at startup (no job system). |
| `auth_throttle` | `key_hash BINARY(32)` PK (HMAC of the normalized username or the client address); `failures SMALLINT UNSIGNED`; `window_started_at`; `locked_until NULL` | Shared by all gunicorn workers. Never stores an attempted username, which may be a mistyped password (AC-02.3). |

### 5.2 Access (`access` module)

| Table | Columns | Keys and constraints |
|---|---|---|
| `role_assignment` | `id`; `user_id`; `role ENUM('administrator','director','stakeholder')`; `access ENUM('manage','read')`; `scope_type ENUM('institution','org_unit','program')`; `org_unit_id NULL`; `program_id NULL`; `scope_key VARCHAR(40) AS (CONCAT(scope_type,':',COALESCE(org_unit_id,program_id,0)))`; `granted_at`; `granted_by` | UNIQUE (`user_id`, `role`, `access`, `scope_key`). CHECKs: scope columns match `scope_type`; `administrator` ⇒ institution scope and `manage`; `stakeholder` ⇒ `read`. |

**Instructor access is not a role row.** It comes from `section_instructor` (architecture §7, column S). A user holding both Director and Instructor permissions (AC-01.3) has a Director row and section assignments.

Scope is resolved at access time by joining the resource's organizational position to these rows (ADR-008; AC-03.5). Nothing is denormalized into the scope, so a program added to a department is covered at once.

### 5.3 Organization and Terms (`org`, `terms`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `org_unit` | `id`; `unit_type ENUM('college','department')`; `code VARCHAR(20)`; `name VARCHAR(200)`; `parent_id NULL`; `status ENUM('active','inactive')`; `row_version` | UNIQUE (`code`); FK `parent_id` → `org_unit`; CHECK colleges have no parent. A trigger requires a department's parent to be a college (AC-04.4). |
| `program` | `id`; `code VARCHAR(20)`; `name VARCHAR(200)`; `level ENUM('undergraduate','graduate')`; `owning_unit_id`; `status ENUM('active','discontinued')`; `row_version` | UNIQUE (`code`) (AC-04.1); FK → `org_unit`. Renames are edited in place and audited; snapshots copy the name at finalization (AC-04.2). |
| `term` | `id`; `parent_term_id NULL`; `code VARCHAR(20)`; `name VARCHAR(100)`; `term_type ENUM('fall','spring','summer','winter','session')`; `academic_year CHAR(9)`; `start_date DATE`; `end_date DATE`; `sequence INT NULL`; `status ENUM('planned','active','closed')`; `submission_deadline DATE NULL`; `row_version` | UNIQUE (`code`); UNIQUE (`sequence`); UNIQUE (`id`, `sequence`) (target of version foreign keys); FK `parent_term_id` → `term`. CHECKs: `(parent_term_id IS NULL) = (sequence IS NOT NULL)`; `(parent_term_id IS NULL) = (term_type <> 'session')`; `end_date >= start_date`. Triggers: a session's parent must be a term (one level, AC-05.3); `sequence` cannot change once `status <> 'planned'`. |
| `period` | `id`; `code VARCHAR(30)`; `name VARCHAR(100)`; `row_version` | UNIQUE (`code`) |
| `period_term` | `period_id`; `term_id` | PK (`period_id`, `term_id`). A period lists terms **and** sessions explicitly, so "Fall 2025 including sessions" and "without sessions" are different periods (AC-05.2; BR-R06). |

**Sessions carry no sequence of their own.** A session's effective sequence is its parent's: `COALESCE(parent.sequence, term.sequence)` (AC-05.1). Version rows may only be effective from a term, never a session. This is enforced because their `effective_from_seq` is `NOT NULL` and a session's `sequence` is `NULL`, so the composite foreign key cannot match a session.

### 5.4 Curriculum (`curriculum`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `course` | `id`; `subject VARCHAR(10)`; `number VARCHAR(10)`; `title VARCHAR(200)`; `credits DECIMAL(4,2)`; `owning_unit_id`; `first_effective_term_id`; `status ENUM('active','inactive')`; `responsible_program_id NULL`; `row_version` | UNIQUE (`subject`, `number`) (AC-06.1); FK (`id`, `responsible_program_id`) → `program_course` (`course_id`, `program_id`): the responsible program must be a curriculum program of the course (AC-06.1, AC-06.6); `NULL` = pending assignment (AC-06.5). Only CRS-001 attributes (AC-06.4). |
| `program_course` | `id`; `program_id`; `course_id` | UNIQUE (`course_id`, `program_id`); INDEX (`program_id`). The pair exists once; its effect over time is in versions. |
| `program_course_version` | `id`; `program_course_id`; `version_no`; `effective_from_term_id`; `effective_from_seq`; `revision_no`; `active BOOL`; `requirement ENUM('required','elective')` | Imm. UNIQUE (`program_course_id`, `version_no`); FK (`effective_from_term_id`, `effective_from_seq`) → `term` (`id`, `sequence`) `ON UPDATE CASCADE`; INDEX (`program_course_id`, `effective_from_seq` DESC, `version_no` DESC). Ending an association is a version with `active = false`, refused while the program is responsible (AC-06.6, service rule). |
| `clo` | `id`; `course_id`; `replaces_clo_id NULL`; `created_at` | UNIQUE (`id`, `course_id`). A replacement is a new row pointing to its predecessor (BR-R14). |
| `clo_version` | `id`; `clo_id`; `version_no`; `effective_from_term_id`; `effective_from_seq`; `revision_no`; `change_class ENUM('initial','correction','revision','discontinuation')`; `comparable_to_previous BOOL NULL`; `status ENUM('active','discontinued')`; `code VARCHAR(20)` (descriptive); `description TEXT` (descriptive) | Imm. except `code`, `description`. UNIQUE (`clo_id`, `version_no`); version FK and index as above. CHECK `comparable_to_previous` is set exactly when `change_class = 'revision'` (D-032; MR-36). |
| `plo` | `id`; `program_id`; `replaces_plo_id NULL`; `adopted_outcome_id NULL` | UNIQUE (`id`, `program_id`); FK `adopted_outcome_id` → `accreditation_outcome` (AC-09.2) |
| `plo_version` | as `clo_version`, with `title VARCHAR(200)` and `description TEXT` descriptive | Imm. except `code`, `title`, `description`. Adoption copies the framework text automatically into version 1 (AC-09.2). |
| `accreditation_agency` | `id`; `name VARCHAR(100)` | UNIQUE (`name`) |
| `framework` | `id`; `agency_id`; `name VARCHAR(100)` | UNIQUE (`agency_id`, `name`) |
| `framework_version` | `id`; `framework_id`; `label VARCHAR(40)`; `effective_from_term_id`; `effective_to_term_id NULL` | UNIQUE (`framework_id`, `label`) (AC-09.1). Reference data; a changed outcome set is a new framework version. |
| `accreditation_outcome` | `id`; `framework_version_id`; `code VARCHAR(20)`; `text TEXT` | UNIQUE (`framework_version_id`, `code`) |
| `clo_plo_mapping` | `id`; `program_id`; `clo_id`; `plo_id` | UNIQUE (`clo_id`, `plo_id`); INDEX (`plo_id`, `clo_id`); FK (`plo_id`, `program_id`) → `plo` (`id`, `program_id`): the mapping belongs to the PLO's program (program-specific, AC-10.1) |
| `clo_plo_mapping_version` | `id`; `mapping_id`; `version_no`; `effective_from_term_id`; `effective_from_seq`; `revision_no`; `active BOOL`; `confirmation ENUM('confirmed','needs_confirmation')`; `confirmed_clo_version_id NULL` | Imm. Version FK and index. A revision of a shared CLO appends a `needs_confirmation` version to other programs' mappings, effective from the revision's term (AC-08.2; BR-R14). |
| `plo_outcome_mapping` | `id`; `plo_id`; `outcome_id` | UNIQUE (`plo_id`, `outcome_id`); INDEX (`outcome_id`) (AC-09.4) |
| `plo_outcome_mapping_version` | `id`; `mapping_id`; `version_no`; `effective_from_term_id`; `effective_from_seq`; `revision_no`; `active BOOL` | Imm. Version FK and index. |
| `expected_evidence` | `id`; `program_id`; `clo_id`; `term_id NULL`; `period_id NULL`; `designated_by`; `designated_at` | CHECK exactly one of `term_id`, `period_id`; UNIQUE (`program_id`, `clo_id`, `term_id`, `period_id`) via generated keys (MAP-006, AC-10.4). Coverage figures are copied into snapshots. |

The curriculum relation is many-to-many: one course row, several `program_course` rows (CRS-003). **Shared courses** therefore have one set of CLOs, sections and evidence, reached by each program through its own `program_course` and `clo_plo_mapping` rows (§10).

### 5.5 Sections (`sections`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `section` | `id`; `course_id`; `term_id`; `section_number VARCHAR(10)`; `crn VARCHAR(10) NULL`; `canvas_section_id VARCHAR(40) NULL`; `section_group_id NULL`; `row_version` | UNIQUE (`course_id`, `term_id`, `section_number`) (AC-11.2); UNIQUE (`term_id`, `crn`); UNIQUE (`id`, `course_id`, `term_id`); FK (`section_group_id`, `course_id`, `term_id`) → `section_group` (`id`, `course_id`, `term_id`): a group contains only sections of **the same course and term** (AC-11.3; glossary). `section_number` is a string, so "01" stays "01" (AC-11.1). |
| `section_group` | `id`; `course_id`; `term_id`; `label VARCHAR(100)`; `canvas_course_id VARCHAR(40) NULL` | UNIQUE (`id`, `course_id`, `term_id`) |
| `section_instructor` | `section_id`; `user_id`; `assigned_at`; `assigned_by` | PK (`section_id`, `user_id`); INDEX (`user_id`) |
| `reporting_unit` | `id`; `unit_kind ENUM('section','group')`; `section_id NULL`; `section_group_id NULL`; `course_id`; `term_id` | UNIQUE (`section_id`); UNIQUE (`section_group_id`); UNIQUE (`id`, `course_id`); INDEX (`term_id`, `course_id`); CHECK exactly one of `section_id`, `section_group_id`, matching `unit_kind`; FK (`section_id`, `course_id`, `term_id`) → `section`; FK (`section_group_id`, `course_id`, `term_id`) → `section_group`. Created with each section and group. |

**Reporting unit (DB-04).** A section or a section group is one assessment context: it owns its instruments, evidence, eligibility declarations, withheld records and workflow record (glossary; MR-25). A group's instructors are the union of its sections' instructors. A section may have its own evidence and also belong to a group whose combined evidence is separate. Neither is ever divided or repeated (MR-25).

### 5.6 Evidence (`evidence`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `instrument` | `id`; `reporting_unit_id`; `course_id`; `source ENUM('canvas','external')` (where the identity key comes from); `external_id VARCHAR(64) NULL`; `user_key VARCHAR(100) NULL`; `identity_key VARCHAR(180) AS (CASE source WHEN 'canvas' THEN CONCAT('canvas:',external_id) WHEN 'external' THEN CONCAT('user:',user_key) END) STORED NOT NULL`; `created_at` | UNIQUE (`reporting_unit_id`, `identity_key`) (architecture §9: instrument identity); UNIQUE (`id`, `reporting_unit_id`, `course_id`); UNIQUE (`id`, `reporting_unit_id`); FK (`reporting_unit_id`, `course_id`) → `reporting_unit` (`id`, `course_id`). **Exactly one source-appropriate key** (DB-001-04): CHECK `(source = 'canvas' AND external_id IS NOT NULL AND user_key IS NULL) OR (source = 'external' AND user_key IS NOT NULL AND external_id IS NULL)`; CHECK `CHAR_LENGTH(TRIM(COALESCE(external_id, user_key))) > 0`. Because `identity_key` is `NOT NULL`, the unique index has no `NULL` escape. **Immutable** (trigger, DB-11). |
| `instrument_version` | `id`; `instrument_id`; `version_no`; `revision_no`; `evidence_type ENUM('direct','indirect')`; `selection_mode ENUM('total','items')`; `group_graded BOOL`; `name VARCHAR(200)` (descriptive); `instrument_type ENUM('exam','quiz','assignment','project','rubric','other')` (descriptive); `assessment_date DATE NULL` (descriptive); `max_score DECIMAL(14,6) NULL` (descriptive) | Imm. except the descriptive columns. UNIQUE (`instrument_id`, `version_no`). Mode, evidence type and the group-graded flag affect results, so a change is a new version (AC-12.3, AC-18.2, AC-25.4). |
| `component` | `id`; `instrument_id`; `reporting_unit_id`; `course_id`; `component_key VARCHAR(100)`; `level ENUM('total','item')`; `component_type ENUM('score','question','rubric_total','rubric_criterion')`; `title VARCHAR(200)` (descriptive); `retired_at DATETIME(6) NULL`; `replaces_component_id NULL`; `current_key VARCHAR(100) AS (IF(retired_at IS NULL, component_key, NULL)) STORED` | UNIQUE (`instrument_id`, `current_key`): one current component per key; UNIQUE (`replaces_component_id`): a component is replaced at most once; UNIQUE (`id`, `course_id`); UNIQUE (`id`, `reporting_unit_id`); UNIQUE (`id`, `instrument_id`, `reporting_unit_id`); UNIQUE (`id`, `instrument_id`, `component_key`); FK (`instrument_id`, `reporting_unit_id`, `course_id`) → `instrument`; **FK (`replaces_component_id`, `instrument_id`, `component_key`) → `component` (`id`, `instrument_id`, `component_key`)**: a replacement names an earlier component of the same instrument and key, which already exists when it is inserted (REV-021 DB-002-02). **Immutable except `title`, and `retired_at`, which is set once from `NULL`** (trigger, DB-11). A `BEFORE INSERT` trigger refuses a `replaces_component_id` whose component is not retired: `level` and `component_type` never change in place (DB-001-03). An assignment score and a rubric total on one Canvas assignment are two total-level components of one instrument (AC-12.2). |
| `evidence_submission` | `id`; `reporting_unit_id`; `instrument_id`; `revision_no`; `file_format ENUM('canvas_gradebook','canvas_classic_quiz','canvas_new_quiz','canvas_rubric','standard_csv','manual')`; `payload_schema_version SMALLINT UNSIGNED`; `fingerprint BINARY(32)`; `classification ENUM('new','score_revision','definition_revision','eligibility_correction','new_administration','combined')`; `attempt_policy ENUM('keep_highest','keep_latest','average','none') NULL`; `declined_items JSON` (codes and reasons only); `eligibility_declaration_id`; `single_section_attested BOOL`; `submitted_by`; `submitted_at` | INDEX (`instrument_id`, `id` DESC) (latest fingerprint for the duplicate check, AC-16.1); UNIQUE (`id`, `instrument_id`, `reporting_unit_id`); FK (`instrument_id`, `reporting_unit_id`) → `instrument` (`id`, `reporting_unit_id`); **FK (`eligibility_declaration_id`, `reporting_unit_id`) → `eligibility_declaration` (`id`, `reporting_unit_id`)**: a submission can only use its own unit's declaration (DB-10). Purged with the unit (DB-07). An exact duplicate creates no row. |
| `evidence_dataset` | `id`; `component_id`; `instrument_id`; `reporting_unit_id`; `administration_no SMALLINT UNSIGNED DEFAULT 1` | UNIQUE (`component_id`, `administration_no`) (identity key, architecture §9; AC-16.2); UNIQUE (`id`, `instrument_id`, `reporting_unit_id`); FK (`component_id`, `instrument_id`, `reporting_unit_id`) → `component` (`id`, `instrument_id`, `reporting_unit_id`) (DB-10); INDEX (`reporting_unit_id`) |
| `evidence_version` | `id`; `dataset_id`; `instrument_id`; `reporting_unit_id`; `version_no`; `revision_no`; `submission_id`; `max_score DECIMAL(14,6)`; `min_score DECIMAL(14,6) DEFAULT 0`; `n_valid INT UNSIGNED`; `capped_count INT UNSIGNED`; `floored_count INT UNSIGNED`; `rules_version VARCHAR(20)`; `created_at` | Fully immutable; deleted only by the purge. UNIQUE (`dataset_id`, `version_no`); **FK (`dataset_id`, `instrument_id`, `reporting_unit_id`) → `evidence_dataset` (`id`, `instrument_id`, `reporting_unit_id`); FK (`submission_id`, `instrument_id`, `reporting_unit_id`) → `evidence_submission` (`id`, `instrument_id`, `reporting_unit_id`)** (DB-10); INDEX (`reporting_unit_id`); CHECKs `max_score > min_score`, `max_score > 0` (AC-17.3). **Never references a CLO or PLO** (separation of evidence and mappings, architecture §6). |
| `score_frequency` | `evidence_version_id`; `raw_score DECIMAL(14,6)`; `obs_count INT UNSIGNED` | PK (`evidence_version_id`, `raw_score`); FK `ON DELETE CASCADE`; CHECK `obs_count > 0`. Raw values are stored uncapped (BR-R01). The rows of a version are a set: no order, no link to rows of other components (AC-13.3). |
| `exclusion_count` | `evidence_version_id`; `reason ENUM('test_student','withdrawn','excused','missing','ungraded','no_score','non_numeric')`; `obs_count INT UNSIGNED` | PK (`evidence_version_id`, `reason`); FK `ON DELETE CASCADE`; CHECK `obs_count > 0` (BR-R02; AC-17.4) |
| `eligibility_declaration` | `id`; `reporting_unit_id`; `version_no`; `revision_no`; `basis ENUM('counted_gradebook','declared')`; `eligible_count SMALLINT UNSIGNED`; `declared_by`; `declared_at` | Imm. UNIQUE (`reporting_unit_id`, `version_no`); UNIQUE (`id`, `reporting_unit_id`) (target of the submission's same-unit key); FK `reporting_unit_id` → `reporting_unit`; **CHECK `eligible_count >= 5`**: a count below 5 can never be stored (BR-R07). The largest-component-N check is a service rule (AC-14.4), with `n_valid` available. |
| `withheld_record` | `id`; `reporting_unit_id`; `reason ENUM('fewer_than_5','purged_after_correction')`; `instrument_names JSON` (strings); `recorded_by`; `recorded_at`; `purge_id BINARY(16) NULL` | No count, score or N column exists (AC-15.1) |
| `purge_hold` | `reporting_unit_id` PK; `purge_id BINARY(16)`; `ledger_sequence BIGINT UNSIGNED`; `requested_by`; `requested_at` | UNIQUE (`purge_id`). A held unit is excluded from every result (§9.1 step 1). The correction's new count is not stored. |
| `purges_applied` | `purge_id BINARY(16)` PK; `reporting_unit_id`; `ledger_sequence BIGINT UNSIGNED`; `applied_at` | UNIQUE (`ledger_sequence`). Read by ledger replay (ADR-009). |
| `purge_guard` | `connection_id BIGINT UNSIGNED` PK (`CONNECTION_ID()` of the purging session); `purge_id BINARY(16)` | **Transaction-scoped delete guard** (REV-022 DB-003-01). The purge inserts its row as its first statement and deletes it as its last, before `COMMIT`, so the row is never committed, and a rollback removes it. Emptied at startup. |

`n_valid` equals the sum of the version's `obs_count`s. It is stored for the consistency checks and the small-population badge, and a Phase 8 invariant test compares the two.

**Same-unit chain (DB-10; REV-020 DB-001-01).** Every evidence row carries its `reporting_unit_id`, and below the instrument its `instrument_id`, and reaches its parent through a composite foreign key that includes them:

- dataset → component, and component → instrument → reporting unit;
- version → dataset **and** version → submission, so a version, its dataset and its submission share one unit and one instrument;
- submission → instrument and submission → eligibility declaration, so a submission cannot use another unit's declaration and bypass the small-population check (BR-R07).

Everything reachable from a unit's datasets therefore has that unit's `reporting_unit_id`, and the purge's `WHERE reporting_unit_id = :unit` (§7.2) deletes all of it. The foreign keys have no cascade, so the purge's order (versions, datasets, submissions, declarations) is also the only order that succeeds. Which declaration a submission uses (the unit's latest) remains a service rule.

**Changing a component's classification (DB-11; REV-020 DB-001-03).** `level` and `component_type` are fixed for the life of a component; `level` decides which selection mode a mapping may use (BR-R03). If one must change, for example a standard-CSV column declared as an item that is really a total, the evidence service does the following in one revision-clock transaction:

1. it sets `retired_at` on the old component, which releases the key (`current_key` becomes `NULL`);
2. it inserts the new component with the same key, the new classification and `replaces_component_id` = the old one, which now exists and is retired;
3. it appends inactive versions of the old component's mappings, as for a mode change (AC-18.2).

MySQL checks unique and foreign keys row by row, not at commit, so this order is the one that satisfies both: the key is free before the insert, and the link points backwards to a row that already exists (REV-021 DB-002-02). If any step fails, the transaction rolls back and the old component stays current.

The old component, its datasets and its mapping versions remain. A section finalized before the change still resolves through them, at its `finalized_revision_no`, with the classification it was finalized with. The new component starts with no evidence and no mappings: the instructor maps it and resubmits, which re-checks the selection mode. A finalized unit is reopened first (AC-27.4). A component version table was considered and rejected: classification changes are rare corrections, and versioning would add a `LATERAL` step to every resolution query (§8.1) for them.

### 5.7 Mapping (`mapping`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `component_clo_mapping` | `id`; `component_id`; `clo_id`; `course_id` | UNIQUE (`component_id`, `clo_id`); INDEX (`clo_id`); FK (`component_id`, `course_id`) → `component` (`id`, `course_id`); FK (`clo_id`, `course_id`) → `clo` (`id`, `course_id`). **A component can only map to a CLO of its own course** (DB-05). Several CLOs per component and components per CLO are allowed (AC-18.3). |
| `component_clo_mapping_version` | `id`; `mapping_id`; `version_no`; `revision_no`; `active BOOL` | Imm. UNIQUE (`mapping_id`, `version_no`). Not term-effective: a section's mappings belong to that section's term. |

**Exclusive selection mode (BR-R03)** spans several rows, which MySQL cannot check declaratively. It is enforced by the mapping service when a mapping is written (AC-18.1), re-checked at submission and finalization, and covered by a database-level consistency query in the Phase 8 test suite. A mode change appends an instrument version and inactive versions of the instrument's mappings in one transaction (AC-18.2).

### 5.8 Workflow (`workflow`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `unit_assessment` | `id`; `reporting_unit_id`; `cycle_no SMALLINT UNSIGNED`; `status ENUM('not_started','in_progress','submitted','returned','finalized','not_required')`; `responsible_instructor_id NULL`; `status_reason TEXT NULL` (unit-linked free text, §7.3); `submitted_by NULL`; `submitted_at NULL`; `finalized_by NULL`; `finalized_at NULL`; `finalized_revision_no NULL`; `reopened_by NULL`; `reopened_at NULL`; `reopen_reason TEXT NULL` (unit-linked free text, the reason AC-27.4 requires); `row_version` | UNIQUE (`reporting_unit_id`, `cycle_no`); INDEX (`reporting_unit_id`, `status`, `cycle_no` DESC). CHECK `status = 'finalized'` ⇔ `finalized_revision_no` set. Trigger: a finalized cycle is immutable except for setting the three reopen columns once, and for the purge clearing `status_reason` and `reopen_reason` (only while the purge guard is present, §7.2). Reopening appends cycle *n* + 1 and keeps cycle *n* (AC-27.4). |
| `assessment_event` | `id`; `unit_assessment_id`; `event_kind ENUM('transition','reassignment')`; `from_status`; `to_status`; `actor_id`; `occurred_at`; `comment TEXT NULL` (unit-linked free text, §7.3) | INDEX (`unit_assessment_id`, `occurred_at`). Return comments (AC-27.2) and reassignment reasons (AC-27.6; `from_status = to_status`). The entry form warns against student information, as for findings (AC-32.4). |

Workflow authority (BR-R15) is a policy decision in `access`, evaluated against `course.responsible_program_id`, role assignments and `submitted_by`. It needs no extra columns. Task lists (AC-27.7) are queries, not tables.

### 5.9 Settings and Methodology (`settings`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `methodology_version` | `id`; `code VARCHAR(20)`; `approved_by_decision VARCHAR(10)`; `effective_from_term_id NULL`; `effective_from_seq NULL`; `created_at` | Imm. UNIQUE (`code`). Seeded with M-1.0 (D-085), effective from the start (`NULL`). |
| `setting_value` | `id`; `setting_key ENUM('mean_target','observation_threshold','percentage_target','diagnostic_difference_threshold','low_n_threshold','instrument_share_threshold','course_share_threshold')`; `scope_type ENUM('institution','program','plo','clo')`; `program_id NULL`; `plo_id NULL`; `clo_id NULL`; `scope_key` (generated); `version_no`; `effective_from_term_id NULL`; `effective_from_seq NULL`; `revision_no`; `value DECIMAL(9,4) NULL` | Imm. UNIQUE (`setting_key`, `scope_key`, `version_no`). CHECKs: scope columns match `scope_type`; the four thresholds are institution-only (BR-R12, BR-R13); range by key (0 – 5 for means and thresholds; 0 – 100 for percentages; low-N ≥ 1). `value NULL` in a program or outcome row clears it, so the next level applies (AC-07.3, AC-07.5). An effective term of `NULL` means "from the start", used only by the seeded institutional defaults. |
| `category_set` | `id`; `program_id`; `version_no`; `effective_from_term_id`; `effective_from_seq`; `revision_no` | Imm. UNIQUE (`program_id`, `version_no`) (MR-44) |
| `performance_category` | `category_set_id`; `ordinal TINYINT UNSIGNED`; `label VARCHAR(40)`; `lower_bound DECIMAL(9,4)` | Imm. PK (`category_set_id`, `ordinal`); UNIQUE (`category_set_id`, `lower_bound`); CHECK `lower_bound` between 0 and 5. Contiguity and a first bound of 0 are checked by the service. |

**Precedence (BR-R11).** Each of the three target measures resolves separately: the outcome row in effect, else the program row, else the institution row. Every result records the resolved values (MR-40), and a snapshot copies them (architecture §10.4).

**Seeded values** (data migration): M-1.0; institutional mean target 3.50, threshold 3.00, percentage target 75; diagnostic difference 0.50; low-N 10; instrument share 50; course share 60. A new program receives the initial category set of MR-44.

### 5.10 Reports and Findings (`workflow`, `reporting`, `findings`)

| Table | Columns | Keys and constraints |
|---|---|---|
| `program_report_snapshot` | `id`; `program_id`; `period_id`; `methodology_version_id`; `finalized_by`; `finalized_at`; `report_model JSON`; `manifest JSON`; `content_sha256 BINARY(32)`; `reissue_of_finalized_at NULL`; `reissue_note VARCHAR(200) NULL` (fixed text written by the purge, never typed by a user) | INDEX (`program_id`, `period_id`, `finalized_at`). No updates (trigger); deleted only in a BR-R08 reissue (AC-16.6, AC-28.4). The reissue records the original's finalization time, not a foreign key, because the original is deleted. |
| `snapshot_reporting_unit` | `snapshot_id`; `reporting_unit_id` | PK (`snapshot_id`, `reporting_unit_id`); INDEX (`reporting_unit_id`): finds the snapshots a purge must reissue |
| `finding` | `id`; `author_id`; `finding_level ENUM('section_clo','course','clo','plo','program')`; `reporting_unit_id NULL`; `course_id NULL`; `clo_id NULL`; `plo_id NULL`; `program_id NULL`; `term_id NULL`; `with_sessions BOOL NULL` (whether the live course or program report included the term's sessions; NULL for section and snapshot findings, D-133); `full_detail_only BOOL NULL` (course and CLO findings: the interpreted result could be hidden from a viewer without full detail when the finding was written, so it is shown only to full-detail viewers of the course; NULL at other levels, D-135); `period_id NULL`; `snapshot_id NULL`; `as_of_revision_no BIGINT UNSIGNED` (the revision the interpreted report read at: for official results, the latest finalization among its units; for preliminary, the current revision); `result_status ENUM('preliminary','finalized')`; `body TEXT`; `needs_review BOOL DEFAULT FALSE` (set when relinked to a reissued snapshot, D-103 (b)); `created_at`; `updated_at`; `row_version` | CHECKs: the scope columns required by `finding_level` are set (AC-32.1); FK `snapshot_id` `ON DELETE RESTRICT`, so a reissue relinks findings first. INDEXes by each scope column. |

**What a finding links to (AC-32.2).** A finding on a finalized program report links to the snapshot. A finding on any other result links to its scope (with `term_id` and `with_sessions`), its basis (`result_status`) and `as_of_revision_no`. It is listed and exported only with results of the same basis and scope (REV-043 I9-001). A course or CLO finding marked `full_detail_only` is never shown to a viewer without full detail of the course, whatever its result becomes later (D-135). Because versions are append-only, the result as it was can be recomputed at that revision even after later revisions.

**Snapshot contents (architecture §10.4).**

- `report_model` is the full report, with every exact value as a rational string such as `"177/45"` (DB-06), and with program, outcome and unit names as they were at finalization (AC-04.2).
- `manifest` lists the period's terms, the reporting units and their `finalized_revision_no`, every evidence version, every curriculum, outcome and mapping version, the methodology version, and **the values used**: targets, thresholds, category boundaries, and each version's maximum, minimum and mode.

### 5.11 Audit and Revision Clock (`audit`, shared)

| Table | Columns | Keys and constraints |
|---|---|---|
| `audit_event` | `id`; `occurred_at`; `actor_kind ENUM('user','system','anonymous')`; `actor_user_id NULL`; `auth_method ENUM('local','oidc') NULL`; `action VARCHAR(64)`; `entity_type VARCHAR(64)`; `entity_id VARCHAR(64)`; `reporting_unit_id NULL` (set for every event on a reporting unit or anything belonging to it); `revision_no NULL`; `previous_values JSON NULL`; `new_values JSON NULL`; `reason TEXT NULL`; `request_id CHAR(36)` | INDEX (`entity_type`, `entity_id`, `occurred_at`); INDEX (`occurred_at`); INDEX (`actor_user_id`, `occurred_at`); INDEX (`reporting_unit_id`). **Insert and select only** for the application account; triggers also refuse updates and deletes (AC-34.2). DB-07: evidence and declaration events carry identifiers only. **CHECK `reporting_unit_id IS NULL OR reason IS NULL`**: an event about a unit has no free-text reason; the reason stays in the unit's own row, which the purge clears (§7.3). Free-text columns are never copied into `previous_values` or `new_values`; the audit records `{"changed": true}` for them. |
| `revision_clock` | `id TINYINT` PK (always 1); `last_revision_no BIGINT UNSIGNED` | One row. Locked at the start of every versioning transaction (§6.3). |
| `revision` | `revision_no BIGINT UNSIGNED` PK; `recorded_at`; `actor_user_id NULL`; `kind VARCHAR(40)` | One row per versioning transaction; `revision_no` columns elsewhere reference it |

## 6. Versioning Implementation

### 6.1 Selecting the Version in Effect

For an identity *x*, a term sequence *s* and a revision bound *r*:

> the version of *x* with the greatest (`effective_from_seq`, `version_no`) such that `effective_from_seq` ≤ *s* (or is `NULL`) and `revision_no` ≤ *r*; the identity is in effect only if that version is active.

- **Preliminary results** use *r* = the current revision.
- **A finalized unit** uses *r* = its `finalized_revision_no` (ADR-013).
- **Evidence** is not term-effective: a dataset's version in effect is the one with the greatest `version_no` such that `revision_no` ≤ *r*.

The descending composite index on each version table makes this an index lookup of a handful of rows. In SQL it is a `LATERAL` subquery with `ORDER BY … DESC LIMIT 1` (§8).

**Corrections versus revisions.** Every change to a result-affecting column is a new version (architecture §14). A correction normally keeps the effective term, so it outranks the version it corrects by `version_no`. A revision takes a later effective term. `change_class` and `comparable_to_previous` record what the Director declared (AC-07.2, D-032), and MR-36 reads them when pooling.

### 6.2 Immutability

| Table group | Updates | Deletes |
|---|---|---|
| Curriculum, outcome and mapping versions; instrument versions; settings; category sets; methodology; eligibility declarations | Refused except for the descriptive columns listed in §5 | Refused, except eligibility declarations during a purge |
| Evidence versions, frequencies, exclusions, datasets, submissions | Refused | Only while the purge guard is present (below) |
| `instrument`; `component` (DB-11) | Refused, except `component.title`, and `component.retired_at` once from `NULL` | Refused |
| Finalized `unit_assessment` cycles | Only the reopen columns, once; the purge clears `status_reason` and `reopen_reason` | Refused |
| Snapshots | Refused | Only while the purge guard is present (reissue) |
| `audit_event` | Refused (privilege and trigger) | Refused (privilege and trigger) |

Representative trigger:

```sql
CREATE TRIGGER clo_version_immutable BEFORE UPDATE ON clo_version
FOR EACH ROW
BEGIN
  IF NOT (NEW.clo_id <=> OLD.clo_id
      AND NEW.version_no <=> OLD.version_no
      AND NEW.effective_from_term_id <=> OLD.effective_from_term_id
      AND NEW.effective_from_seq <=> OLD.effective_from_seq
      AND NEW.revision_no <=> OLD.revision_no
      AND NEW.change_class <=> OLD.change_class
      AND NEW.comparable_to_previous <=> OLD.comparable_to_previous
      AND NEW.status <=> OLD.status) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'clo_version: result-affecting columns are immutable';
  END IF;
END;
```

**Limits of the triggers.**

- **The purge guard** is a row in `purge_guard` for the current connection: a protected delete is allowed only if `EXISTS (SELECT 1 FROM purge_guard WHERE connection_id = CONNECTION_ID())`. The purge inserts the row inside its transaction and deletes it before `COMMIT`.
  - **Why a row and not a session variable (REV-022 DB-003-01).** A user variable such as `@purge_id` belongs to the session and survives a rollback, so a purge that failed midway could leave deletes enabled on a pooled connection. The guard row is part of the transaction: a rollback removes it, and the row is never committed, so no other session ever sees it.
  - **Belt and braces in the application.** The purge runs on a dedicated connection inside `try`/`finally`: on any error it rolls back, and the connection is then closed rather than returned to the pool. The pool also rolls back every connection on return. At startup, before users are admitted, `DELETE FROM purge_guard` removes any row a defect might have committed, and the health check alerts if the table is ever non-empty outside a purge.
  - **Limit.** The guard protects against application bugs, not against a compromised application account, which could insert the row itself.
- `ON UPDATE CASCADE` from `term` does not fire triggers in InnoDB. That is intended: it only follows a sequence change on a term that is still `planned`.
- A schema test lists every table's trigger and fails if a version table lacks one.

### 6.3 The Revision Clock

**The race it prevents.** Suppose a mapping correction commits *after* a section is finalized, yet carries an earlier timestamp or auto-increment value. Timestamps and auto-increment values are assigned before commit, so a later-committed change could look older. The finalized section would then silently pick it up.

**The mechanism (ADR-013):**

1. Every transaction that creates versions, evidence or declarations, or finalizes a unit, starts with `SELECT last_revision_no FROM revision_clock WHERE id = 1 FOR UPDATE`.
2. It increments the value, inserts the `revision` row, and stamps its rows.
3. The lock is held until commit, so revision numbers are committed in order.
4. These transactions run at `READ COMMITTED`, so their reads after taking the lock see everything committed before it.

**Cost.** Versioning writes are serialized. At pilot scale (about 20 users, rare writes) this is negligible. Report reads, sessions and audit inserts do not take the lock. Program report finalization does not take it either: its manifest records explicit version identifiers.

## 7. Evidence Identity, Deduplication and Purge in the Schema

### 7.1 Identity and Deduplication

| Architecture rule (§9) | Schema |
|---|---|
| Identity: (reporting unit, instrument identity, component identity, administration number) | `instrument` UNIQUE (`reporting_unit_id`, `identity_key`), with `identity_key` `NOT NULL` and exactly one source key; `component` UNIQUE (`instrument_id`, `current_key`); `evidence_dataset` UNIQUE (`component_id`, `administration_no`) |
| Repeated import with the same unit and key resolves to one instrument (AC-16.1, AC-16.2) | The importer trims the key and looks it up by (`reporting_unit_id`, `identity_key`); the case-insensitive collation makes `Exam 1` and `exam 1` one key. Two concurrent imports cannot both insert: the second fails on the unique index and re-reads the first's row. |
| Fingerprint over the entire sanitized payload of a unit and instrument | `evidence_submission.fingerprint`, compared with the instrument's latest submission |
| One current version per dataset | `evidence_version` UNIQUE (`dataset_id`, `version_no`); the current version is the greatest `version_no` |
| New administration only when declared | A new `evidence_dataset` with the next `administration_no` |
| Eligibility correction | A new `eligibility_declaration` version; below 5, the purge |
| Identity never derived from values (AC-21.6) | No value column is part of any identity key |

Duplicate check:

```sql
SELECT s.fingerprint
FROM evidence_submission s
WHERE s.instrument_id = :instrument_id
ORDER BY s.id DESC
LIMIT 1;
-- equal to the incoming fingerprint → exact duplicate, nothing written (AC-16.1)
```

### 7.2 The Purge Transaction (architecture §9.1, step 3)

```sql
-- after staging's receipt covers the purge intent (or the local fsync in local-only mode)
START TRANSACTION;
INSERT INTO purge_guard (connection_id, purge_id) VALUES (CONNECTION_ID(), :purge_id);  -- guard on (DB-003-01)
-- free text on the unit (D-103 (b)):
DELETE FROM finding WHERE reporting_unit_id = :unit;
UPDATE assessment_event e JOIN unit_assessment ua ON ua.id = e.unit_assessment_id
   SET e.comment = NULL WHERE ua.reporting_unit_id = :unit;
UPDATE unit_assessment SET status_reason = NULL, reopen_reason = NULL   -- REV-020 DB-001-02
 WHERE reporting_unit_id = :unit;
-- findings that cover the unit without being recorded on it: kept and flagged (D-104)
UPDATE finding f
  LEFT JOIN clo c ON c.id = f.clo_id
  LEFT JOIN plo p ON p.id = f.plo_id
   SET f.needs_review = TRUE,
       f.body = :cleared_notice                                       -- D-105: text cleared, record kept
 WHERE f.snapshot_id IS NULL                                          -- snapshot findings: reissue below
   AND (f.term_id = :term
        OR f.period_id IN (SELECT period_id FROM period_term WHERE term_id = :term))
   AND (   (f.finding_level IN ('course','clo') AND COALESCE(f.course_id, c.course_id) = :course)
        OR (f.finding_level IN ('plo','program')
            AND COALESCE(f.program_id, p.program_id) IN
                (SELECT program_id FROM program_course WHERE course_id = :course)));
DELETE FROM evidence_version        WHERE reporting_unit_id = :unit;  -- cascades to frequencies, exclusions
DELETE FROM evidence_dataset        WHERE reporting_unit_id = :unit;
DELETE FROM evidence_submission     WHERE reporting_unit_id = :unit;  -- fingerprints (DB-07)
DELETE FROM eligibility_declaration WHERE reporting_unit_id = :unit;
-- for each snapshot in snapshot_reporting_unit for :unit:
--   insert the reissued snapshot without the unit, relink its findings and set
--   needs_review = TRUE and body = :cleared_notice on them (D-105), then delete the original
--   (AC-16.6; D-103 (b))
INSERT INTO withheld_record (reporting_unit_id, reason, instrument_names, recorded_by, recorded_at, purge_id)
  VALUES (:unit, 'purged_after_correction', :names, :user, UTC_TIMESTAMP(6), :purge_id);
INSERT INTO purges_applied (purge_id, reporting_unit_id, ledger_sequence, applied_at)
  VALUES (:purge_id, :unit, :seq, UTC_TIMESTAMP(6));
DELETE FROM purge_hold WHERE reporting_unit_id = :unit;
DELETE FROM purge_guard WHERE connection_id = CONNECTION_ID();     -- guard off; must affect 1 row
COMMIT;
-- on any error: ROLLBACK (which also removes the guard row), then close the connection
```

Instruments, components and mappings remain. They hold no values, and the withheld record names the instruments anyway (AC-15.1). Replay runs the same transaction for any `intent` whose `purge_id` is not in `purges_applied` (ADR-009).

**After the purge, no table holds the unit's distribution, N, mean or fingerprint** (AC-16.5). This holds because of DB-07 and DB-10: the audit log and other tables never received those values, every evidence row of the unit carries its `reporting_unit_id`, and free text about the unit is deleted or cleared (§7.3). Physical traces in free InnoDB pages are encrypted at rest (ADR-012), and the binary log is off (DB-09).

### 7.3 Free Text and the Purge (REV-020 DB-001-02)

A user can type a statistic, such as "N=4, mean=3.50", into any free-text field. Every free-text column is classified in the column catalogue (§11), and each class has a fixed purge treatment:

| Class | Columns | Treatment when the unit is purged |
|---|---|---|
| Unit-linked reasons and comments | `unit_assessment.status_reason`, `unit_assessment.reopen_reason`; `assessment_event.comment` (return comments, reassignment reasons) | Cleared (§7.2) |
| Findings recorded on the unit | `finding.body` with `reporting_unit_id` = the unit | Deleted (D-103 (b)) |
| Program findings on a reissued snapshot | `finding.body` | Record kept, relinked and flagged `needs_review` (D-103 (b)); **body replaced by the fixed notice** (D-105) |
| Other findings whose scope includes the unit | `finding.body` at course or CLO level for the unit's course and term (or a period including the term); PLO or program findings, not on a snapshot, of a program that includes the course, for the term or a period including it | Record kept and flagged `needs_review` (D-104); **body replaced by the fixed notice** (D-105) |
| Audit reasons | `audit_event.reason` | Not allowed on events about a unit (CHECK); the reason lives in the unit's row above, referenced by `entity_id`. Free text is never copied into `previous_values` or `new_values`. |
| Codes | `evidence_submission.declined_items` | Codes and fixed reasons only; deleted with the submission |
| System text | `program_report_snapshot.reissue_note`; `withheld_record.reason` | Written by the system, never typed |
| Labels | `instrument_version.name`, `component.title`, `section_group.label`, `withheld_record.instrument_names` | Kept: the withheld record must name the instruments (AC-15.1). Labels are names, usually taken from the Canvas file; the forms state that they must not contain statistics. Residual risk (§18). |

**Retained findings and AC-16.5 (REV-021 DB-002-01).** Flagging a retained finding does not remove a statistic quoted in its body, and AC-16.5 says no table holds the purged section's mean or N. The owner resolved this conflict (Q-79, D-105): the purge replaces the body of every finding it flags with a fixed notice, `This finding's text was removed because evidence it covered was removed under BR-R08. Please rewrite it.` The finding's record (author, scope, links, dates) is kept, and `needs_review` asks the author to rewrite it. The original text is not kept anywhere: there is no finding history table, and the audit never copies free text (§5.11).

**No evidence-related action accepts a free-text reason that survives a purge.** Reasons required by the SRS (reopening, AC-27.4; reassignment, AC-27.6) are stored in the unit's own rows and audited by reference, so the audit record stays permanent and the text does not.

## 8. Distinct-Evidence Resolution in SQL

### 8.1 Official PLO Evidence Set

E(p) for PLO `:plo_id` of program `:program_id` over period `:period_id` (architecture §10.2; BR-R04, BR-R05; MR-17):

```sql
WITH unit_ctx AS (                       -- finalized units of the period, with term sequence and as-of point
  SELECT ru.id AS unit_id, ru.course_id,
         COALESCE(tp.sequence, t.sequence) AS seq,
         fin.asof
  FROM period_term pt
  JOIN term t               ON t.id = pt.term_id
  LEFT JOIN term tp         ON tp.id = t.parent_term_id          -- sessions use the parent's sequence
  JOIN reporting_unit ru    ON ru.term_id = t.id
  JOIN LATERAL (
    SELECT ua.finalized_revision_no AS asof
    FROM unit_assessment ua
    WHERE ua.reporting_unit_id = ru.id AND ua.status = 'finalized'
    ORDER BY ua.cycle_no DESC LIMIT 1                            -- latest finalized cycle, kept while reopened (D-103 (a))
  ) fin ON TRUE
  WHERE pt.period_id = :period_id
    AND NOT EXISTS (SELECT 1 FROM purge_hold h WHERE h.reporting_unit_id = ru.id)
)
SELECT DISTINCT ev.id AS evidence_version_id                     -- set semantics: BR-R04
FROM unit_ctx u
-- 1. the course is in the program's curriculum at the unit's term
JOIN program_course pc ON pc.course_id = u.course_id AND pc.program_id = :program_id
JOIN LATERAL (
  SELECT v.active FROM program_course_version v
  WHERE v.program_course_id = pc.id
    AND v.effective_from_seq <= u.seq AND v.revision_no <= u.asof
  ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1
) pcv ON pcv.active
-- 2. direct evidence of the unit, in the version bound at finalization
JOIN instrument i ON i.reporting_unit_id = u.unit_id
JOIN LATERAL (
  SELECT v.evidence_type FROM instrument_version v
  WHERE v.instrument_id = i.id AND v.revision_no <= u.asof
  ORDER BY v.version_no DESC LIMIT 1
) iv ON iv.evidence_type = 'direct'
JOIN component c        ON c.instrument_id = i.id
JOIN evidence_dataset d ON d.component_id = c.id
JOIN LATERAL (
  SELECT v.id FROM evidence_version v
  WHERE v.dataset_id = d.id AND v.revision_no <= u.asof
  ORDER BY v.version_no DESC LIMIT 1
) ev ON TRUE
-- 3. component → CLO, active at finalization
JOIN component_clo_mapping m1 ON m1.component_id = c.id
JOIN LATERAL (
  SELECT v.active FROM component_clo_mapping_version v
  WHERE v.mapping_id = m1.id AND v.revision_no <= u.asof
  ORDER BY v.version_no DESC LIMIT 1
) m1v ON m1v.active
JOIN LATERAL (
  SELECT v.status FROM clo_version v
  WHERE v.clo_id = m1.clo_id
    AND v.effective_from_seq <= u.seq AND v.revision_no <= u.asof
  ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1
) cv ON cv.status = 'active'
-- 4. CLO → PLO through this program's own mapping, confirmed
JOIN clo_plo_mapping m2 ON m2.clo_id = m1.clo_id AND m2.plo_id = :plo_id
JOIN LATERAL (
  SELECT v.active, v.confirmation FROM clo_plo_mapping_version v
  WHERE v.mapping_id = m2.id
    AND v.effective_from_seq <= u.seq AND v.revision_no <= u.asof
  ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1
) m2v ON m2v.active AND m2v.confirmation = 'confirmed'
JOIN LATERAL (
  SELECT v.status FROM plo_version v
  WHERE v.plo_id = :plo_id
    AND v.effective_from_seq <= u.seq AND v.revision_no <= u.asof
  ORDER BY v.effective_from_seq DESC, v.version_no DESC LIMIT 1
) pv ON pv.status = 'active';
```

**Why it cannot double count.** The query returns evidence-version identifiers, and `DISTINCT` collapses every path that reaches the same version.

- **AC-22.1:** dataset Q1 mapped to CLO 1 and CLO 2, both mapped to PLO 1, produces two join rows with the same `ev.id`, so one identifier is returned. PLO 1 = (80 + 60)/40 = 3.50.
- **AC-18.4:** an item mapped to two CLOs of the same PLO is counted once.
- **Shared courses (AC-22.2):** CS and Mathematics run the same query with their own `:program_id`, so each reaches the same evidence through its own `program_course` and `clo_plo_mapping` rows. The evidence is stored once.

### 8.2 Aggregation

The engine receives exact values and computes in Python `Fraction`s (ADR-004, ADR-005):

```sql
SELECT ev.id, ev.max_score, ev.min_score, f.raw_score, f.obs_count
FROM evidence_version ev
JOIN score_frequency f ON f.evidence_version_id = ev.id
WHERE ev.id IN (/* the identifiers from §8.1 */);
```

SQL is not used for the arithmetic: `DECIMAL` division rounds, and normalization must stay exact (AC-21.4). `attain(E)` (architecture §10.1) builds the pooled distribution from these rows, so its mean equals the official attainment by construction (BR-R10).

### 8.3 Variants of the Same Query

| Result | Change to §8.1 |
|---|---|
| **Preliminary** (previews, AC-20.1, AC-22.3) | `unit_ctx` takes each unit's current cycle in any status, with `asof` = the current revision; held units still excluded |
| **Section CLO** (AC-21.2) | One unit; stop at step 3 with `m1.clo_id = :clo_id`; no curriculum step |
| **Course CLO** (AC-21.3) | All units of the course in the period; stop at step 3 with `m1.clo_id = :clo_id` |
| **Accreditation outcome** (AC-09.4) | Step 4 ranges over the program's PLOs (`m2.plo_id` in the program), then joins `plo_outcome_mapping` and its version in effect for `:outcome_id` |
| **Contribution analysis** (AC-25.1) | Return `ev.id` with `i.id`, `u.course_id` and `m1.clo_id`. Instrument and course shares group the **distinct** versions; CLO coverage may overlap (MR-42) |
| **Reproduction of a snapshot** (AC-28.2) | No resolution: the engine runs on the manifest's version identifiers and copied values, and must match `report_model` exactly |

### 8.4 Indexes Used

| Step | Index |
|---|---|
| Units of a period | `period_term` PK; `reporting_unit` (`term_id`, `course_id`) |
| Latest finalized cycle | `unit_assessment` (`reporting_unit_id`, `status`, `cycle_no` DESC) |
| Version in effect (every `LATERAL`) | (`identity_id`, `effective_from_seq` DESC, `version_no` DESC) or (`identity_id`, `version_no`) |
| Curriculum | `program_course` UNIQUE (`course_id`, `program_id`) |
| Evidence path | `instrument` (`reporting_unit_id`, …); `component` (`instrument_id`, …); `evidence_dataset` (`component_id`, …) |
| Mappings | `component_clo_mapping` (`component_id`, `clo_id`); `clo_plo_mapping` (`clo_id`, `plo_id`) |
| Frequencies | `score_frequency` PK (`evidence_version_id`, `raw_score`) |

At pilot scale (architecture §10.2: about 240,000 frequency rows over ten years), each `LATERAL` reads a few index entries, and resolution returns a few hundred identifiers. The Phase 8 load test checks the §15 targets with `EXPLAIN ANALYZE` on synthetic data.

## 9. Dynamic, Persisted or Cached Results

The schema follows architecture §10.3 exactly:

- **no result tables** for preliminary or section results: they are calculated on demand from the version tables;
- **program report snapshots** are the only persisted results;
- **no cache table** in the MVP. If the Phase 8 load test needs one, it is keyed by the manifest of version identifiers, so it can never be stale.

Finalized section and course results are reproducible on demand, because the revision clock fixes their inputs (ADR-013).

## 10. How the Schema Supports the Required Capabilities (spec §7)

| Capability | How |
|---|---|
| **Shared courses** | One `course` row, its CLOs, sections and evidence, included in several programs by `program_course`. Each program reaches the evidence through its own mappings (§8.1). One workflow per reporting unit (AC-27.5). |
| **Program-specific CLO→PLO mappings** | `clo_plo_mapping` belongs to the PLO's program by composite key. A revision of a shared CLO flags other programs' mappings `needs_confirmation`, and they stop contributing in later terms (AC-08.2). |
| **Anonymous evidence** | No student entity or identifier; evidence is per component and reporting unit; rows are (raw score, count) sets. Eligibility below 5 cannot be stored (CHECK). |
| **Score distributions** | `score_frequency` holds exact raw scores; normalized distributions are derived (ADR-004), so pooled distributions exist at every level (AC-26.2). |
| **Deduplication** | Provenance identity keys; the fingerprint check; one current version per dataset; `DISTINCT` over evidence-version identifiers (§7.1, §8.1). |
| **Historical reproducibility** | Append-only versions; the revision clock; snapshots with manifests that copy values (§6, §5.10). |
| **The ten distinctions in spec §7** | Instruments (`instrument`), components (`component`), datasets (`evidence_dataset`), score frequencies (`score_frequency`), evidence versions (`evidence_version`), component→CLO mappings (`component_clo_mapping`), CLO→PLO mappings (`clo_plo_mapping`), PLO→outcome mappings (`plo_outcome_mapping`), methodology versions (`methodology_version`), finalized results and reports (`unit_assessment` finalization and `program_report_snapshot`) are each separate tables. |

## 11. Privacy Verification in the Schema

- **AC-04.3 and AC-06.4 by inspection, automated.** A schema test reads `information_schema` and compares every table and column with a reviewed catalogue kept in the repository. A new column without a catalogue entry fails the build, as the payload fingerprint marking does (architecture §9). The catalogue states for each column whether it can hold evidence values (and is therefore purged) or free text (and is therefore covered by the student-information warning).
- **DB-07 by test.** The AC-16.5 and AC-13.12 tests search every table, including `audit_event`, for the seeded values after a purge or a withheld import.
- **Free text** (`finding.body`, `assessment_event.comment`, reasons, labels) can contain whatever a user types. The forms warn against student information (AC-32.4) and against quoting statistics. The catalogue assigns every free-text column a class from §7.3, and the purge treats each class as stated there.

## 12. Database Accounts and Server Configuration

### 12.1 Accounts

| Account | Used by | Privileges |
|---|---|---|
| `app` | The Flask application | `SELECT`, `INSERT`, `UPDATE`, `DELETE` on application tables; **`SELECT`, `INSERT` only on `audit_event`**; no DDL; no `SUPER` or `SYSTEM_VARIABLES_ADMIN` |
| `migrate` | The one-shot `migrate` container | DDL on the application schema, including `TRIGGER` and `CREATE ROUTINE`; used only during upgrades |
| `backup` | The `backup` container | `SELECT`, `SHOW VIEW`, `TRIGGER`, `LOCK TABLES`; dumps with `--single-transaction --no-tablespaces` |

Passwords are in the root-only environment files (architecture §17.4). No account accepts connections from outside the Compose network.

### 12.2 Server Configuration

| Setting | Value | Reason |
|---|---|---|
| `default_table_encryption`, redo and undo log encryption | `ON` | ADR-012 |
| `disable_log_bin` (`skip-log-bin`) | Binary log **off** | No replication, and point-in-time recovery is not used (backups are nightly dumps). A binary log would keep the before-images of purged rows (BR-R08) and the inserted values of every import. **Approved (D-103)**; architecture §17.3 and ADR-012 amended accordingly. |
| `general_log`, `slow_query_log` | `OFF` | They record statement text, including imported values (AC-13.12) |
| `sql_mode` | `STRICT_ALL_TABLES`, `ONLY_FULL_GROUP_BY`, `NO_ZERO_DATE`, `NO_ZERO_IN_DATE`, `ERROR_FOR_DIVISION_BY_ZERO`, `NO_ENGINE_SUBSTITUTION` | Out-of-range or truncated values are errors, never silent adjustments |
| `time_zone` | `+00:00` | UTC storage |
| `transaction_isolation` | `REPEATABLE-READ` by default; `READ COMMITTED` for revision-clock transactions (§6.3) | |
| `character_set_server`, `collation_server` | `utf8mb4`, `utf8mb4_0900_ai_ci` | |
| `local_infile` | `OFF` | No file loading |

## 13. Migration Plan (Alembic; NFR-ARC-002)

1. **Baseline revision** `0001`: every table, index, foreign key, check constraint and trigger in this document. Triggers are created with `op.execute`.
2. **Reference data revision** `0002`: methodology M-1.0 and the seeded institutional settings (§5.9). The break-glass Administrator is created by a command-line tool at deployment, never by a migration, so no credential is in the repository.
3. **Policy for later migrations:**
   - production migrations are **forward-only**; rollback is the pre-upgrade backup plus the previous image tag (ADR-010);
   - changes to existing columns use expand and contract: add, backfill, switch, then drop in a later release;
   - no migration reads or rewrites evidence values, except a data migration approved for that purpose;
   - every migration is tested in CI against MySQL 8.4 in Docker: upgrade from empty, and upgrade from the previous release's synthetic fixture database.
4. **Schema tests in CI:** the column catalogue (§11); trigger presence (§6.2); `information_schema` checks that no `FLOAT` or `DOUBLE` column exists (DB-06).

## 14. Sizing

| Table | Rows after 10 years (pilot) |
|---|---|
| `reporting_unit` | about 1,200 (60 per term, two terms a year) |
| `instrument`, `component` | about 4,000 and 12,000 (about 10 components per unit, as in architecture §10.2) |
| `evidence_version` | about 15,000, including revisions |
| `score_frequency` | about 240,000 (architecture §10.2) |
| Version tables (curriculum, outcomes, mappings) | tens of thousands |
| `audit_event` | about 1 million |
| `program_report_snapshot` | hundreds; each JSON document is tens to hundreds of kilobytes |

The whole database stays in the low gigabytes, well within the 100 GB disk (architecture §17.4).

## 15. Verification (Phase 8)

| What | How |
|---|---|
| No student entity (AC-04.3, AC-06.4) | Column-catalogue test (§11) |
| Resolution | The §8.1 query against a Python reference implementation of E(o), property-tested with Hypothesis over random synthetic graphs, including multiple paths, shared courses, sessions, revisions and needs-confirmation states |
| AC worked examples | AC-05.2, AC-15.4, AC-16.5, AC-18.5, AC-22.1, AC-24.1 as database fixtures through the full query and engine |
| Immutability | Each trigger refuses its forbidden update and delete; the purge passes while its guard row is present |
| Purge guard failure path (REV-022 DB-003-01) | Force an error midway through the purge and roll back; on the same connection, a protected delete of evidence or a snapshot is refused and `purge_guard` is empty. A guard row inserted by another connection does not enable deletes on this one. After a successful purge, `purge_guard` is empty. |
| Revision clock | Two concurrent transactions, a mapping correction and a finalization, in both orders: the finalized unit never picks up a change committed after it |
| Reproduction (AC-28.2) | Every snapshot recomputes exactly from its manifest |
| Purge (AC-16.5, AC-16.7) | After the purge, and after restore and replay, a search of every table finds no value, N or fingerprint of the unit |
| Free text (REV-020 DB-001-02) | Seed every reason and comment path of §7.3 (status and reopen reasons, return comments, reassignment reasons, findings on the unit, findings the purge flags under D-103 (b) and D-104, audit events) with a distinctive statistic such as `N=4 mean=3.1234`; purge the unit; a search of every table, including `audit_event`, finds no occurrence. An audit insert with both `reporting_unit_id` and `reason` is refused. |
| Same-unit links (REV-020 DB-001-01) | Inserting a version whose dataset, submission or unit disagree, or a submission with another unit's declaration, is refused; after a purge, no version reachable from any of the unit's datasets remains |
| Component classification (REV-020 DB-001-03; REV-021 DB-002-02) | Updating `level` or `component_type` is refused. The replacement transaction, run against the migrated constraints, succeeds and leaves exactly one current component per key; the reverse order fails. A section finalized before it resolves to the old component with its old classification, and preliminary results use only the new one. Retiring a component twice, or inserting a replacement of a current component or of another key, is refused. |
| Instrument identity (REV-020 DB-001-04) | An external instrument without `user_key`, or any instrument with both keys or a blank key, is refused; two imports with the same unit and key, sequential or concurrent, produce one instrument |
| Privileges (AC-34.2) | The `app` account cannot update or delete `audit_event` |
| Performance (§15 of the architecture) | `EXPLAIN ANALYZE` and the load test at 60 sections × 10 years |

## 16. Requirements Addressed

| Area | Requirements |
|---|---|
| Data model and privacy | AC-04.1 – AC-04.4, AC-06.1, AC-06.4 – AC-06.6, AC-13.3, AC-15.1, AC-15.5, AC-16.1 – AC-16.7, AC-17.5, AC-21.6; PRV-001 – PRV-013; BR-R07, BR-R08 |
| Versioning and history | AC-07.1, AC-07.2, AC-08.2 – AC-08.4, AC-09.4, AC-10.1, AC-11.6, AC-27.4, AC-28.1 – AC-28.4; HIS-001 – HIS-003; BR-R06, BR-R14 |
| Evidence, mapping and resolution | AC-11.1 – AC-11.3, AC-12.1 – AC-12.5, AC-18.1 – AC-18.4, AC-21.2, AC-21.3, AC-22.1 – AC-22.4; BR-R01 – BR-R05; NFR-INT-001 – NFR-INT-003; NFR-PRF-002 |
| Settings | AC-07.3, AC-07.5, AC-24.4, AC-25.5; BR-R11 – BR-R13; MR-40, MR-44 |
| Identity, access and audit | AC-01.4, AC-02.3, AC-02.5, AC-02.7, AC-02.9 – AC-02.11, AC-03.5, AC-27.6, AC-34.1 – AC-34.3; NFR-SEC-007 |
| Operations | NFR-ARC-002 (migrations); AC-35.2 (replay tables) |

## 17. Assumptions

| ID | Assumption | To be confirmed |
|---|---|---|
| DA-01 | Raw scores need at most 6 decimal places and 8 integer digits (`DECIMAL(14,6)`). A payload value with more decimal places is rejected with a clear message, never rounded. | With the test-only Canvas files before Phase 7 (D-087) |
| DA-02 | A CRN is unique within a term. | Owner; it only removes one unique index if wrong |
| DA-03 | A Canvas instrument's identity is its assignment ID. Where a file carries only a quiz ID, the adapter asks the instructor to confirm the instrument, which then has a user key (`source = 'external'`: `source` names where the identity key comes from; the file format stays on the submission). | Test-only files (D-087) |
| DA-04 | The workflow record belongs to the reporting unit, so a section group has one workflow, as the glossary defines "Assessment (section)". | Applied; consistent with MR-25 |
| DA-05 | Framework outcome text is descriptive and may be corrected in place with an audit record; a changed outcome set is a new framework version. | — |

## 18. Risks

| Risk | Level | Mitigation |
|---|---|---|
| `LATERAL` version selection is slower than expected at scale | Low | Indexes in §8.4; measured in Phase 8; a manifest-keyed cache is already allowed (architecture §10.3) |
| Serialized versioning writes limit university-wide scale | Low | Negligible at pilot scale; revisit with load data before any wider rollout |
| Triggers add migration complexity and can be bypassed by a compromised application account | Low | They are defense in depth; tests check their presence; privileges protect the audit table |
| A user types student information into free text | Medium | Form warnings (AC-32.4); free text on a purged unit is deleted or cleared (§7.3) |
| A user puts a section statistic into a label (instrument or component name, group label), which survives a purge | Low | Labels usually come from the Canvas file; forms state that labels must not contain statistics. No reliable automatic check exists. |

## 19. Open Questions

| ID | Question | Recommendation |
|---|---|---|
| Q-77 | (a) **Reopened sections.** While a finalized section is reopened for a correction, do official results keep using its last finalized version until it is finalized again, or does the section drop out of official results meanwhile?<br/>(b) **Free text on purged sections.** When the small-population purge removes a section's evidence, should the findings and return comments recorded on that section be deleted with it, since they may quote its statistics? Program-level findings on a reissued snapshot would be relinked to the new snapshot and flagged for their authors to review.<br/>(c) **MySQL binary log.** Turn the binary log off (§12.2), amending architecture §17.3? It would otherwise keep copies of purged evidence. Nothing uses it: there is no replication, and backups are nightly dumps. | **Answered (D-103): all three accepted.** (a) A reopened section's last finalized version stays in official results until it is finalized again (§8.1). (b) The purge deletes findings on the unit and clears its return comments; program-level findings on a reissued snapshot are relinked and flagged `needs_review` (§7.2). (c) The binary log is off (§12.2). |
| Q-78 | **Findings that cover a purged section without being recorded on it.** D-103 (b) deletes findings recorded on the section and flags program findings on a reissued snapshot. Findings at course or CLO level for the section's term, and PLO or program findings on preliminary results for a period that includes the term, can also quote the section's statistics: for a single-section course, the course mean *is* the section mean. When a section is purged, should these findings be (A) kept and flagged `needs_review`, (B) deleted, or (C) left unchanged? | **Answered (D-104): Option A.** They are kept and flagged `needs_review` (§7.2, §7.3). |
| Q-79 | **Retained findings that quote a purged section (REV-021 DB-002-01).** D-103 (b) and D-104 keep some findings when a section's evidence is purged and flag them `needs_review`, but their text can still quote the section's mean or N, which AC-16.5 forbids any table to hold. Options: (A) **clear the text:** keep each flagged finding's record (author, scope, links, dates) and replace its body with a fixed notice asking the author to rewrite it; (B) **an exception to AC-16.5:** keep the text, visible only to its author and Administrators until reviewed, and clear it automatically if not reviewed within a set time; (C) **automatic redaction** of the section's own figures in the text. | **Answered (D-105): Option A.** Flagged findings keep their records; their text is replaced by a fixed notice (§7.2, §7.3). |

## 20. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-11-29 | First draft, for independent review |
| 0.2 | 2026-11-29 | Q-77 answered (D-103): reopened sections keep their last finalized version in official results; the purge deletes findings and clears return comments on the unit, and flags relinked findings (`finding.needs_review`); the binary log is off, amending architecture §17.3 (v1.1) and ADR-012. |
| 0.3 | 2026-12-01 | REV-020 (DB-001), all four findings accepted: same-unit composite keys across dataset, version, submission and declaration (DB-10); free-text classes and purge treatment, value-free audit events for units (§7.3); immutable instrument and component rows with a replacement path for classification changes (DB-11); exactly one non-blank source key and a `NOT NULL` instrument identity. Q-78 added. |
| 0.4 | 2026-12-01 | Q-78 answered (D-104): the purge flags `needs_review` on findings that cover the unit without being recorded on it (§7.2, §7.3). No questions open. |
| 0.5 | 2026-12-01 | REV-021 (DB-002): component replacement reordered so it satisfies its own constraints (retire the old component, then insert the new one pointing back to it; `retired_at`, `replaces_component_id`); the conflict between retained findings and AC-16.5 raised as Q-79. |
| 0.6 | 2026-12-01 | Q-79 answered (D-105): the purge replaces the text of every finding it flags with a fixed notice, keeping the record; the free-text test now covers those findings. No questions open. |
| 0.7 | 2026-12-01 | REV-022 (DB-003): the purge's delete guard is a transaction-scoped row in `purge_guard` instead of the session variable `@purge_id`, so a failed purge cannot leave deletes enabled on a reused connection; dedicated purge connection closed after use; startup cleanup and failure-path test. |
| 1.0 | 2026-12-01 | Approved by the owner (D-106); content unchanged from v0.7. Approved without a further follow-up review of the REV-022 correction. |
| 1.1 | 2026-12-08 | Amended by owner decision D-133 (REV-043 I9-002): `finding.with_sessions`, with a CHECK that it is set exactly for live course and program findings; `as_of_revision_no` defined as the interpreted report's revision (§5.10). Migration 0003. |
| 1.2 | 2026-12-08 | Amended by owner decision D-135 (REV-044 I9-004): `finding.full_detail_only`, with a CHECK that it is set exactly for course and CLO findings (§5.10). Migration 0004. |
