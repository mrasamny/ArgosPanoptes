# Project Status — Academic Program Assessment System

| Field | Value |
|---|---|
| Last updated | 2026-12-28 |
| Current phase | **Phase 8 — Incremental Implementation** (authorized 2026-12-02, D-115). Phase 7 complete (D-114). |
| Phase status | Phase 7 **approved (D-114):** `docs/implementation/IMPLEMENTATION_PLAN.md` v1.0 (the v0.5 content), approved without a further follow-up review of v0.5; all findings accepted (`docs/reviews/REV-025-RESPONSE.md`, `REV-026-RESPONSE.md`, `REV-027-RESPONSE.md`); Q-82 and Q-83 answered (D-112, D-113); no questions open. Phase 6 **approved (D-110):** `docs/workflows/UI_WORKFLOW_DESIGN.md` v1.0 (the v0.4 content) and ADR-014 accepted, approved without a further follow-up review of v0.4; all findings accepted (`docs/reviews/REV-023-RESPONSE.md`, `REV-024-RESPONSE.md`); Q-80 and Q-81 answered (D-108, D-109); no questions open. Phase 5 **approved (D-106):** `docs/database/DATABASE_DESIGN.md` v1.0 (the v0.7 content) and ADR-013 accepted, approved without a further follow-up review of v0.7. REV-020, REV-021 and REV-022 findings accepted (`docs/reviews/REV-020-RESPONSE.md`, `REV-021-RESPONSE.md`, `REV-022-RESPONSE.md`); Q-78 and Q-79 answered (D-104, D-105); no questions open. Q-77 answered (D-103). Architecture amended to v1.1 (binary log off). Phase 4: **approved (D-101).** Architecture v1.0 (`docs/architecture/ARCHITECTURE.md`, the v0.13 content) with ADR-001 – ADR-012 accepted, after REV-015 – REV-019. SRS v1.6. No questions are open. Approved without a further follow-up review of v0.13. |
| Branch | Phase 6 committed on `phase/ui-workflow`, merged into `main` and pushed (D-111). Phase 7 committed on `phase/implementation-plan`, merged into `main` and pushed (D-115). Phase 8 increments on `impl/i-n-…` branches (plan §11.1; D-113). I-0 approved and merged into `main` (D-116). I-1 approved and merged into `main` (D-118). I-2 approved and merged into `main` (D-119). I-3 approved and merged into `main` (D-122). I-4 approved and merged into `main` (D-123). I-5 approved and merged into `main` (D-125). I-6 approved and merged into `main` (D-127). I-7 approved and merged into `main` (D-130). I-8 approved and merged into `main` (D-132). I-9 approved and merged into `main` (D-136). |
| Next checkpoint | I-10 open until the restore drill on DSU staging (D-139): owner provides staging → agent runs and records the drill → Codex follow-up review → owner decision on I-10 and its merge into `main` (branch `impl/i-10-purge-ops`) |

## Phase Overview

Phase numbering follows `CLAUDE.md` (D-054).

| Phase | Name | Status |
|---|---|---|
| P1 | Requirements analysis | **Complete.** Requirements analysis approved (D-075); SRS v1.0 approved (D-080). Merged into `main`. |
| P2 | Assessment methodology design | **Complete.** Methodology v1.0 (M-1.0) approved (D-085); ratified by OIE (D-084, D-085). |
| P3 | External integration feasibility | **Complete.** Feasibility report v1.0 approved (D-091); SRS v1.4 confirmed (D-090). Merged into `main` (`761e3b5`). Layout verification with test-only files before Phase 7 (D-087). |
| P4 | System architecture | **Complete.** Architecture v1.0 and ADR-001 – ADR-012 approved (D-101), after REV-015 – REV-019. Merged into `main` (D-102). |
| P5 | Database design | **Complete.** Database design v1.0 and ADR-013 approved (D-106), after REV-020 – REV-022. Merged into `main` (D-107). |
| P6 | User interface and workflow design | **Complete.** UI design v1.0 and ADR-014 approved (D-110), after REV-023 and REV-024. Merged into `main` (D-111). |
| P7 | Implementation planning | **Complete.** Implementation plan v1.0 approved (D-114), after REV-025 – REV-027. Merged into `main` (D-115). |
| P8 | Incremental implementation | **In progress** (D-115). I-0 (Foundations) **approved and merged** (D-116). I-1 (calculation engine) **approved and merged** (D-118). I-2 (administration and structure) **approved and merged** (D-119). I-3 (curriculum) **approved and merged** (D-122). I-4 (sections) **approved and merged** (D-123). I-5 (anonymous evidence) **approved and merged** (D-125). I-6 (mapping and the section workspace) **approved and merged** (D-127). I-7 (resolution and reports) **approved and merged** (D-130). I-8 (workflow and snapshots) **approved and merged** (D-132). I-9 (findings and export) **approved and merged** (D-136). I-10 (purge protocol and operations) **complete, awaiting review**. |
| P9 | Testing, deployment and documentation | Not started |

## Work Completed

### 2026-12-28 — REV-047 (I-10 follow-up review) addressed (`docs/reviews/REV-047-RESPONSE.md`)

- I10-003 (High) accepted: the restore drill on DSU staging (plan §10.2, AC-35.1 part) is not done. **Owner decision D-139:** I-10 stays open until the owner provides staging and the agent runs and records the drill.
- **Owner decision D-138:** I-10 report §5 items 1, 2 and 8 confirmed.
- No code change.

### 2026-12-28 — REV-046 (I-10 follow-up review) addressed (`docs/reviews/REV-046-RESPONSE.md`)

- I10-001 (High) accepted and corrected: identity matching is keyed by purge intent, so an old intent stays inert when the new section that took its unit's IDs gets a correction of its own; that correction waits for its own receipt and completes.
- No owner decision, schema change or dependency. Backend 475 passed.

### 2026-12-08 — REV-045 (I-10 review) addressed (`docs/reviews/REV-045-RESPONSE.md`)

- I10-001 (Critical) accepted and corrected: a purge intent records its unit's audited creation time, so after a restore it never acts on a new section that takes the old unit's IDs.
- I10-002 (Medium) accepted: the owner deferred Authentik's PostgreSQL backup to I-12, with completion criteria (D-137).

### 2026-12-08 — I-10 Purge protocol and operations (`docs/implementation/I-10-REPORT.md`)

- The correction below 5 students with its dedicated confirmation; the purge ledger (envelope, AES-256-GCM payload, hash chain, `head`, mirror); the guarded purge transaction with snapshot reissue and the free-text treatment (D-103 – D-105); replay and the fail-closed restore gate.
- Staging's keyless checks and signed receipts (`argos-staging`), the `ops` loop, local-only mode, system status (S-25), the banner and tasks.
- The application and backup images (age-encrypted nightly dumps); the `assessment` Compose project with MySQL encryption at rest; the host's forced commands; the restore scripts and the temporary write-only restore key.
- An operations drill (`make drill`, also in CI) rehearses backups, the staging pull over SSH and a restore after host loss with synthetic data and keys.
- Operations reference: `docs/operations/PURGE_AND_BACKUP_OPERATIONS.md`. No migration.
- For the owner: confirm report §5 items 1, 2 and 8; the DSU staging server for the staging restore drill (IA-03, D-097).

### 2026-12-08 — I-9 approved and merged (D-136)

- Codex recommended approval after the follow-up review of REV-044; the owner approved I-9, including its report §5 clarifications. `impl/i-9-findings-export` merged into `main` and pushed.

### 2026-12-08 — REV-044 (I-9 follow-up review) addressed (`docs/reviews/REV-044-RESPONSE.md`)

- **I9-004 (High), accepted:** **owner decision D-135:** a course or CLO finding records, when written, whether its result could be hidden from any viewer without full detail. If so, only full-detail viewers ever see it (database design v1.2; migration 0004).
- **I9-005 (Medium), accepted:** a period with only some of the term's sessions takes no course findings in its packages (D-134).
- **Tests:** backend 433, frontend 76, Chromium end-to-end 15.

### 2026-12-08 — REV-043 (I-9 review) addressed (`docs/reviews/REV-043-RESPONSE.md`)

- **I9-001 (High), accepted:** findings are listed and exported only with results of the basis and scope they were written on, so an official finding never appears beside preliminary results whose visibility differs.
- **I9-002 (High), accepted:** a finding records the revision its report read at, and whether the report included the term's sessions. **Owner decision D-133:** a new `finding.with_sessions` column (database design v1.1; migration 0003).
- **I9-003 (Medium), accepted:** **owner decision D-134:** a finalized package includes only official course and CLO findings written on the same course results it contains.
- **Tests:** backend 431, frontend 75, Chromium end-to-end 15.

### 2026-12-08 — I-9 Findings and export (`docs/implementation/I-9-REPORT.md`)

- **Findings** (US-32): at section-CLO, course, CLO, PLO and program level, each linked to the result it interprets: the snapshot for a finalized report; otherwise the term, basis and revision (AC-32.2). Instructors write on their sections; Directors with manage scope on courses, CLOs, PLOs and the program; others read. A restricted viewer does not see findings on results hidden from them. "Needs review" is shown, listed and tasked, and cleared by rewriting (D-103 – D-105).
- **Export** (US-33; R-06): a ZIP of the Markdown report and five CSV files, from a finalized report or a period's preliminary results, built from the report as the requester receives it. Labels in every file (AC-33.2, AC-31.4); formula neutralization (AC-33.3).
- **Screens:** the Findings button and panel on every result card; "Your findings"; recent findings on Home; the Export dialog.
- **Tests:** backend 428, frontend 75, Chromium end-to-end 15. No migration.
- **For the owner:** confirmation of the report's §5 clarifications, particularly item 2 (findings follow the visibility of their result) and item 6 (negative numbers neutralized as text).

### 2026-12-07 — I-8 approved and merged (D-132)

- Codex recommended approval after the follow-up review of REV-042 and the D-131 change; the owner approved I-8. `impl/i-8-workflow` merged into `main` and pushed.

### 2026-12-07 — D-131: Administrator return in the BR-R15 fallback

- Owner ruling recorded (D-131): an Administrator who may finalize as the fallback may also return the assessment for revision.
- `assessment.return` updated; the workflow state, review queue and fallback wording follow it. Architecture amended to v1.2 (§7 matrix) and the UI design to v1.1 (§6.2 state diagram, §8.3 actions).
- **Tests:** backend 420 (two tests extended), frontend 70. No migration.

### 2026-12-07 — REV-042 (I-8 follow-up review) addressed (`docs/reviews/REV-042-RESPONSE.md`)

- Codex confirmed I8-001 – I8-003 resolved and recommended approval subject to one Low finding.
- **I8-004 (Low), accepted:** a finalized report's list entry and page show the period's name as recorded in its manifest, so renaming the period no longer relabels it.
- **Tests:** backend 420. No migration.

### 2026-12-07 — REV-041 (I-8 review) addressed (`docs/reviews/REV-041-RESPONSE.md`)

- **I8-001 (High), accepted:** reproduction rebuilds its scope from the manifest's recorded terms, so a later period edit cannot break it.
- **I8-002 (High), accepted:** per-viewer suppression (D-129) includes every snapshot of the term the viewer may read, for live and snapshot requests.
- **I8-003 (Medium), accepted:** outcome versions are recorded by outcome. Reports are compared over complete PLO sets, CLO versions and replacement links, and a report combining CLO versions is labelled.
- **Tests:** backend 419. No migration.

### 2026-12-07 — I-8 Workflow and snapshots (`docs/implementation/I-8-REPORT.md`)

- **Workflow:** submit, return, finalize, reopen and reassign, each audited. BR-R15 authority with the Administrator fallback, and refusal for a course pending assignment (AC-06.5).
- **Screens:** the review queue; the workspace's status banner, review panel and history; the task list and Director dashboard on Home.
- **Program report finalization:** immutable snapshots with a manifest of exact values, a reproduction check on finalization and on demand, and the finalized-report list and page. Official reports now read configured values at their revision (AC-24.4).
- **Tests:** backend 416 (13 new), frontend 70 (7 new), end-to-end on Chromium 14 (1 new). No migration.
- **For the owner:** confirmation of the report's §5 clarifications. The clarification on an Administrator returning during the fallback was decided by D-131.

### 2026-12-07 — I-7 approved and merged (D-130)

- Codex recommended approval after the follow-up review of REV-040; the owner approved I-7. `impl/i-7-reports` merged into `main` and pushed.

### 2026-12-07 — REV-040 (I-7 follow-up) addressed (`docs/reviews/REV-040-RESPONSE.md`)

- **I7-005 (High), accepted:** the per-viewer consistency calculation (D-129) now covers every program report the viewer may read, including discontinued programs, so discontinuing a program no longer reveals a course it hides.
- **Tests:** backend 403 (AC-31.1 test extended). No migration.

### 2026-12-06 — REV-039 (I-7 follow-up) addressed (`docs/reviews/REV-039-RESPONSE.md`)

- **I7-004 (High), accepted after an owner decision (D-129):** suppression is consistent per viewer: a course hidden in any report a restricted viewer may read for the scope is hidden in all of them, including its course report, with complements re-checked until stable.
- **Tests:** backend 403. No migration.

### 2026-12-06 — REV-038 (I-7 follow-up) addressed (`docs/reviews/REV-038-RESPONSE.md`)

- **I7-001 (High), completed:** the course report and the program report hide the same CLOs for a restricted viewer, and the diagnostic is withheld whenever exactly one of its CLOs is unknown to the viewer across both. I7-002 and I7-003 were confirmed resolved.
- **Tests:** backend 402. No migration.

### 2026-12-06 — REV-037 (I-7 review) addressed (`docs/reviews/REV-037-RESPONSE.md`)

- **I7-001 (High):** the trace and the diagnostic hide the same CLOs; the diagnostic is withheld when one hidden CLO could be derived from it.
- **I7-002 (High):** the diagnostic and coverage use only evidence that reaches the PLO, as the official result does.
- **I7-003 (High):** official reports read their metadata at the finalization revision, so a later curriculum edit cannot change them.
- **Tests:** backend 401 (3 new); frontend 63; end-to-end 13 on Chromium. No migration.

### 2026-12-06 — I-7 Resolution and reports (`docs/implementation/I-7-REPORT.md`)

- **Delivered:** distinct-evidence resolution across sections, courses and programs (official and preliminary); section, course and program report models from the engine; the visibility filter (BR-R09: full detail, restricted, suppression and complementary suppression, instructor comparisons); the reports area with the filter bar, result cards, four charts with tables, trace, contributions, coverage, shared-course evidence and the limitations statement.
- **Tests:** backend 398 (9 new); frontend 63 (3 new); end-to-end 13 on Chromium (1 new). No migration.
- **D-128:** the owner accepted the derivable-small-course edge case (the PLO total stays visible).

### 2026-12-06 — I-6 approved and merged (D-127)

- The owner approved I-6 after REV-036, without a further follow-up review. The report's clarifications (§5) are accepted with it. `impl/i-6-mapping` merged into `main` and pushed.

### 2026-12-06 — REV-036 (I-6 review) addressed (`docs/reviews/REV-036-RESPONSE.md`)

- **I6-001 (Medium) accepted and corrected:** definition changes are detected across administrations, and each mapping stays flagged until it is kept (audited) or removed.
- **I6-002 (Medium) accepted and corrected:** mappings to CLOs no longer active for the term are shown, flagged and removable.
- **D-126:** the access matrix governs who maps and copies; CLOs belong to the course and no section can add, delete or modify one.
- **Tests:** backend 389; frontend 60; end-to-end 12 on Chromium. No migration.

### 2026-12-06 — I-6 Mapping and the section workspace (`docs/implementation/I-6-REPORT.md`)

- **Delivered:**
  - component→CLO mapping with the exclusive selection mode (BR-R03) and the confirmed mode change;
  - copying mappings within a course and term, with a proposal that reports unmatched and conflicting items;
  - the four-step workspace (Evidence, Mapping, Review, Submit) and the validation checklist;
  - the section preview: single-section CLO resolution and the section result model on the I-1 engine (AC-20.1);
  - a retired component's mappings are now deactivated (closes an I-5 limitation).
- **Tests:** backend 387 (7 new); frontend 59 (6 new); end-to-end 12 on Chromium (1 new). No migration.
- **For the owner:** optional confirmation of report §5 items 1 and 2 (a copy adds without removing; only instructors and Administrators copy, per the access matrix).

### 2026-12-06 — I-5 approved and merged (D-125)

- The owner approved I-5 after REV-035 and Codex's recommendation of approval. The report's clarifications (§5, items 1 – 3 included) are accepted with it. `impl/i-5-evidence` merged into `main` and pushed.

### 2026-12-06 — REV-035 (I-5 review) addressed (`docs/reviews/REV-035-RESPONSE.md`)

- **I5-001 (High) accepted and corrected:** the eligible-student count is checked against every dataset that stays current after the write, including earlier administrations of the same instrument.
- **I5-002 (Medium) decided by the owner (D-124) and implemented:** an explicitly declared separate administration with identical scores is saved as the next administration; without the declaration it is still a duplicate.
- **Tests:** backend 380 (3 new); frontend 53 (1 new); end-to-end 11 on Chromium. No migration and no API change.
- **Next:** Codex follow-up review, then owner approval of I-5 and its merge.

### 2026-12-06 — I-5 Anonymous evidence (`docs/implementation/I-5-REPORT.md`)

- **Delivered:**
  - the anonymous payload schema with server validation (unknown fields refused; distributions for fewer than 5 eligible students, or without a declaration, refused);
  - instruments and components with immutable identity and replacement;
  - the standardized CSV with its template, and manual entry;
  - eligibility declarations, withheld records, preview and commit;
  - fingerprints, duplicates, revisions and new administrations;
  - the Assessments list and the workspace's Evidence step.
- **Privacy:** every server safeguard, and AC-13.12 cases 2 and 3 with captured requests and searches of the database, logs and temporary files. SQL parameters are hidden from exception messages.
- **AC-17.4 completed (D-117):** the R-02 classification and exclusion tally in the browser adapter library, with the R-02 example.
- **Tests:** backend 377 (14 new); frontend 52 (13 new); end-to-end 11 on Chromium (3 new). No migration.
- **For the owner:** optional confirmation of three payload clarifications (report §5, items 1 – 3).

### 2026-12-06 — I-4 approved and merged (D-123)

- The owner approved I-4 after REV-034, without a further follow-up review. `impl/i-4-sections` merged into `main` and pushed.

### 2026-12-06 — REV-034 I-4 review addressed (`docs/reviews/REV-034-RESPONSE.md`)

- **I4-001 (Medium), accepted:** a section's page lists only the mappings that apply at its term (CLO, PLO and mapping active; course in that program's curriculum). Mappings awaiting confirmation are shown as such.
- **Tests:** backend 363; frontend 39. No owner decision needed.

### 2026-12-06 — I-4 Sections (`docs/implementation/I-4-REPORT.md`)

- **Delivered:**
  - sections ("01" kept) with CRN and Canvas ID, and instructor assignment;
  - Director-created instructor accounts with no role and access to their sections only;
  - groups of one course and term;
  - "assessment not required", with a reason;
  - bulk section import, read in the browser and applied per row;
  - the progress view;
  - the CLO and mapping versions each section is bound to.
- **Screens:** S-18 and the section page, with axe on each.
- **Tests:** backend 362 (6 new); frontend 39 (4 new); end-to-end 8 on Chromium. CI run 47672119697 passed, Firefox included.
- **No migration.**

### 2026-12-06 — I-3 approved and merged (D-122)

- The owner approved I-3 after REV-032 and REV-033. `impl/i-3-curriculum` merged into `main` and pushed.

### 2026-12-06 — REV-033 I-3 follow-up addressed (`docs/reviews/REV-033-RESPONSE.md`)

- Codex found REV-032's four findings resolved and recommended approval.
- **I3-FU-001 (Low), accepted:** the I-3 report's §1 row now states the D-121 confirmation rule, and the API description of the CLO change operation matches it. Documentation only.

### 2026-12-06 — REV-032 I-3 review addressed (`docs/reviews/REV-032-RESPONSE.md`)

- **I3-001 and I3-002 (High), accepted, with owner rulings:**
  - D-120: a program-scoped Director maintains CLOs only of courses its unit owns and its curriculum includes;
  - D-121: a CLO revision flags every program's mapping except the responsible program's.
- **I3-003 (High), accepted:** a later scheduled mapping version can no longer hide a needed confirmation, and confirming resolves every flag.
- **I3-004 (Medium), accepted:** expected evidence accepts only CLOs in the curriculum at the term, or at a term of the period.
- **Tests:** backend 356; frontend 35.

### 2026-12-06 — I-3 Curriculum (`docs/implementation/I-3-REPORT.md`)

- **Delivered:**
  - courses with versioned curriculum inclusions and the responsible program (pending assignment, AC-06.6 refusal);
  - PLOs and CLOs with the change dialog (wording, revision, replacement, discontinuation);
  - program, PLO and CLO targets with separate precedence per measure;
  - performance categories by term;
  - ABET-style adoption with 1:1 mappings, and PLO→outcome mappings;
  - CLO→PLO mappings with needs-confirmation after a shared CLO's revision;
  - the curriculum map and gap analysis, and expected evidence;
  - bulk course import read in the browser and applied atomically per row.
- **Screens:** S-14 to S-17, with axe on each.
- **Tests:** backend 352 (13 new curriculum tests); frontend 35 (7 new); end-to-end 7 on Chromium. CI run 47665711051 passed, Firefox included.
- **For the owner:** report §5 items 1 and 2 were later ruled on (D-120, D-121).
- **No migration.**

### 2026-12-05 — I-2 approved and merged (D-119)

- The owner approved I-2 after REV-031, without a further follow-up review. `impl/i-2-administration` merged into `main` and pushed.

### 2026-12-05 — REV-031 I-2 review addressed (`docs/reviews/REV-031-RESPONSE.md`)

- **I2-001 (High), accepted:** the operation that added an outcome to an existing framework version is removed. A changed outcome set is always a new version (DA-05).
- **I2-002 (Medium), accepted:** the Terms screen can edit a term. The sequence can change only while the term is planned, with the version check and conflict guidance (AC-05.4).
- **Tests:** backend 339; frontend 28; end-to-end 6 on Chromium. No owner decision needed.

### 2026-12-05 — I-2 Administration and structure (`docs/implementation/I-2-REPORT.md`)

- **Backend:** user management with role assignments; Administrator TOTP (encrypted secrets, replay refusal, throttling); OIDC sign-in with PKCE, linking and the Administrator MFA claim check; per-user and global sign-in controls; colleges, departments and programs; terms, sessions and periods; frameworks; institution-wide settings as term-effective versions; audit search. No migration.
- **Frontend:** the Admin area (users, user detail, terms, organization, frameworks, settings, audit log), the TOTP step and single sign-on on the sign-in page.
- **Tests:** backend 337 (71 new, including OIDC against a test provider and the I-2 permission matrix); frontend 25; end-to-end 6 on Chromium with axe on every I-2 screen.
- **Clarifications for review** (report §5): `audit` made a shared lower layer; the permission decision moved before request parsing; global sign-in switch and OIDC in the environment; an Administrator TOTP reset; lock-out guards.

### 2026-12-05 — I-1 approved and merged (D-118)

- The owner approved I-1 after REV-030 and the AC-17.4 split (D-117), without a further follow-up review. `impl/i-1-calculation-engine` merged into `main` and pushed.

### 2026-12-05 — Response to REV-030; I-1 revised (`docs/reviews/REV-030-RESPONSE.md`)

- **I1-001 (Medium) accepted:** a mapped CLO whose shared evidence has no valid observations is no longer listed as contributing; it stays in coverage and the diagnostic as not assessed. New regression test.
- Tests: 113 engine, 267 backend, all passing; lint clean. No owner decision needed.
- The review file, first saved as `REV-030-I-0.md`, was renamed by the owner to `REV-030-I-1.md` (2026-12-06); its content is unchanged.

### 2026-12-03 — I-1 Calculation engine (`docs/implementation/I-1-REPORT.md`)

- **Engine:** the pure `argos.engine` package (standard library only; the import-purity contract holds). It covers:
  - normalization with cap and floor;
  - exact pooling of distinct evidence;
  - statistics (type-7 quantiles, population SD);
  - targets, performance categories and the diagnostic;
  - contribution analysis, warnings and the dichotomous share;
  - result states, half-up display, and the configured values each result records.
- **Tests:** 112 engine tests:
  - all twelve methodology worked examples, with hand-derived fractions;
  - the I-1 SRS criteria;
  - statistics against reference implementations;
  - the ten calculation properties in Hypothesis.

  The full backend suite passes, 266 tests. A mutation check of ten deliberate faults found one gap, which is now closed.
- **AC-17.4 split confirmed (D-117, 2026-12-05):** the engine part is accepted with I-1; the R-02 classification and exclusion tally are tested and accepted at I-5 with the browser adapters (architecture §8.1).
- The owner reset the local development database (REV-029).

### 2026-12-02 — I-0 approved and merged (D-116)

- The owner approved I-0 after REV-028 and REV-029. `impl/i-0-foundations` merged into `main` and pushed.

### 2026-12-02 — Response to REV-029 (I-0 follow-up; `docs/reviews/REV-029-RESPONSE.md`)

- I0-004 accepted:
  - version primary keys are now protected by their immutability triggers;
  - tests attempt a key change on unreferenced rows.
- Backend: 154 tests pass.
- The owner's local development database needs `make db-reset`.

### 2026-12-02 — Response to REV-028 (I-0 review; `docs/reviews/REV-028-RESPONSE.md`)

- All three findings accepted and corrected; no owner decision needed.
  - **I0-001 (High):** sign-out is shown only when the server confirms it.
  - **I0-002 (Medium):** the browser shows the server's idle deadline, which moves only after a confirmed renewal.
  - **I0-003 (Medium):** behaviour tests for all 50 triggers.
- Two related defects fixed:
  - session times were read as local time;
  - a stale cached session could follow an ended one.
- Tests: 133 backend, 16 component and 5 end-to-end on Chromium pass.

### 2026-12-02 — I-0 Foundations (`docs/implementation/I-0-REPORT.md`)

- **Database:** development stack with MySQL 8.4, plus migrations `0001` (all 59 tables and 50 triggers of database design v1.0) and `0002` (M-1.0 and the institutional settings). Schema, trigger, privilege, purge-guard and revision-clock tests.
- **Backend:** local sign-in, sessions and CSRF protection (AC-02.1 – AC-02.3, AC-02.8); a deny-by-default `authorize()` with a startup and test check (AC-03.4); the audit writer (AC-34.2); the revision clock; the break-glass tool; the generated OpenAPI 3.1 document.
- **Frontend:** React shell with design tokens, React Aria components, the generated API client, and the idle warning and absolute-limit banner.
- **Tests:** 80 backend, 7 component and 5 end-to-end on Chromium with axe-core pass. CI on GitHub Actions: backend and frontend jobs pass; the end-to-end job was fixed after Firefox tabs crashed under the axe scan (axe now runs on Chromium).
- **Traceability:** `TRACEABILITY_MATRIX.md` §5 (requirement to test) started.

### 2026-12-02 — Phase 7 committed; Phase 8 authorized (D-115)

- Phase 7 committed, merged into `main` and pushed. Phase 8 begins with I-0; D-113 now applies.

### 2026-12-02 — Phase 7 approved (D-114)

- The owner approved the implementation plan; v1.0 is the v0.5 content. Recorded in the decision log.
- Committing Phase 7 and beginning Phase 8 await authorization. D-113 (branch commits without asking) takes effect only in Phase 8.

### 2026-12-02 — Response to implementation plan review REV-027 (plan v0.5)

- PLAN-004 accepted (`docs/reviews/REV-027-RESPONSE.md`); no owner decision needed.
- **MFA (AC-02.12):** I-2 accepts the application's claim check, tested against a test provider. The provider demonstration is completed at I-12 on staging, with the operator guide's settings, and repeated on production at go-live.
- **Same check on other demonstration criteria:** AC-35.1, the owner's documented restore, is also completed at I-12; I-10 keeps the restore scripts and a timed drill.

### 2026-12-01 — Response to implementation plan review REV-026 (plan v0.4)

- PLAN-003 accepted (`docs/reviews/REV-026-RESPONSE.md`); no owner decision needed. AC-15.4's PLO result and report message are accepted at I-7; I-5 keeps the withheld record and the retention of the other sections.
- **Sweep of every gate:** 31 further criteria needed work from a later increment. Each is now accepted only where it is completed; earlier gates accept only a stated part (§10.2 rule, new §10.2b).
- Definition of done gains audit tests per increment; I-5's backup search uses a test-harness dump and is repeated at I-10 against the backup container.

### 2026-12-01 — Response to implementation plan review REV-025 (plan v0.3)

- Both findings accepted (`docs/reviews/REV-025-RESPONSE.md`); no owner decision needed.
- **Privacy gates:** I-5 accepts the anonymous-input cases and the shared server safeguards; each Canvas adapter must pass its student-row privacy cases at I-11 before it is approved or enabled.
- **Preview:** I-6 builds the single-section preview on the calculation engine, so the instructor path is complete at its own review.

### 2026-12-01 — Q-82 and Q-83 answered (D-112, D-113; implementation plan v0.2)

- Canvas formats are confirmed with test-only files before each adapter is built in I-11; any still unconfirmed when the rest of the MVP is complete moves to v1.1 (D-087 timing amended).
- During Phase 8 the development agent may commit to and push its own increment branches; merges into `main` still need the owner's approval of each increment. CI runs on GitHub Actions with synthetic data only.

### 2026-12-01 — Canvas test files checklist

- `docs/integration/CANVAS_TEST_FILES_CHECKLIST.md`: how to set up a test course with made-up students, which seven exports to take, how to deliver them unmodified with a README, and where to put them (outside the repository). For the owner and DSU IT (D-087, Q-82).

### 2026-12-01 — Phase 7 implementation plan draft (v0.1)

- `docs/implementation/IMPLEMENTATION_PLAN.md` v0.1: final MVP scope mapped to the spec's 16 items; 13 increments (I-0 – I-12) with dependencies, priorities and sizes; testing requirements covering the spec's Phase 8 list and the ten calculation properties; deployment requirements and go-live checklist; institutional dependencies; technical risks; acceptance criteria per increment (every SRS acceptance criterion assigned) and for the MVP; how increments are reviewed and approved.
- **Inconsistency reported:** the test-only Canvas files required by D-087 before Phase 7 have not been supplied (**Q-82**).
- **Q-83:** standing commit authorization for increment branches, and CI on GitHub Actions.

### 2026-12-01 — Phase 6 approved (D-110)

- The owner approved the user interface and workflow design: `UI_WORKFLOW_DESIGN.md` v1.0 (the v0.4 content), with ADR-014 now accepted.
- Approved without a further Codex follow-up review of the REV-024 correction (contribution-analysis visibility).
- The owner then authorized committing, merging and pushing the Phase 6 work, and Phase 7 (D-111).

### 2026-12-01 — Response to UI follow-up review REV-024 (UI design v0.4)

- The one finding accepted (`docs/reviews/REV-024-RESPONSE.md`); no owner decision needed.
- **Contribution analysis:** instrument names, modes, item counts and shares are shown only for courses where the viewer has full detail; other courses appear as one course line, in the screens, the API and exports alike.

### 2026-12-01 — Response to UI review REV-023 (UI design v0.3)

- All three findings accepted (`docs/reviews/REV-023-RESPONSE.md`); no owner decision needed.
- **Report trace:** restricted viewers stop at course × term; section and instrument detail is absent from both the screen and the API response.
- **Correction messages:** driven by the server's correction state, with separate wording for the staging-pull and local-only backup modes.
- **Instructor accounts:** Directors create and assign them from Sections, through a reduced form.
- **Accessibility wording:** a conformance statement names the 12-hour timeout exception (D-109).

### 2026-12-01 — Q-80 and Q-81 answered (D-108, D-109; UI design v0.2)

- The interface says "PLO" (with "also called SLO at DSU" in its help text). The application is named **Argos**; the browser title is **Argos Program Assessment**.
- The 12-hour absolute session timeout is kept, with a 15-minute warning, as a documented WCAG 2.2.1 exception.

### 2026-12-01 — Phase 6 user interface and workflow design draft (v0.1)

- `docs/workflows/UI_WORKFLOW_DESIGN.md` v0.1: navigation and screen inventory (25 screens); dashboards for every role; wireframes for each area listed in spec §7 Phase 5; workflow state and sequence diagrams.
- **Instructor path:** one four-step workspace per section (evidence, mapping, review, submit), about 10 interactions for a typical section, one-action mapping copy for further sections, autosave.
- **Results:** one result card for every outcome result; explicit preliminary/official labels; result states; contribution analysis; traceability; suppression labels; all numbers formatted on the server.
- **Accessibility:** WCAG 2.2 AA criteria mapped to design decisions; session-timeout warnings; tablet support.
- **ADR-014 (proposed):** React Aria Components, CSS Modules with tokens, in-house SVG charts with paired data tables, React Router, TanStack Query.
- **Q-80** (PLO or SLO; application name) and **Q-81** (12-hour absolute timeout versus WCAG 2.2.1).

### 2026-12-01 — Phase 5 approved (D-106)

- The owner approved the database design: `DATABASE_DESIGN.md` v1.0 (the v0.7 content), with ADR-013 now accepted.
- Approved without a further Codex follow-up review of the REV-022 correction (transaction-scoped purge guard).
- The owner then authorized committing, merging and pushing the Phase 5 work, and Phase 6 (D-107).

### 2026-12-01 — Response to database follow-up review REV-022 (database design v0.7)

- The one DB-003 finding accepted (`docs/reviews/REV-022-RESPONSE.md`); no owner decision needed.
- **Purge delete guard (Medium).** The guard that lets the purge delete protected rows was a session variable, which survives a rollback, so a failed purge could leave deletes enabled on a reused connection. It is now a row inserted inside the purge transaction, removed by any rollback; the purge's connection is closed after use, and stray rows are cleared at startup.

### 2026-12-01 — Q-79 answered (D-105; database design v0.6)

- When the purge flags a finding for review (D-103 (b), D-104), it also replaces the finding's text with a fixed notice asking the author to rewrite it; the finding's record is kept. AC-16.5 is now met for findings.

### 2026-12-01 — Response to database follow-up review REV-021 (database design v0.5)

- Both DB-002 findings accepted (`docs/reviews/REV-021-RESPONSE.md`).
- **Component replacement (Medium).** The v0.3 procedure could not satisfy its own constraints. The old component is now retired first, then the new one is inserted pointing back to it.
- **Retained findings (High).** Findings kept and flagged under D-103 (b) and D-104 can still quote a purged section's mean or N, which AC-16.5 forbids. Raised as **Q-79**; recommendation: clear their text, keeping the finding records.

### 2026-12-01 — Q-78 answered (D-104; database design v0.4)

- When a section's evidence is purged, findings that cover it without being recorded on it (course, CLO, and preliminary PLO or program findings for its term or a period including it) are kept and flagged `needs_review` for their authors.

### 2026-12-01 — Response to database review REV-020 (database design v0.3)

- All four DB-001 findings accepted (`docs/reviews/REV-020-RESPONSE.md`).
- **Same-unit links (High).** Composite foreign keys now tie each evidence version to a dataset and submission of the same reporting unit and instrument, and each submission to its own unit's eligibility declaration. The purge by reporting unit is therefore complete (DB-10).
- **Free text and the purge (High).** Every free-text column has a class and a purge treatment (§7.3). Status and reopening reasons are cleared with the return comments; audit events about a unit carry no free text, and free text is never copied into audit values. Labels remain a documented Low residual risk.
- **Component classification (Medium).** Instrument and component rows are immutable; a classification change creates a replacement component, so earlier finalized sections keep their classification (DB-11).
- **Instrument identity (Medium).** Exactly one non-blank source key, and a `NOT NULL` identity key.
- **Q-78:** findings that cover a purged section without being recorded on it.

### 2026-11-29 — Q-77 answered (D-103; database design v0.2; architecture v1.1)

- A reopened section keeps its last finalized version in official results until finalized again.
- The purge also deletes findings on the purged section and clears its return comments; program-level findings on a reissued snapshot are relinked and flagged for review (`finding.needs_review`).
- The MySQL binary log is off; architecture §17.3 (v1.1) and ADR-012 amended.

### 2026-11-29 — Phase 5 database design draft (v0.1)

- `docs/database/DATABASE_DESIGN.md` v0.1: entity-relationship diagrams; about 50 tables with keys, cardinalities, unique constraints, check constraints and indexes; no student entity.
- **Versioning:** identity and append-only version tables; a global revision clock binds finalized sections to the versions in effect (new ADR-013).
- **Integrity in the schema:** components can map only to CLOs of their own course (composite keys); eligibility counts below 5 cannot be stored; triggers protect immutable columns; the audit table is insert-only.
- **Distinct-evidence resolution** in SQL, with variants for preliminary, CLO, course, accreditation and contribution results, and the indexes they use.
- **Privacy:** purgeable values never copied outside their tables; fingerprints purged with the evidence; exact values in JSON stored as strings; binary, general and slow query logs off (proposed).
- Migration plan, database accounts, server configuration, sizing and a Phase 8 verification plan.
- **Q-77:** reopened sections in official results; free text on purged sections; turning off the MySQL binary log.

### 2026-11-29 — Phase 4 approved (D-101)

- The owner approved the architecture: `ARCHITECTURE.md` v1.0 (the v0.13 content) and ADR-001 – ADR-012, now accepted.
- Approved without a further Codex follow-up review of the REV-019 corrections (ledger record envelope, temporary restore key, ledger key).
- The owner then authorized committing, merging and pushing the Phase 4 work, and Phase 5 (D-102).

### 2026-11-29 — Response to architecture follow-up review REV-019 (architecture v0.13)

- Both ARCH-005 findings accepted (`docs/reviews/REV-019-RESPONSE.md`); no owner decision needed.
- **Ledger record format.** Each record now has a plaintext envelope (sequence number, type, purge ID, hash of the previous file) around an encrypted payload, so staging can check the chain without any key. Its receipt claims only that check; production checks the payloads at startup and restore.
- **Ledger key corrected** (ADR-012): a symmetric host key, also in the offline recovery kit, so production can read its own ledger at restart.
- **Restore access.** The restore after production loss uses a temporary key made per restore: write-only to one inbox, limited to staging's address, expiring after 7 days and removed afterwards.

### 2026-11-29 — Q-76 answered (D-100; architecture v0.12; SRS v1.6)

- **Staging pulls backups.** The staging server connects out to production over SSH, pulls the purge ledger about every 15 minutes and the encrypted nightly dumps after a successful ledger pull, and writes back a signed receipt.
- **Corrections** are acknowledged once staging's receipt covers their purge record (normally within 15 minutes).
- **Restores after production loss** run from staging, which pushes the dump and the ledger with a freshly signed `head`; an older copy cannot open the system.
- **NFR-ARC-005 is met** once the pull works. If it is not working at go-live, the owner's exception applies until it is (SRS v1.6, AC-35.1).
- **D-095 amended** (staging holds encrypted production backups only as ciphertext); **OneDrive superseded** (D-096 (a), D-097 (a)). Q-75 superseded.

### 2026-11-29 — Response to architecture follow-up review REV-018 (architecture v0.11)

- All four ARCH-004 findings accepted (`docs/reviews/REV-018-RESPONSE.md`).
- **Recovery objective (High).** v0.10 wrongly said an off-server destination within 4 months of go-live meets NFR-ARC-005. A host lost before then has no recovery point. Corrected in §17.4, §20 and ADR-010; **Q-75** asks the owner for an exception or an off-server copy from go-live.
- **Stale manual ledger (High).** The `--ledger-dir` restore is withdrawn: a downloaded folder cannot prove it is current. The restore gate requires the server to read the off-server `head` itself, and otherwise stays closed.
- **Manual backup copy (Medium).** The stray instruction allowing hand-copied backups is removed; backups stay on the host.
- **Single-volume loss (Medium).** A ledger mirror on the local backup volume, written and verified before acknowledgment, lets intact backups be restored safely if only the ledger volume fails.

### 2026-11-29 — Q-74 answered (D-099; architecture v0.10)

- **Backups are deferred** and do not block deployment. The off-server location is to be determined.
- **§9.1 Rule 1** is restated: the purge ledger is at least as durable as every backup.
- **Rule 2:** no database backup leaves the host before the verified ledger does, and database backups are not copied off-server by hand.
- **Until a location is decided,** backups (nightly local encrypted dumps) and the ledger stay on the host, and corrections are acknowledged once stored locally.
- **New High risk:** host loss loses all data until an off-server destination exists. NFR-ARC-005 needs one within 4 months of go-live.

### 2026-11-29 — Response to architecture follow-up review REV-017 (architecture v0.9)

- All three ARCH-003 findings accepted (`docs/reviews/REV-017-RESPONSE.md`).
- **Acknowledgment.** A correction is now acknowledged as recorded only after its purge `intent` is verified off-server by the server itself. Until then it is held locally, shown as not yet recorded, and Administrators are alerted.
- **Manual check withdrawn.** The manual hash path could not prove that a file was on OneDrive.
- **Hash-chained ledger** with a `head` file.
- **Fail-closed restore gate.** No users are admitted after a restore until the complete off-server ledger has been read and replayed, including a `--ledger-dir` restore when rclone is unavailable.
- **Q-74:** rclone as a go-live prerequisite, and a verifiable alternative (SFTP) if DSU blocks it.

### 2026-11-29 — Response to architecture follow-up review REV-016 (architecture v0.8)

- Both ARCH-002 findings accepted (`docs/reviews/REV-016-RESPONSE.md`); no owner decision needed.
- **Purge recovery (§9.1, ADR-009).** A correction is now accepted only after its purge `intent` is stored off-server and verified by content. Until then it is pending, and the unit is on hold.
  - A restore from a pre-correction backup therefore never serves the evidence of an accepted correction, even if the host and its local ledger are lost.
  - Residual risk: a host lost while a correction is still pending. The user was told it was pending, and the restore runbook has it re-entered.
- **Verification by content, not size.**
  - Automatic: `rclone check --download` compares the files byte for byte.
  - Manual fallback: the browser computes the SHA-256 of the file downloaded back from OneDrive, and the server compares it with its own copy.
  - Per-record ledger files are never overwritten.

### 2026-11-29 — Q-73 answered (D-098; architecture v0.7)

- Authentik's PostgreSQL data goes on a LUKS-encrypted volume, unlocked at boot with a key file.
- Authentik is hosted at `https://pemacs.app/auth`, on the application's hostname (`https://pemacs.app/`). The proposed separate subdomain was not adopted, so the shared-origin risk is explicitly accepted. A staging test records the actual trust boundary before go-live and after Authentik upgrades.
- Staging uses `staging.pemacs.app`.

### 2026-11-29 — Response to architecture review REV-015 (architecture v0.6)

- All six ARCH-001 findings accepted (`docs/reviews/REV-015-RESPONSE.md`).
- **Fingerprint:** covers the entire payload, including rubric minima and eligibility. Changes are classified by field group (§9).
- **Purge protocol:**
  - an `intent` record first;
  - immediate quarantine;
  - a hash-verified OneDrive mirror;
  - idempotent roll-forward replay before users are accepted;
  - an Administrator-confirmed manual fallback (§9.1, ADR-009).
- **Versioning:** only descriptive fields are edited in place; result-affecting fields always create a new version; snapshot manifests copy the values themselves (§10.4, §14, ADR-006).
- **Shared origin:** the risk is restated correctly. A separate `auth.<domain>` subdomain is proposed (§17.2).
- **Authentik's database:** a LUKS volume is proposed (§17.3, ADR-012).
- **Baseline:** the header is updated.
- **Q-73** asks the owner to decide the LUKS volume and the subdomain.

### 2026-11-29 — Q-72 answered (D-097; architecture v0.5)

- **Backups** go to the owner's DSU Microsoft 365 OneDrive.
  - The rclone token can reach the owner's whole OneDrive. This is mitigated by a dedicated folder and, where DSU's tenant allows, a narrower app-folder scope; otherwise it is accepted as a risk.
  - Whether DSU's tenant allows rclone is checked during staging setup. The fallback is a scheduled manual copy of the encrypted files.
- **Staging certificate:** the owner's wildcard certificate on `staging.<domain>`, with an internal DNS entry, because DSU IT will not issue a test certificate. A wildcard certificate is obtained first if the current one is not.
- No questions are open.

### 2026-11-29 — Q-71 answered (D-096; architecture v0.4)

- Backups and the ledger mirror go to OneDrive through rclone, encrypted before upload. Key option A gives unattended restarts. Authentik runs on the same hostname under `/auth/`, with shared-origin mitigations (`__Host-` cookie, strict CSP).
- Q-72 restates the staging-certificate question in plain terms and asks which OneDrive account to use.

### 2026-11-29 — Environments (D-095; architecture v0.3)

- Development and initial testing on the owner's laptop, without TLS (`localhost` only); an internal-only staging server. Both use synthetic data only. New §17.2a; staging certificate options revised; multi-architecture images.

### 2026-11-29 — Owner answers to Q-69 and Q-70 applied (architecture v0.2, SRS v1.5)

- **Q-70 accepted (D-093):** browser-side sanitization (ADR-003), TypeScript, Docker Compose and the session timeouts. AC-13.11 and AC-13.12 were reworded (SRS v1.5); the matrix was regenerated with no gaps. D-041 is resolved.
- **Q-69 answered (D-094):** §17 was rewritten for:
  - RHEL with Docker Engine (SELinux enforcing);
  - three Compose projects: nginx with the owner's certificate, the application (with MySQL and backup containers), and Authentik with its own PostgreSQL;
  - OIDC routed through nginx with TLS verified;
  - a staging-certificate recommendation better than self-signed;
  - recommended sizing.
- **New ADR-012:** InnoDB encryption at rest with a separate keyring volume, field-level encryption of secrets, and backups encrypted to an offline key, because the tenancy has no disk encryption.
- **Q-71 opened:** off-server backup storage, key placement, certificate coverage of a second hostname, and the staging certificate choice.

### 2026-11-29 — Phase 4 started: architecture v0.1 and ADR-001 – ADR-011

- Phase 3 committed, merged into `main` and pushed (`761e3b5`). The owner authorized Phase 4 (D-092); branch `phase/architecture` was created.
- `docs/architecture/ARCHITECTURE.md` v0.1 covers:
  - drivers and the stack;
  - modules with dependency rules;
  - the conceptual domain model (no Student concept);
  - the role and permission matrix;
  - import, sanitization and privacy;
  - evidence identity and deduplication;
  - the calculation and statistics engine;
  - distinct-evidence resolution;
  - dynamic versus persisted results, snapshots and reporting with a single visibility filter;
  - authentication and authorization;
  - versioning, performance targets, the API and deployment.
- `docs/decisions/ADR-001` – `ADR-011`: the significant decisions, with alternatives.
- **Key proposal (ADR-003).** Canvas and standardized files are sanitized in the browser; the server never receives student identifiers and has no file-upload endpoint. AC-13.11 and AC-13.12 rewording is proposed (PD-046).
- **D-078 check.** Authentik's source code shows `amr = ["pwd","mfa"]` after a password and second factor. Authentik's default `acr` is emitted for every login and must never be accepted.
- Database design (ERD, schema, SQL) is left to Phase 5, per D-054.
- New questions Q-69 (server environment) and Q-70 (PD-046).

### 2026-11-28 — Phase 3 approved (D-091); SRS v1.4 confirmed (D-090)

- The owner confirmed Q-68 (D-090) and approved Phase 3 (D-091). `INTEGRATION_FEASIBILITY.md` is v1.0 (the v0.5 content); SRS v1.4 is approved. Phase 4 has not been authorized.

### 2026-11-28 — Response to integration follow-up review REV-014 (feasibility v0.5)

- All INT-002 findings confirmed resolved. INT-003-01 (Low) accepted (`docs/reviews/REV-014-RESPONSE.md`): the report baseline now names SRS v1.4 and D-089, and the duplicate §5.5 table header was removed.
- The reviewer recommends approval, subject to owner confirmation of SRS v1.4. Q-68 asks for that confirmation; the SRS v1.4 header marks it pending.

### 2026-11-28 — Response to integration follow-up review REV-013 (feasibility v0.4, SRS v1.4)

- All three INT-002 findings accepted (`docs/reviews/REV-013-RESPONSE.md`); no owner decision needed.
- The §4 Classic Quiz row no longer allows Gradebook-derived question maxima; maxima come only from a matched definition source.
- New SRS AC-13.14 tests the D-089 attempt-selection rule, including the tied (5, 0)/(0, 5) case. It is traced to IMP-004 and cites MR-08.
- The Appendix A IMP-005 note now uses the D-087/D-089 gate. Matrix v1.4: 186 criteria, no gaps.

### 2026-11-28 — Q-67 accepted (D-089)

- PD-045 approved: the quiz attempt-selection rule and the SRS v1.3 alignment. SRS v1.3 is approved; its pending markers were replaced with D-089. Open questions v0.15: none open.

### 2026-11-28 — Response to integration review REV-012 (feasibility report v0.3, SRS v1.3 proposed)

- All six INT-001 findings accepted (`docs/reviews/REV-012-RESPONSE.md`).
- **New Quizzes pairing** is provisional. Item Analysis omits items ungraded on at least half of submissions, and no join key is documented. Matching is by a stable key only. An unmatched item is excluded and listed, never normalized against an inferred maximum. The QTI export is the fallback.
- **Attempt selection.** Matching an attempt's total to the kept score was wrong. The proposed rule: the instructor states the scoring policy, and question-level import is declined for the whole quiz when the graded attempt is ambiguous (PD-045, Q-67).
- **Rubric CSV** is conditional on Enhanced Rubrics, which is enforced on 2026-12-19 (the earlier 2026-01-29 was wrong). Fallback: the standardized CSV or manual entry.
- **Files without a section column:** one section only with an audited attestation of a single-section shell; otherwise a section group, or rejection.
- **New §5.6:** formats and pairs are identified in Phase 3 and confirmed before Phase 7. Unconfirmed ones are not supported in the MVP.
- **SRS v1.3, proposed and pending owner approval (PD-045):** AC-13.5, AC-13.8, AC-13.9, AS-01, AS-02, Appendix A IMP-004 and the "Files in" row. Matrix v1.3 regenerated: 185 criteria, no gaps.

### 2026-11-28 — Owner answers to Q-63 – Q-66 applied (feasibility report v0.2, SRS v1.2)

- **Q-63 amended (D-086):** for Canvas quiz and rubric imports, the instructor declares each section's eligible-student count in the same submission, under the anonymous-import declaration rules; no Gradebook CSV is needed. PRV-013 (catalogue v0.11) and BR-R07 amended; new AC-13.13; SRS v1.2. Traceability matrix v1.2 regenerated: 185 acceptance criteria, no coverage gaps.
- **Q-64 accepted (D-087):** test-only export files or sandbox access before Phase 7.
- **Q-65, Q-66 (D-088):** Watermark set aside for now. PD-044 not adopted; the general export is unchanged. Feasibility §6 keeps the desk findings as background only.
- PD-043 recorded as amended. Open questions v0.14: none open.

### 2026-11-28 — Phase 3 started: integration feasibility report v0.1

- The owner authorized Phase 3; LTI 1.3 registration is not available. Branch `phase/integration` was created from `main`.
- Desk research against current Instructure and Watermark documentation, with every claim labelled documented, secondary or unverified.
- `docs/integration/INTEGRATION_FEASIBILITY.md` v0.1:
  - the Canvas capability matrix for seven artifact types;
  - the evaluation of the REST API, LTI 1.3 and file exports;
  - the recommended file-based workflow (files per evidence type, sanitization, attempts, status mapping, pairing);
  - the Watermark assessment;
  - effects on approved requirements;
  - a sandbox verification plan.
- Key finding: an LTI 1.3 tool can read only line items it created, so it cannot retrieve instructors' existing Canvas evidence; automated retrieval would need a REST API developer key, which DSU does not permit.
- New questions Q-63 – Q-66; proposals PD-043 and PD-044.

### 2026-11-28 — Methodology approved; Phase 2 complete

- The owner approved the methodology specification as a whole (D-085). `ASSESSMENT_METHODOLOGY.md` is v1.0, defining methodology version M-1.0.
- OIE ratified the rules added in Phase 2: C-08 – C-12, D-077, D-081 and D-082 (D-085). All methodology decisions are now ratified.

### 2026-11-28 — Response to REV-011; owner approval of C-08, C-09, C-12; OIE ratification (methodology v0.6)

- REV-011's single Low finding was accepted: MR-35a now defers to MR-39a for the pooled diagnostic (`docs/reviews/REV-011-RESPONSE.md`). The reviewer recommends approval.
- The owner approved C-08, C-09 and C-12 (D-083).
- OIE ratified the 16 methodology and policy decisions that awaited ratification under D-018 (D-084). Their statuses are updated in the decision log and open questions, and the SRS §7.2 institutional action is marked complete.

### 2026-11-28 — Response to methodology follow-up review REV-010 (methodology v0.5)

- REV-009's findings were confirmed resolved. The one new finding was accepted (`docs/reviews/REV-010-RESPONSE.md`); it needs no owner decision.
- New MR-39a: when a CLO is revised without a comparability designation during a multi-term period, the PLO's official attainment still pools, but its diagnostic and coverage are shown per term, with the pooled values labelled as not available.

### 2026-11-28 — Response to methodology follow-up review REV-009 (methodology v0.4)

- REV-008's five findings were confirmed resolved. Both new findings were accepted (`docs/reviews/REV-009-RESPONSE.md`); neither needs an owner decision.
- MR-35a now covers every configured value, comparison by comparison: when the diagnostic, low-N or warning thresholds change within a multi-term period, those flags are shown per term, with no pooled verdict.
- MR-28: an unmapped instrument with only item-level components has one pooled instrument distribution (STA-004).

### 2026-11-28 — Response to methodology review REV-008 (methodology v0.3)

- All five findings accepted (`docs/reviews/REV-008-RESPONSE.md`); none needs an owner decision.
- Section-group evidence is reported as one labelled unit, never split among member sections (MR-25, MR-41, MR-45).
- New MR-35a: when targets, thresholds or categories change within a multi-term period, attainment is still pooled, but comparisons are shown per term under each term's settings.
- MR-28: an unmapped instrument with several totals shows each separately; none is pooled or chosen.
- Scope corrected: section shares and CLO coverage percentages are post-MVP, matching CAL-022.
- MR-30: type-7 quantiles defined when *h* is an integer, including *N* = 1.

### 2026-11-28 — Owner answers to Q-61 and Q-62 (methodology v0.2)

- **Q-61 amended (D-081):** performance category thresholds are set and updated by each program's Director, not OIE. Updates never change finalized results or findings. Every program starts with the recommended set (Exceeds ≥ 4.00; Meets 3.00 – < 4.00; Approaching 2.00 – < 3.00; Below < 2.00). New rule MR-44. STA-008 stays desirable and post-MVP.
- **Q-62 accepted (D-082):** the dichotomous share (MR-41) and per-section instruments in course reports (MR-45) are added in the MVP. The approved SRS is amended to v1.1 under this decision (AC-25.6, AC-29.6). The traceability matrix is regenerated: 187 MVP requirements, 184 acceptance criteria.
- MR-40 now separates configured values (targets, thresholds, categories) from the methodology version: changing a setting needs no new version and never alters finalized results.

### 2026-11-28 — Phase 2 started: methodology specification v0.1

- The owner authorized Phase 2. Branch `phase/methodology` was created from `main`.
- `docs/methodology/ASSESSMENT_METHODOLOGY.md` v0.1:
  - the default methodology retained (observation-weighted pooling of distinct evidence), stated as rules MR-01 – MR-43 under methodology version M-1.0;
  - the 17 evaluations required by spec §7 Phase 2, including the group-graded per-group option (recommendation: keep per-student counting, D-063) and alternative methodologies;
  - the 12 required worked examples, all computed with exact rational arithmetic;
  - changes from the spec's methodology (C-01 – C-12). C-01 – C-07 are already approved; C-08 – C-12 are new.
- New owner questions: Q-61 (performance category thresholds; recommendation: defer to OIE) and Q-62 (two additional disclosures; recommendation: accept). Proposals PD-041 and PD-042.

### 2026-11-28 — SRS approved; Phase 1 complete

- The owner approved the SRS (D-080). `SRS.md` is v1.0 (the v0.4 content), and `TRACEABILITY_MATRIX.md` v1.0 was regenerated: 187 of 187 MVP requirements covered by 182 acceptance criteria.
- The catalogue is marked approved, with identifiers baselined.
- Phase 1 work committed on `phase/requirements` at the owner's request.
- Note: v0.4 (the REV-007 corrections and D-079) was approved without a further Codex follow-up review.

### 2026-11-28 — Response to follow-up review REV-007 (SRS v0.4)

- All three findings accepted (`docs/reviews/REV-007-RESPONSE.md`). The review file is truncated at the start: its header, summary and the opening of SRS-004-01 are missing, but every finding's correction and verification are present.
- SRS-004-01: Administrator OIDC sign-in now fails closed without an acceptable MFA claim, even when provider MFA is configured. The accepted Q-59 wording allowed another reading, so the change was raised as Q-60 (PD-040); the owner accepted it (D-079).
- SRS-004-02: no one, including an Administrator, can finalize a section of a course pending assignment until a responsible program is assigned (BR-R15, AC-06.5). This withdraws the v0.3 extension of the D-076 fallback.
- SRS-004-03: the matrix's US-06 range was stale because the matrix was generated before a reordering edit. The generator now derives ranges from the story numbering and refuses to run if a story's criteria are out of order or non-contiguous.

### 2026-11-28 — Response to follow-up review REV-006 (SRS v0.3)

- REV-005's six findings were confirmed resolved. All three new findings were accepted and corrected (`docs/reviews/REV-006-RESPONSE.md`). The first copy of the review file was truncated; the owner supplied the complete report.
- SRS-002-01: imports are now processed entirely in memory, with no file-backed staging. Anonymous declarations are made in the same submission. New AC-13.12 tests below-five, interrupted and undeclared uploads for surviving data.
- SRS-002-02: new AC-02.12 verifies Administrator MFA over OIDC by deployment demonstration. The owner accepted Q-59 (D-078): the application also refuses an Administrator's OIDC sign-in unless the token asserts a second factor. R-05 rule 5 is annotated.
- SRS-002-03: course import rows are now atomic (course, curricula and, for Administrators, responsible program). A course without a responsible program is defined as *pending assignment*: only an Administrator can finalize its sections *(changed in v0.4: no one can, until one is assigned)*. The responsible program's curriculum association cannot be ended while it is responsible (AC-06.5, AC-06.6, AC-11.8).
- A substantive recheck of Appendix A found five more partly covered requirements (TRM-001, PRV-011, STA-004, CMP-008, STA-001), now corrected. 182 acceptance criteria.

### 2026-11-28 — Response to SRS review REV-005 (SRS v0.2)

- Six findings evaluated (`docs/reviews/REV-005-RESPONSE.md`): five accepted, one partially accepted (SRS-001-04; global OIDC disablement is not in the approved R-05).
- The import preview no longer shows any data for a section below 5 students, or for an anonymous import before a valid declaration (AC-13.4, AC-14.7).
- Bulk course and section import, per-user login controls and configurable thresholds now have acceptance criteria.
- New SRS Appendix A maps every MVP requirement to specific acceptance criteria. The matrix (v0.2) is generated from it. This exposed 20 further untested or partly tested requirements, which are now covered. 177 acceptance criteria; 187 of 187 MVP requirements covered; 14 with an explicitly stated uncovered part.
- AC-29.2 was corrected to the catalogued MVP filter scope.
- Catalogue v0.10: editorial clarifications to SCT-007 ("instructor assignments", per MIS-05) and USR-013 (per R-05 item 7).
- Proposals PD-037 (shared-course authority) and PD-038 (threshold configuration level) raised as Q-57 and Q-58.
- **Q-57 answered: Option A (D-076).** Each course has one Administrator-assigned responsible program, whose Directors finalize, reopen and see full section detail; an Administrator finalizes when none can act. Applied to BR-R09, BR-R15, AC-06.1, AC-11.8, AC-27.4, AC-27.8, CRS-001, WKF-007 and the glossary.
- **Q-58 accepted (D-077).** The thresholds are institution-wide Administrator settings. AS-09 is confirmed; BR-R12, BR-R13, CAL-020 and CAL-023 cite D-077.

### 2026-11-27 — SRS v0.1 drafted

- `docs/requirements/SRS.md`:
  - introduction, overall description, constraints, assumptions (AS-01 – AS-08) and release scope;
  - 15 consolidated business rules (BR-R01 – BR-R15) citing the approved decisions;
  - **35 user stories (US-01 – US-35) with 150 acceptance criteria**, using the approved synthetic worked examples;
  - NFR verification methods; interfaces; approvals; carried-forward risks.
- `docs/requirements/TRACEABILITY_MATRIX.md`, generated from the catalogue and the SRS: all 230 requirements, with source, decisions, release, stories and verification.
  - All 187 MVP requirements are covered by a story or by the NFR verification table.
  - All AC, D-, Q-, US- and requirement references in the SRS resolve.
- The catalogue remains the authoritative requirement text. Requirement IDs are now baselined.

### 2026-11-27 — Requirements analysis approved

- The owner approved the requirements analysis (D-075).
- The approved spec amendments were applied to `PROJECT_SPECIFICATION.md`:
  - SA-02, the small-population rule, in §4.1;
  - the R-01 component-level and exclusive-selection rule, in §5.10, with the replaced text struck through.
- With the owner's authorization, the work was committed on `phase/requirements`.

### 2026-11-27 — Independent reviewer recommends approval

- The owner reports that the independent reviewer (Codex) has recommended approval of the reviewed requirements analysis after verifying the REV-004 correction. No separate review report was added to `docs/reviews/`.
- Approval itself is the owner's decision (`CLAUDE.md`), and it has not yet been recorded.

### 2026-11-27 — Office of Assessment backup determination

- The Office of Assessment confirmed, via the owner, that backups may hold deleted small-section data until they expire. It is recorded as D-074, and D-070 is now unconditional. This was the last open condition on REV-002-01.

### 2026-11-27 — Response to follow-up review REV-004 (v0.9)

- Finding REV-004-01 (Medium) was accepted and corrected (`docs/reviews/REV-004-RESPONSE.md`). PRV-011 and §13.3.1 still described keeping earlier evidence after a correction below *k*, contrary to D-070.
- PRV-011 now states the purge and snapshot-reissue rule. The superseded §13.3.1 items 1, 2 and 4 and criteria (e) and (f) are struck through, with the D-070 and D-071 rules stated inline. Two further stale D-071 items found during the check were corrected in the same way.
- No decision changed; no owner approval was needed.

### 2026-11-27 — Response to follow-up review REV-003 (v0.7)

- Finding REV-003-01 was accepted (`docs/reviews/REV-003-RESPONSE.md`). The "administrative enrollment count" path for anonymous imports in D-072 is undefined: it has no source or timing, and it does not exclude withdrawn students or the Test Student. It could retain evidence from a section with only 4 eligible students.
- Proposal PD-036 (review §13.3.2 part D) removes the path. Anonymous imports would rely only on the importer's audited declaration of eligible students, with the definition shown on the form. A synthetic example and acceptance criteria are included.
- Owner question Q-56 was added, and the owner accepted it (D-073). The administrative-count path is removed, and PRV-013 is rewritten accordingly.

### 2026-11-27 — Response to follow-up review REV-002 (v0.5)

- All three findings were accepted (`docs/reviews/REV-002-RESPONSE.md`). Each shows that part of the approved small-population rule (D-069) cannot be enforced as written:
  - REV-002-01: a correction that brings a section below 5 students leaves earlier evidence stored;
  - REV-002-02: *k* cannot be raised using only a stored "met *k*" flag;
  - REV-002-03: anonymous frequency and manual imports contain no student count.
- Proposals PD-033 – PD-035 are in review §13.3.2, with synthetic examples and acceptance criteria:
  - purge, with a purge ledger for backups;
  - fix *k* at 5 and store the section's student count;
  - an audited student-count declaration for anonymous imports, failing closed.
- Owner questions Q-53 – Q-55 were added. A new proposed requirement, PRV-013, brings the catalogue to 230 entries (188 M, 18 D, 11 F, 10 X, 3 R).
- The owner then approved all three (Q-53: Option A; Q-54 and Q-55: accepted), recorded as D-070 – D-072. §13.3.2 is approved and supersedes §13.3.1 items 1 (count storage), 2 and 4. D-055 now notes the privacy-purge exception.

### 2026-11-27 — Small-population rule (v0.4)

- The owner's answers to Q-49 – Q-51 are recorded as D-066 – D-068:
  - *k* counts **students per section**: a section with fewer than 5 students retains no evidence, and a section with 5 or more retains all of it, even datasets with fewer than 5 observations;
  - a record of withheld evidence is kept, with no counts or scores;
  - the determination was made by the Office of Assessment.
- Review §13.3.1 was rewritten, with a revised SA-02 and a new worked example: PLO 2 = 206/56 = 3.68, with one section withheld. R-03's display suppression is active again for retained datasets with fewer than 5 observations.
- PRV-012 (withheld-evidence record) moved into the MVP. The catalogue now has 229 entries (187 M, 18 D, 11 F, 10 X, 3 R).
- Follow-up question Q-52 asked the owner to confirm the details that follow from these answers. The owner accepted them as written (D-069), including the spec amendment wording SA-02. SA-02 was later applied to `PROJECT_SPECIFICATION.md` §4.1 (D-075).

### 2026-11-27 — Owner answers to the follow-up questions (v0.3)

- The owner's answers to Q-41 – Q-48 are recorded verbatim and as decisions D-058 – D-065:
  - nonzero-minimum rubrics use min–max normalization (D-058);
  - the exceptional-data precedence R-02 is approved (D-059);
  - the CS pilot's MVP scope R-07 is approved (D-060);
  - about 50 CS sections per term, so CSV bulk section import is in the MVP (D-061);
  - the owner operates and supports the system; RPO 4 months; RTO 1 week; about 20 users and 60 sections per term (D-062);
  - group-graded rubrics count per student, flagged and disclosed (D-063);
  - **privacy determination:** no data is retained when *k* < 5 (D-064);
  - R-01, R-03, R-04, R-05 and R-06 are approved (D-065).
- The privacy determination supersedes the "store all evidence" part of D-019 and withdraws the proposed spec amendment SA-01. The proposed application (PD-032, review §13.3.1) includes a replacement amendment, SA-02, and a revised worked example (PLO 2 = 196/52 = 3.77).
- New follow-up questions Q-49 – Q-51 on applying the determination.
- The catalogue was revised: 229 entries (186 M, 19 D, 11 F, 10 X, 3 R). PRV-011 (non-retention below *k*) and PRV-012 (record of withheld datasets, pending Q-50) were added.
- The glossary was updated; the markers on approved terms were removed.

### 2026-11-27 — Response to independent review REV-001 (IR-P1-002)

All seven findings were accepted and addressed (`docs/reviews/REV-001-RESPONSE.md`). The owner's answers to Q-01 – Q-40 were recorded as D-018 – D-057. Rules R-01 – R-07 and issue METH-15 were proposed, with follow-up questions Q-41 – Q-48.

### 2026-11-24 — Initial requirements review

The initial review, 40 open questions, the preliminary catalogue, the decision log and the glossary (v0.1).

## Deliverables

| Document | Status |
|---|---|
| `docs/requirements/REQUIREMENTS_REVIEW.md` | v0.9. The small-population rule is §13.3.1 as amended by §13.3.2 (parts A – D). |
| `docs/requirements/OPEN_QUESTIONS.md` | v0.22. Q-01 – Q-74 answered; none open. |
| `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` | v0.11, approved (D-075, D-080); PRV-013 amended by D-086. IDs baselined. |
| `docs/DECISION_LOG.md` | D-001 – D-099 recorded; PD-023 simplifications pending (P4/P5) |
| `docs/GLOSSARY.md` | v0.4 |
| `docs/reviews/REV-001-RESPONSE.md` | Development response to REV-001 |
| `docs/reviews/REV-002-RESPONSE.md` | Development response to REV-002, with the owner's decisions (§7) |
| `docs/reviews/REV-003-RESPONSE.md` | Development response to REV-003, with the owner's decision (§7) |
| `docs/reviews/REV-004-RESPONSE.md` | Development response to REV-004 |
| `docs/reviews/REV-005-SRS.md` | Independent review of SRS v0.1 (reviewer's report; not modified) |
| `docs/reviews/REV-005-RESPONSE.md` | Development response to REV-005, with the owner's decisions (§8, §9) |
| `docs/reviews/REV-006-SRC.md` | Follow-up review of SRS v0.2 (reviewer's report; not modified; complete copy supplied by the owner) |
| `docs/reviews/REV-006-RESPONSE.md` | Development response to REV-006 |
| `docs/reviews/REV-007-SRS.md` | Follow-up review of SRS v0.3 (reviewer's report; not modified; truncated at the start) |
| `docs/reviews/REV-007-RESPONSE.md` | New. Development response to REV-007. |
| `docs/requirements/SRS.md` | **v1.5, approved (D-080); amended by D-082, D-086, D-089, D-090 and D-093.** |
| `docs/requirements/TRACEABILITY_MATRIX.md` | v1.5, generated from the catalogue and SRS Appendix A |
| `docs/reviews/REV-008-METHODOLOGY.md` | Independent review of methodology v0.2 (reviewer's report; not modified) |
| `docs/reviews/REV-008-RESPONSE.md` | Development response to REV-008 |
| `docs/reviews/REV-009-METHODOLOGY.md` | Follow-up review of methodology v0.3 (reviewer's report; not modified) |
| `docs/reviews/REV-009-RESPONSE.md` | Development response to REV-009 |
| `docs/reviews/REV-010-METHODOLOGY.md` | Follow-up review of methodology v0.4 (reviewer's report; not modified) |
| `docs/reviews/REV-010-RESPONSE.md` | Development response to REV-010 |
| `docs/reviews/REV-011-METHODOLOGY.md` | Follow-up review of methodology v0.5 (reviewer's report; not modified; recommends approval) |
| `docs/reviews/REV-011-RESPONSE.md` | New. Development response to REV-011. |
| `docs/architecture/ARCHITECTURE.md` | **v0.10 draft.** Q-74 applied (D-099). Revised for REV-017. Revised for REV-016. Revised for REV-015; Q-73 applied (D-098). Q-72 applied (D-097). Q-71 applied (D-096). Environments added (D-095). Q-69 and Q-70 applied. Awaiting independent review and owner approval. |
| `docs/decisions/ADR-001` – `ADR-012` | Architecture decision records: ADR-003 accepted (D-093); the rest proposed |
| `docs/integration/INTEGRATION_FEASIBILITY.md` | **v1.0, approved (D-091).** Reviews REV-012 – REV-014 addressed. |
| `docs/reviews/REV-012-INTEGRATION.md` | Independent review of feasibility v0.2 and SRS v1.2 (reviewer's report; not modified) |
| `docs/reviews/REV-012-RESPONSE.md` | New. Development response to REV-012. |
| `docs/reviews/REV-013-INTEGRATION.md` | Follow-up review of feasibility v0.3 and SRS v1.3 (reviewer's report; not modified) |
| `docs/reviews/REV-013-RESPONSE.md` | New. Development response to REV-013. |
| `docs/reviews/REV-014-INTEGRATION.md` | Follow-up review of feasibility v0.4 and SRS v1.4 (reviewer's report; not modified) |
| `docs/reviews/REV-014-RESPONSE.md` | New. Development response to REV-014. |
| `docs/reviews/REV-015-ARCHITECTURE.md` | Independent review of architecture v0.5 and ADR-001 – ADR-012 (reviewer's report; not modified) |
| `docs/reviews/REV-015-RESPONSE.md` | New. Development response to REV-015. |
| `docs/reviews/REV-016-ARCHITECTURE.md` | Follow-up review of architecture v0.7 (reviewer's report; not modified) |
| `docs/reviews/REV-016-RESPONSE.md` | New. Development response to REV-016. |
| `docs/reviews/REV-017-ARCHITECTURE.md` | Follow-up review of the purge design in v0.8 (reviewer's report; not modified) |
| `docs/reviews/REV-017-RESPONSE.md` | New. Development response to REV-017. |
| `docs/methodology/ASSESSMENT_METHODOLOGY.md` | **v1.0, approved (D-085); ratified by OIE.** |

## Outstanding Items

### Owner decisions

| Question | Topic | Needed before |
|---|---|---|
| — | No questions open. | — |

### Owner actions before staging and production

- Confirm that the TLS certificate is a wildcard (`*.<domain>`), or obtain one (D-097).
- Create an internal DNS entry for `staging.<domain>`.
- Confirm with DSU IT that staging can reach production on SSH (port 22), for the backup pull (D-100; OneDrive superseded).

### Institutional actions (owner to initiate)

- ~~OIE ratification of the methodology and policy decisions (D-018).~~ Completed (D-084, D-085).
- Test-only Canvas export files (fabricated students or the Test Student) or a DSU IT sandbox, before Phase 7 (D-087); LTI 1.3 registration later, if wanted (D-045).
- Academic Affairs: a faculty-evaluation policy check on section-level visibility (D-035).
- Records management: confirmation of retention periods (D-050).

## Risks (Summary)

| Risk | Level | Reference |
|---|---|---|
| Loss of evidence from sections with fewer than 5 students (independent studies, small capstones) may bias PLO results | Medium | CON-01, D-064, §13.3.1 |
| Retained datasets with fewer than 5 observations (for example, 4 of 10 students) are visible to full-detail viewers; R-03 suppresses them for others | Medium | §13.3.1, R-03 |
| An RPO of 4 months can lose up to a term of imports; recovery depends on re-importing source files that may no longer exist | High | D-062, NFR-ARC-005 |
| One person operates and supports the system | Medium | D-062, NFR-OPS-001 |
| Official attainment sensitive to the instrument selection mode (Total versus Items), mitigated only by disclosure | High | METH-01, R-01 |
| Group-graded rubric evidence counted per team member | Medium | METH-15, D-063 |
| If the staging pull is not working at go-live, host loss loses all data until it is (owner's exception, no end date) | High while it lasts | D-100, NFR-ARC-005, AC-35.1 |
| After production is lost, an unavailable staging server keeps the restored system closed, possibly beyond the 1-week RTO | Medium | ARCHITECTURE.md §9.1, §20 |
| Staging and production are both inside DSU; a DSU-wide incident could affect both | Low | D-100 |
| Canvas export layouts are documented but not yet observed; differences found in test files before Phase 7 may change import parsing | Medium | Feasibility §8, D-087 |
| Instructors' declared eligible counts for quiz and rubric imports may be wrong; only the largest-component-N check and the audit trail guard them | Medium | D-086, PRV-013 |
| ~~Methodology decisions awaiting OIE ratification~~ Closed: ratified (D-084) | — | D-018, D-084 |
| Identifiable data leaking through transient processing channels | High | SEC-02, PRV-011 |
| Local password accounts increase the credential-security burden | Medium | R-05 |

## Recommended Next Steps

1. **Owner:** make the DSU staging server available (IA-03), with access for the agent, the wildcard certificate and staging DNS (D-097). I-10 cannot be approved until the staging restore drill is done (D-139).
2. **Development agent:** run the staging restore drill and record it; then **Codex** follow-up review.
3. **Owner, before go-live:** confirm with DSU IT that staging can reach production on SSH (port 22). The monthly retention count is set to 12 (D-140).
4. **Owner:** supply test-only export files before I-11 (D-087, D-112), following `docs/integration/CANVAS_TEST_FILES_CHECKLIST.md`.

## Change History

| Date | Change |
|---|---|
| 2026-11-24 | Initial status document created at the conclusion of the Phase 1 requirements review |
| 2026-11-27 | Updated after applying the owner's answers and responding to REV-001 |
| 2026-11-27 | Updated after applying the owner's answers to Q-41 – Q-48, including the privacy determination |
| 2026-11-27 | Updated after applying the owner's answers to Q-49 – Q-52 |
| 2026-11-27 | Updated after responding to review REV-002 and applying the owner's answers to Q-53 – Q-55 |
| 2026-11-27 | Updated after responding to review REV-003 and applying the owner's answer to Q-56 |
| 2026-11-27 | Updated after responding to review REV-004 |
| 2026-11-27 | Office of Assessment backup determination recorded (D-074) |
| 2026-11-27 | Independent reviewer's approval recommendation recorded |
| 2026-11-27 | Requirements analysis approved (D-075); spec amendments applied; work committed |
| 2026-11-27 | SRS v0.1 and traceability matrix drafted |
| 2026-11-28 | Updated after responding to SRS review REV-005 |
| 2026-11-28 | Owner answer to Q-57 recorded (D-076) |
| 2026-11-28 | Owner answer to Q-58 recorded (D-077) |
| 2026-11-28 | Updated after responding to follow-up review REV-006 (partial: report truncated) |
| 2026-11-28 | Complete REV-006 report addressed (SRS-002-03); owner answer to Q-59 recorded (D-078) |
| 2026-11-28 | Updated after responding to follow-up review REV-007 |
| 2026-11-28 | Owner answer to Q-60 recorded (D-079) |
| 2026-11-28 | SRS approved (D-080); Phase 1 complete; work committed |
| 2026-11-28 | Phase 2 authorized; methodology specification v0.1 drafted |
| 2026-11-28 | Owner answers to Q-61 (amended) and Q-62 recorded (D-081, D-082) |
| 2026-11-28 | Updated after responding to methodology review REV-008 |
| 2026-11-28 | Updated after responding to methodology follow-up review REV-009 |
| 2026-11-28 | Updated after responding to methodology follow-up review REV-010 |
| 2026-11-28 | REV-011 addressed; D-083 and D-084 recorded |
| 2026-11-28 | Methodology approved and Phase 2 additions ratified (D-085); Phase 2 complete |
| 2026-11-28 | Phase 2 committed, merged into `main` and pushed |
| 2026-11-28 | Phase 3 authorized; integration feasibility report v0.1 drafted |
| 2026-11-28 | Owner answers to Q-63 – Q-66 applied (D-086 – D-088); SRS v1.2; feasibility report v0.2 |
| 2026-11-28 | Response to REV-012; feasibility report v0.3; SRS v1.3 proposed (PD-045, Q-67) |
| 2026-11-28 | Q-67 accepted (D-089); SRS v1.3 approved |
| 2026-11-28 | Response to REV-013; feasibility report v0.4; SRS v1.4 |
| 2026-11-28 | Response to REV-014; feasibility report v0.5; Q-68 |
| 2026-11-28 | Q-68 confirmed (D-090); Phase 3 approved (D-091) |
| 2026-11-29 | Phase 3 merged; Phase 4 authorized (D-092); architecture v0.1 and ADR-001 – ADR-011 drafted |
| 2026-11-29 | Q-70 accepted (D-093), SRS v1.5; Q-69 answered (D-094); architecture v0.2; ADR-012; Q-71 |
| 2026-11-29 | Environments recorded (D-095); architecture v0.3 |
| 2026-11-29 | Q-71 answered (D-096); architecture v0.4; Q-72 |
| 2026-11-29 | Q-72 answered (D-097); architecture v0.5; no questions open |
| 2026-11-29 | Response to REV-015; architecture v0.6; Q-73 |
| 2026-11-29 | Q-73 answered (D-098); architecture v0.7; no questions open |
| 2026-11-29 | Response to REV-016; architecture v0.8 |
| 2026-11-29 | Response to REV-017; architecture v0.9; Q-74 |
| 2026-11-29 | Q-74 answered (D-099); architecture v0.10; no questions open |
| 2026-11-29 | Response to REV-018; architecture v0.11; Q-75 opened |
| 2026-11-29 | Q-76 answered (D-100); architecture v0.12; SRS v1.6; no questions open |
| 2026-11-29 | Response to REV-019; architecture v0.13 |
| 2026-11-29 | Phase 4 approved (D-101); architecture v1.0 |
| 2026-11-29 | Phase 4 committed and merged; Phase 5 authorized (D-102) |
| 2026-11-29 | Phase 5 database design draft v0.1; ADR-013; Q-77 |
| 2026-11-29 | Q-77 answered (D-103); database design v0.2; architecture v1.1 |
| 2026-12-01 | Response to REV-020; database design v0.3; Q-78 |
| 2026-12-01 | Q-78 answered (D-104); database design v0.4; no questions open |
| 2026-12-01 | Response to REV-021; database design v0.5; Q-79 |
| 2026-12-01 | Q-79 answered (D-105); database design v0.6; no questions open |
| 2026-12-01 | Response to REV-022; database design v0.7 |
| 2026-12-01 | Phase 5 approved (D-106); database design v1.0; ADR-013 accepted |
| 2026-12-01 | Phase 5 committed and merged; Phase 6 authorized (D-107) |
| 2026-12-01 | Phase 6 draft v0.1; ADR-014; Q-80, Q-81 |
| 2026-12-01 | Q-80 and Q-81 answered (D-108, D-109); UI design v0.2; no questions open |
| 2026-12-01 | Response to REV-023; UI design v0.3 |
| 2026-12-01 | Response to REV-024; UI design v0.4 |
| 2026-12-01 | Phase 6 approved (D-110); UI design v1.0; ADR-014 accepted |
| 2026-12-01 | Phase 6 committed and merged; Phase 7 authorized (D-111) |
| 2026-12-01 | Phase 7 implementation plan draft v0.1; Q-82, Q-83 |
| 2026-12-01 | Q-82 and Q-83 answered (D-112, D-113); implementation plan v0.2; no questions open |
| 2026-12-01 | Response to REV-025; implementation plan v0.3 |
| 2026-12-01 | Response to REV-026; implementation plan v0.4 |
| 2026-12-02 | Response to REV-027; implementation plan v0.5 |
| 2026-12-02 | Phase 7 approved (D-114); implementation plan v1.0 |
| 2026-12-02 | Phase 7 committed and merged; Phase 8 authorized (D-115) |
| 2026-12-02 | I-0 Foundations complete; ready for review |
| 2026-12-02 | Response to REV-028; I-0 revised |
| 2026-12-02 | Response to REV-029; I-0 revised |
| 2026-12-02 | I-0 approved and merged (D-116) |
| 2026-12-03 | I-1 Calculation engine complete; ready for review |
| 2026-12-05 | AC-17.4 split confirmed (D-117) |
| 2026-12-05 | Response to REV-030; I-1 revised |
| 2026-12-05 | I-1 approved and merged (D-118) |
| 2026-12-05 | I-2 Administration and structure complete; ready for review |
| 2026-12-05 | REV-031 addressed (I2-001, I2-002 accepted); I-2 ready for follow-up review |
| 2026-12-05 | I-2 approved and merged (D-119) |
| 2026-12-06 | I-3 Curriculum complete; ready for review |
| 2026-12-06 | REV-032 addressed (all four findings accepted; D-120, D-121); I-3 ready for follow-up review |
| 2026-12-06 | REV-033 addressed (I3-FU-001 accepted); I-3 awaits owner approval |
| 2026-12-06 | I-3 approved and merged (D-122) |
| 2026-12-06 | I-4 Sections complete; ready for review |
| 2026-12-06 | REV-034 addressed (I4-001 accepted); I-4 ready for follow-up review |
| 2026-12-06 | I-4 approved and merged (D-123) |
| 2026-12-06 | I-5 Anonymous evidence complete; ready for review |
| 2026-12-06 | REV-035 addressed (I5-001 accepted; I5-002 accepted with owner ruling D-124); I-5 ready for follow-up review |
| 2026-12-06 | I-5 approved and merged (D-125) |
| 2026-12-06 | I-6 Mapping and the section workspace complete; ready for review |
| 2026-12-06 | REV-036 addressed (I6-001, I6-002 accepted; D-126); I-6 ready for follow-up review |
| 2026-12-06 | I-6 approved and merged (D-127) |
| 2026-12-06 | I-7 Resolution and reports complete; ready for review |
| 2026-12-06 | REV-037 addressed (I7-001 – I7-003 accepted); I-7 ready for follow-up review |
| 2026-12-06 | REV-038 addressed (I7-001 completed across reports); I-7 ready for follow-up review |
| 2026-12-06 | REV-039 addressed (I7-004 accepted; D-129); I-7 ready for follow-up review |
| 2026-12-07 | REV-040 addressed (I7-005 accepted); I-7 ready for follow-up review |
| 2026-12-07 | I-7 approved and merged (D-130) |
| 2026-12-07 | I-8 Workflow and snapshots complete; ready for review |
| 2026-12-07 | REV-041 addressed (I8-001 – I8-003 accepted); I-8 ready for follow-up review |
| 2026-12-07 | REV-042 addressed (I8-004 accepted); I-8 ready for owner approval |
| 2026-12-07 | D-131 recorded and implemented (Administrator return in the fallback) |
| 2026-12-07 | I-8 approved and merged (D-132) |
| 2026-12-08 | I-9 Findings and export complete; ready for review |
| 2026-12-08 | REV-043 addressed (I9-001 – I9-003 accepted; D-133, D-134); I-9 ready for follow-up review |
| 2026-12-08 | REV-044 addressed (I9-004, I9-005 accepted; D-135); I-9 ready for follow-up review |
| 2026-12-08 | I-9 approved and merged (D-136) |
| 2026-12-08 | I-10 Purge protocol and operations complete; ready for review |
| 2026-12-08 | D-137 recorded; REV-045 addressed (I10-001, I10-002 accepted); I-10 ready for follow-up review |
| 2026-12-28 | REV-046 addressed (I10-001 accepted and corrected); I-10 ready for follow-up review |
| 2026-12-28 | D-140 recorded (staging keeps 12 monthly copies) |
| 2026-12-28 | D-138, D-139 recorded; REV-047 addressed (I10-003 accepted); I-10 open until the staging restore drill |
