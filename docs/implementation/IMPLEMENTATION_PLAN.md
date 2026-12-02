# Implementation Plan — Academic Program Assessment System (Argos)

| Field | Value |
|---|---|
| Document | `docs/implementation/IMPLEMENTATION_PLAN.md` |
| Version | 1.0 |
| Date | 2026-12-02 |
| Phase | Phase 7 — Implementation Planning (`CLAUDE.md` numbering, D-054; authorized by D-111) |
| Author | Claude Code (development agent) |
| Baseline | SRS v1.6; requirements prioritization; methodology M-1.0; integration feasibility v1.0; architecture v1.1 with ADR-001 – ADR-013; database design v1.0; UI and workflow design v1.0 with ADR-014; decisions D-001 – D-113 |
| Status | **Approved (D-114).** Phase 7 complete. The v1.0 content is that of v0.5, after REV-025 – REV-027. Q-82 and Q-83 answered (D-112, D-113). No questions open. |

## 1. Scope

This document is the spec §7 "Phase 6: Implementation Planning" deliverable, which `CLAUDE.md` numbers Phase 7 (D-054). It sets out:

- the final MVP scope (§2) and the releases after it (§12);
- the implementation increments of Phase 8, their functional dependencies and priorities (§3 – §5);
- the testing requirements (§6) and the deployment requirements (§7);
- the institutional dependencies (§8) and technical risks (§9);
- the acceptance criteria for each increment and for the MVP (§10);
- how the work is run, reviewed and approved (§11).

**No production code is written in this phase.** The plan must be approved before development begins (spec §7 Phase 6).

**Sizing.** Increments are sized S, M or L relative to each other. No calendar dates are proposed: the work is done by one development agent with review and owner approval at each increment, and the owner's availability for checkpoints governs the pace.

## 2. MVP Scope (Final)

### 2.1 The Specification's Sixteen Items

Every item is in the MVP. Each maps to approved stories and to the increment that delivers it.

| # | Spec MVP item | SRS stories | Increment |
|---|---|---|---|
| 1 | Establish an academic program | US-04 | I-2 |
| 2 | Establish PLOs | US-07, US-09 | I-3 |
| 3 | Courses and CLOs | US-06, US-08 | I-3 |
| 4 | Map CLOs to PLOs | US-10 | I-3 |
| 5 | Sections and instructors | US-11, US-01 (instructor accounts) | I-4 |
| 6 | Import anonymous scores through at least one practical mechanism | US-14 (standardized CSV, manual entry); US-13 (Canvas files, each once confirmed, D-112); US-15 | I-5, I-11 |
| 7 | Map instruments and components to CLOs | US-12, US-18, US-19 | I-5, I-6 |
| 8 | Store anonymous score-frequency distributions | US-12 – US-17 | I-5 |
| 9 | Section and course CLO attainment | US-21 | I-1, I-7 |
| 10 | PLO attainment from distinct evidence | US-22 | I-1, I-7 |
| 11 | No duplicate inflation | US-16, US-22 (AC-22.1) | I-5, I-7 |
| 12 | Reports and pooled distributions | US-26, US-29, US-30 | I-7 |
| 13 | Basic contribution information | US-25 | I-7 |
| 14 | Equal-weighted CLO diagnostic | US-24 | I-1, I-7 |
| 15 | Document and export findings | US-32, US-33 | I-9 |
| 16 | Preserve finalized records and their context | US-27, US-28, US-34; ADR-006, ADR-013 | I-0, I-8 |

### 2.2 Approved Additions

From the requirements prioritization (§5) and later decisions:

- **ABET framework and 1:1 adoption** for the CS pilot (R-07, D-060): I-2, I-3.
- **Small-population controls:** withholding (BR-R07), purge on correction (BR-R08, ADR-009), display suppression (BR-R09): I-5, I-7, I-10.
- **Expected-evidence designation** (D-029): I-3.
- **Program report finalization and snapshots** (D-036): I-8.
- **Local and OIDC authentication**, Administrator TOTP, the MFA claim check (D-042, D-078): I-0, I-2.
- **Administrator-defined terms, sessions and periods** (D-030): I-2.
- **Bulk course and section import** (D-061): I-3, I-4.
- **Coverage and result states** (US-23), and the **user and operator guides** (AC-35.4): I-7, I-12.

### 2.3 Import Mechanisms in the MVP

| Mechanism | MVP status |
|---|---|
| Standardized anonymous CSV, with template | **In the MVP** (no external dependency) |
| Manual entry (scores or frequencies) | **In the MVP** |
| Canvas Gradebook CSV | In the MVP **if its layout is confirmed with test-only files before its adapter is built** (D-087 as amended by D-112) |
| Canvas Classic and New Quizzes Student Analysis, with definition files | As above, each format and pair separately (AC-13.8, AC-13.9) |
| Canvas Bulk Download Rubrics CSV | As above, plus DSU's Enhanced Rubrics state |

The standardized CSV and manual entry already satisfy item 6 ("at least one practical mechanism"). The MVP is therefore complete without the Canvas adapters, and they are added in I-11 as each format is confirmed.

### 2.4 Not in the MVP

As approved in SRS §2.6 – §2.7 and the prioritization:

- multi-term aggregation and trends (CAL-012, RPT-009); accreditation-organized calculation and reports (CAL-011, RPT-008); cross-term mapping reuse (CMP-007); grouped components (CMP-003);
- Excel and PDF; chart images; additional visualizations; email notifications; self-service password reset;
- LTI 1.3; Watermark-specific packaging (D-047, D-088);
- CLO coverage percentages and per-unit contribution shares (MR-41, MR-42);
- everything classed X or R.

## 3. Increments

Phase 8 delivers the MVP in twelve increments, I-0 to I-11, followed by the hardening increment I-12, which feeds Phase 9. Each increment ends with working, tested software on its own branch (§11).

| ID | Increment | Size | Delivers |
|---|---|---|---|
| **I-0** | Foundations | L | Repository layout; CI; Compose development stack; Flask skeleton with the module boundaries and import-linter rules; React shell (layout, navigation, help panel, session handling); OpenAPI generation and the generated client; Alembic baseline `0001` (the full schema, triggers and accounts of the database design) and `0002` (reference data); local sign-in, sessions, CSRF; the authorization decision function with deny-by-default and its CI check; the audit writer; the revision clock; design tokens and the `ui` component starter set; the synthetic data generator skeleton |
| **I-1** | Calculation engine | M | The pure `engine` module: normalization, aggregation with exact fractions, statistics (BR-R10), targets (BR-R11), diagnostic (BR-R12), contribution and warnings (BR-R13), dichotomous share, performance categories, result states; display formatting (half-up). Property tests and every worked example |
| **I-2** | Administration and structure | M | Users and roles; OIDC sign-in and linking; Administrator TOTP; the MFA claim check; per-user sign-in controls; colleges, departments, programs; terms, sessions, periods; frameworks and outcomes; settings; audit log screen |
| **I-3** | Curriculum | L | Courses and curriculum inclusions; responsible program; PLOs and CLOs with the change dialog and versioning; targets and performance categories; framework adoption; CLO→PLO and PLO→outcome mappings; needs-confirmation; curriculum map and gap analysis; expected evidence; bulk course import |
| **I-4** | Sections | M | Sections, groups, instructor assignment; Director instructor accounts; "not required"; bulk section import; progress view |
| **I-5** | Anonymous evidence | L | The anonymous payload schema and its server validation; instruments and components (immutable identity, replacement); standardized-CSV adapter and template; manual entry; eligibility declarations; withheld records; preview and commit; fingerprints, duplicates, revisions and new administrations; the import screens of the workspace; privacy tests |
| **I-6** | Mapping and the section workspace | M | Component→CLO mapping with selection modes and mode change; copy mappings; the four-step workspace; the validation checklist; **the section preview capability**: single-section CLO resolution (database design §8.3, "Section CLO" variant) and the section result model from the I-1 engine, giving preliminary CLO attainment, N, distribution and contribution by instrument (AC-20.1) |
| **I-7** | Resolution and reports | L | Distinct-evidence resolution across sections, courses and programs (database design §8), extending I-6's section model; section, course and program report models; the visibility filter (suppression, complementary suppression, trace depth, contribution visibility); result card; charts with tables; trace; contribution analysis; coverage |
| **I-8** | Workflow and snapshots | M | Submit, return, finalize, reopen, reassign, not required; BR-R15 authority and the Administrator fallback; task lists and dashboards; program report finalization, snapshots, manifests and the reproduction check |
| **I-9** | Findings and export | S | Findings at every level with their links and warnings; `needs_review`; the general export (Markdown and CSV, formula neutralization, labels) |
| **I-10** | Purge protocol and operations | L | Correction flow below 5 students; the ledger (records, envelope, `head`, mirror); the purge transaction and guard; snapshot reissue; replay and the restore gate; backup container; staging pull, receipts and local-only mode; system status; restore scripts and the temporary restore key |
| **I-11** | Canvas file adapters | M | Gradebook CSV; Classic and New Quizzes Student Analysis with attempt policy; definition-file pairing; Bulk Download Rubrics CSV; combined-shell splitting and attestation. **Each adapter only after its format is confirmed with test-only files; a format still unconfirmed when the rest of the MVP is complete moves to v1.1 (D-112)** |
| **I-12** | Hardening (bridge to Phase 9) | M | Load test against architecture §15; security review and scans; accessibility audit; user, Director, Administrator, developer and operator guides; the moderated usability test materials; release candidate |

## 4. Functional Dependencies

```mermaid
flowchart LR
  I0["I-0 Foundations"] --> I1["I-1 Engine"]
  I0 --> I2["I-2 Administration"]
  I2 --> I3["I-3 Curriculum"]
  I3 --> I4["I-4 Sections"]
  I4 --> I5["I-5 Anonymous evidence"]
  I3 --> I6["I-6 Mapping + workspace"]
  I5 --> I6
  I1 --> I6
  I1 --> I7["I-7 Resolution + reports"]
  I6 --> I7
  I7 --> I8["I-8 Workflow + snapshots"]
  I8 --> I9["I-9 Findings + export"]
  I8 --> I10["I-10 Purge + operations"]
  I5 --> I11["I-11 Canvas adapters<br/>(each gated on confirmation, D-112)"]
  I9 --> I12["I-12 Hardening"]
  I10 --> I12
  I11 --> I12
```

**Why this order:**

- **I-1 depends only on I-0's skeleton** (it imports nothing from the application), so it can be built first among the functional increments. It carries the highest correctness risk.
- **Data before workflow:** curriculum (I-3) needs structure and terms (I-2); sections (I-4) need courses; evidence (I-5) needs sections; mapping (I-6) needs both CLOs and components.
- **I-6 delivers its own preview** (REV-025 PLAN-002). The section preview needs only one section's evidence and mappings, so I-6 builds the single-section resolution and the section result model on the I-1 engine. I-7 then generalizes resolution to courses, programs and periods and adds the visibility filter, so I-6 depends on I-1 as well as I-3 and I-5.
- **I-10 needs snapshots (I-8)**, because the purge reissues them.
- **I-11 is independent of I-6 – I-10** once I-5's payload exists, so it can start whenever the test files confirm a format.

**The first end-to-end MVP** exists after I-9 using the standardized CSV and manual entry. I-10 completes the privacy and recovery guarantees required before any real data; I-11 adds Canvas files.

## 5. Development Priorities

1. **Correctness of results** (I-1, I-7): the engine and the distinct-evidence resolution are the product's purpose and carry the methodology's guarantees (BR-R04, BR-R10). They are built early and property-tested.
2. **Privacy** (I-5, I-10, I-11): no student-linked data, small-population rules, purge. No increment that handles evidence is merged without its privacy tests.
3. **Historical integrity** (I-0, I-8): append-only versions, the revision clock and snapshots, from the first migration.
4. **The instructor path** (I-5, I-6): the workflow the spec singles out.
5. **Breadth and convenience:** bulk imports, dashboards, copy mappings, export.

**Rule:** no real data, of any kind, until I-10 is accepted and the system is deployed to production with the restore gate working (§7.4).

## 6. Testing Requirements

### 6.1 Test Levels and Tools

| Level | Tool | Scope |
|---|---|---|
| Unit | pytest; Vitest | Every module; the import adapters as pure functions |
| Property | Hypothesis | The engine and resolution (§6.2) |
| Integration | pytest against MySQL 8.4 in Docker | Services, migrations, triggers, constraints, the revision clock, the purge |
| API | pytest with the Flask test client | Every endpoint; the role × scope × access matrix |
| End-to-end | Playwright (Chromium, Firefox) with axe-core | The workflows of the UI design; accessibility checks on every screen |
| Load | Locust | Architecture §15 targets at 20 users, 60 sections × 10 years of synthetic evidence |
| Security | Bandit, pip-audit, `npm audit`, OWASP ZAP baseline scan, container image scan | Before each release (NFR-SEC-005) |

### 6.2 Coverage of the Specification's Testing List (spec §7 Phase 8)

| Spec item | How it is tested | Increment |
|---|---|---|
| Unit and integration testing | §6.1 | all |
| Assessment calculation validation | Every SRS and methodology worked example as a fixture, with **independently computed** expected values (hand-derived rationals recorded in the fixture) | I-1, I-7 |
| Statistical calculation validation | AC-26.1 and AC-26.6 examples; property tests for quantiles and SD against reference implementations | I-1 |
| The ten calculation properties | One Hypothesis property each (pooled mean equals attainment exactly; ΣT/ΣN equals direct calculation; extra mapping path changes nothing; unchanged reimport adds nothing; identical scores stay distinguishable; reordering changes nothing; zero is valid; no evidence is not zero; changes after finalization alter nothing; shared evidence is not duplicated) | I-1, I-5, I-7, I-8 |
| Data import validation | Adapter tests with synthetic files, including malformed, oversized and macro-enabled files (AC-13.6) | I-5, I-11 |
| Duplicate import testing | AC-16.1, AC-16.2 | I-5 |
| Evidence deduplication | AC-22.1; the resolution property test over random mapping graphs (database design §15) | I-7 |
| Overlapping component validation | AC-18.1, AC-18.2; the BR-R03 consistency query | I-6 |
| Role-based access control | The full matrix (architecture §7; AC-03.4), including trace and contribution visibility (UI design §11.4, §11.5) | I-0 onwards |
| Cross-program assessment | AC-22.2, AC-08.2, AC-27.8 | I-3, I-7, I-8 |
| Accreditation outcome calculation | PLO → outcome resolution (AC-09.4); organized reports are post-MVP | I-7 |
| Historical data and versioning | Revision-clock race test; AC-07.1, AC-08.4, AC-11.6, AC-28.2 | I-0, I-3, I-8 |
| Privacy and sanitization | AC-13.1, AC-13.12 seeded-identifier searches of the database, logs, temporary directories, captured proxy requests and a backup; AC-15.1; AC-16.5 – AC-16.7; free-text purge tests (database design §15) | I-5, I-10, I-11 |
| Security | §6.1; the OWASP Top 10 review | I-12 |
| Performance | §6.1 | I-12 |
| Accessibility | axe-core on every screen; manual keyboard and screen-reader review (UI design §15.2) | each UI increment; I-12 |
| User acceptance | The UAT script (§10.3) on staging | Phase 9 |

### 6.3 Test Data

- **Synthetic only** (`CLAUDE.md`; D-016). A generator in the repository produces programs, courses, CLOs, PLOs, sections and score distributions, with fixed seeds.
- **Seeded identifiers and distinctive values** (for example, 7.3141) are used in privacy tests so their absence can be searched for.
- **Canvas files** in tests are synthetic files built to the confirmed layouts (D-112). Test-only files from D-087 are used for layout confirmation only and are not committed unless they contain no student data of any kind (fabricated students or the Test Student only).

### 6.4 Continuous Integration

Every push runs lint, type checks, import-linter, unit, property and integration tests (MySQL in Docker), the migration test from empty and from the previous fixture database, the API matrix test, and the end-to-end and axe-core tests. A failing check blocks the merge. CI runs on GitHub Actions, on the existing repository, with code and synthetic data only (D-113 (b)).

## 7. Deployment Requirements

### 7.1 Environments (D-095)

| Environment | Used from | Purpose |
|---|---|---|
| Development (owner's laptop) | I-0 | All development and automated tests |
| Staging (internal DSU server) | I-10 | Deployment rehearsal; MFA demonstration; restore drills; usability test and UAT with synthetic data; later, the backup pull from production |
| Production (DSU cloud server, RHEL) | After I-12 and Phase 9 approval | Operation |

### 7.2 Infrastructure Prerequisites

- RHEL servers with Docker Engine and Compose (D-094); multi-architecture images (architecture §17.2a).
- TLS certificate covering `pemacs.app` and `staging.pemacs.app` (D-097, D-098); internal DNS for staging.
- Authentik at `https://pemacs.app/auth`, with its PostgreSQL on a LUKS volume (D-098); the MFA claim demonstration (AC-02.12).
- SSH from staging to production for the pull (D-100).
- Keys and the offline recovery kit: backup key pair, ledger key, application keys, staging's receipt key (ADR-012, ADR-009).
- Server sizing: at least 4 vCPUs, 8 GB memory, 100 GB disk (architecture §17.4).

### 7.3 Release Process

1. Build and tag images in CI; scan them.
2. Deploy to staging; run migrations; run the smoke tests and the restore drill when the release changes the schema or the purge path.
3. Take a pre-upgrade backup in production; deploy the same tag; `migrate` runs before `app`.
4. Rollback is the pre-upgrade backup plus the previous tag (ADR-010).

### 7.4 Go-Live Checklist (Phase 9)

- I-0 to I-12 accepted; Phase 9 tests passed.
- Restore gate and ledger replay verified on staging; a restore drill completed (AC-35.1, AC-35.2).
- Backup mode known: staging pull working, or the owner's local-only exception in force (D-100).
- MFA demonstration repeated on production with the production provider configuration, and recorded (AC-02.12).
- Break-glass Administrator created with the command-line tool (database design §13).
- Guides published (AC-35.4).

## 8. Institutional Dependencies

| Dependency | Needed by | Owner of action | Effect if missing |
|---|---|---|---|
| **Test-only Canvas export files** (fabricated students or the Test Student) or the DSU sandbox (D-087), per `docs/integration/CANVAS_TEST_FILES_CHECKLIST.md` | Each I-11 adapter (Q-82) | Owner → DSU IT or a test course | The format is not supported in the MVP; the standardized CSV and manual entry remain |
| DSU's Enhanced Rubrics state | I-11 rubric adapter | Owner → DSU IT | Rubric criterion import unavailable |
| TLS certificate and staging DNS (D-097) | I-10 staging deployment | Owner | Staging cannot run with TLS |
| SSH from staging to production (D-100) | Production go-live (or local-only mode) | Owner → DSU IT | Local-only mode under the owner's exception |
| Monthly retention count for staging copies | Go-live | Owner | Default used |
| Authentik configuration with MFA for Administrators | I-12 demonstration on staging; go-live (I-2 tests the claim check against a test provider in CI) | Owner | Administrators use local login with TOTP |
| Academic Affairs faculty-evaluation policy check (D-035) | Before real section-level reports | Owner → Academic Affairs | RPT-017 rules may change |
| Records schedule confirmation (D-050) | Before go-live | Owner → Records management | Retention period may change |
| CS faculty and Directors for the usability test and UAT | Phase 9 | Owner | NFR-USA verification cannot complete |

## 9. Technical Risks

| Risk | Level | Mitigation |
|---|---|---|
| Canvas file layouts differ from the documentation | Medium | Adapters gated on confirmed layouts (D-112); the MVP does not depend on them |
| Exact arithmetic or the resolution query is slow at scale | Low | Measured early in I-7 with the synthetic 10-year data set; manifest-keyed cache allowed (architecture §10.3) |
| MySQL trigger and constraint behaviour differs from the design's expectations | Medium | I-0 migrations tested against MySQL 8.4 in CI; each trigger and constraint has a test |
| The purge protocol is complex and rarely exercised | High | Built as one increment (I-10) with fault-injection tests at each step and drills on staging |
| Browser-side sanitization leaks through a channel not anticipated | High | Seeded-identifier tests at the proxy and in storage (AC-13.12); CSP; no browser storage; code review |
| One development agent and one operator | Medium | Small increments, independent review of each, documentation as part of the definition of done |
| Accessibility regressions in custom charts and grids | Medium | axe-core in CI; manual review each UI increment |
| Dependency vulnerabilities | Medium | Pinned versions; scans in CI; few dependencies (ADR-014) |

## 10. Acceptance Criteria

### 10.1 Definition of Done for Every Increment

1. The increment's SRS acceptance criteria (§10.2) pass as automated tests, or are demonstrated where the SRS says demonstration.
2. Unit, property, integration, API-matrix and end-to-end tests pass in CI; no lowered coverage of the engine, resolution or privacy code.
3. Migrations upgrade from empty and from the previous fixture database.
4. axe-core reports no violations on the increment's screens.
5. Documentation updated: API (generated), configuration, the relevant guide sections, `TRACEABILITY_MATRIX.md` (requirement → test), and an ADR for any significant decision.
6. Known limitations and outstanding issues listed in the increment report.
7. Independent review by Codex; findings addressed; owner approval (§11).
8. Every action the increment adds that AC-34.1 requires to be audited has a test of its audit record.

### 10.2 Acceptance Criteria by Increment

**Rule (REV-026 PLAN-003).** A criterion is assigned to the increment that delivers everything it needs. Where an earlier increment can already verify part of it, that part is listed there in italics as a *part*, and §10.2b states what each part covers. A criterion counts as passed only at the increment that completes it; the earlier gate tests and accepts only the stated part.

| Increment | SRS acceptance criteria |
|---|---|
| I-0 | AC-02.1 – AC-02.3, AC-02.8 (local); AC-03.4; AC-34.2; database design §15 schema, trigger, privilege and revision-clock tests; *part:* AC-03.1 |
| I-1 | AC-17.1 – AC-17.4; AC-21.1, AC-21.4; AC-22.1 (engine level); AC-24.2; AC-25.2, AC-25.6; AC-26.1, AC-26.2, AC-26.6; the ten properties (engine level); *engine-level parts:* AC-24.1, AC-24.3, AC-24.4, AC-25.5, AC-26.3 – AC-26.5 |
| I-2 | AC-01.1, AC-01.3 – AC-01.6; AC-02.4 – AC-02.7, AC-02.9 – AC-02.11; AC-03.3, AC-03.5; AC-04.1, AC-04.3, AC-04.4; AC-05.1, AC-05.3 – AC-05.5; AC-09.1; AC-25.5 (complete: the threshold change is audited); AC-34.3; *parts:* AC-02.12, AC-04.2, AC-24.4, AC-34.1 |
| I-3 | AC-06.1, AC-06.2, AC-06.4, AC-06.6; AC-07.2 – AC-07.5; AC-08.1 – AC-08.3; AC-09.2, AC-09.4; AC-10.1, AC-10.2, AC-10.5; AC-11.8, AC-11.9; *parts:* AC-06.5, AC-07.1, AC-08.4, AC-09.3, AC-10.3, AC-10.4 |
| I-4 | AC-11.1 – AC-11.4, AC-11.6, AC-11.7; AC-01.2; *part:* AC-11.5 |
| I-5 | AC-03.1 (complete: another section's evidence refused through the user interface and the API); AC-12.1 – AC-12.5; AC-13.3, AC-13.7; AC-13.10 – AC-13.12 **for the standardized CSV and manual entry only** (cases in §10.2a); AC-14.1 – AC-14.7; AC-15.1 (withheld record through an anonymous import), AC-15.2, AC-15.5; AC-16.1 – AC-16.3; AC-17.5; *parts:* AC-13.6, AC-15.4, AC-16.4 |
| I-6 | AC-18.1, AC-18.3; AC-19.1, AC-19.2; AC-20.1 (complete: preliminary CLO attainment, N, distribution and contribution by instrument from the I-1 engine); *part:* AC-18.2 |
| I-7 | AC-05.2; AC-21.2, AC-21.3, AC-21.5, AC-21.6; AC-22.1, AC-22.2, AC-22.4; AC-23.1 – AC-23.3; AC-25.1, AC-25.3, AC-25.4; AC-29.2 – AC-29.6; AC-30.1 – AC-30.4; AC-31.1, AC-31.2; AC-03.2; **completed here:** AC-06.3; AC-09.3, AC-10.3, AC-10.4; AC-15.4 (PLO 2 = 206/56, displayed 3.68, and "1 section withheld (fewer than 5 students)"); AC-18.4, AC-18.5; AC-24.1, AC-24.3, AC-26.3 – AC-26.5 (report presentation); *parts:* AC-22.3, AC-29.1 |
| I-8 | AC-27.1 – AC-27.3, AC-27.5 – AC-27.8; AC-28.1 – AC-28.3; **completed here:** AC-04.2, AC-06.5, AC-07.1, AC-08.4, AC-11.5, AC-16.4, AC-18.2, AC-22.3, AC-24.4, AC-29.1; *parts:* AC-27.4, AC-28.4 |
| I-9 | AC-32.1 – AC-32.4; AC-33.1 – AC-33.4; AC-31.4 |
| I-10 | AC-16.5 – AC-16.7; AC-35.2; **completed here:** AC-27.4 and AC-28.4 (the BR-R08 exception and snapshot reissue), AC-34.1 (purges and snapshot reissues); the AC-13.12 and AC-15.1 searches repeated against a backup made by the backup container (§10.2a); database design §15 purge, guard and free-text tests; architecture §9.1 verification list; *part:* AC-35.1 |
| I-11 | For **each confirmed format**, before that adapter is approved: AC-13.1, AC-13.2, AC-13.4, AC-13.5, AC-13.8, AC-13.9, AC-13.13, AC-13.14; the student-row cases of AC-13.10 – AC-13.12 (§10.2a); AC-15.1 and AC-15.3 for the Gradebook CSV; AC-13.6's archive case (path traversal) for the QTI definition files |
| I-12 | Architecture §15 performance targets; NFR-SEC-005; NFR-USA-004 audit; AC-35.3, AC-35.4; **completed here:** AC-02.12 (the provider demonstration on staging, with the release candidate and the operator guide's settings), AC-35.1 (the owner's restore on staging, following the operator guide) |
| Post-MVP | AC-31.3 (complementary suppression across term units applies to multi-term aggregates, v1.1) |

### 10.2a Privacy Acceptance Cases by Increment (REV-025 PLAN-001)

AC-13.10 – AC-13.12 mix cases that need only anonymous input with cases that need a Canvas file containing student rows. Each case is assigned to the increment that can execute it:

| Case | I-5 (standardized CSV, manual entry) | I-11 (each confirmed Canvas adapter) |
|---|---|---|
| **Server safeguards** (shared): no file-upload endpoint; payload schema rejects unknown fields; refusal of a payload with distributions for a unit below 5; component N ≤ declared count; no request bodies in logs (AC-13.7, AC-13.11) | **Tested and accepted here** | Re-run unchanged |
| **Browser handling:** file contents only in memory, never in browser storage; released after commit or cancel (AC-13.11) | Standardized CSV | Each adapter, with a file containing seeded student identifiers |
| **Equivalence:** the same synthetic evidence gives identical stored distributions and metadata, apart from the source (AC-13.10) | Standardized CSV versus manual entry | The adapter versus the standardized CSV |
| **AC-13.12 case 1:** a file for a section with 4 eligible students, seeded with identifiers and a distinctive value (7.3141) | — (needs student rows) | Gradebook CSV |
| **AC-13.12 case 2:** an import abandoned by closing the browser during parsing | Standardized CSV seeded with a distinctive value | Each adapter, seeded with identifiers |
| **AC-13.12 case 3:** an anonymous upload with no declaration | **Here** (standardized CSV and manual entry), seeded with a distinctive value | Quiz and rubric adapters (declaration required, AC-13.13) |
| **Searches after each case:** captured proxy requests, database, temporary directories, file stores, logs, error reports and a backup | Here; the backup is a logical dump taken by the test harness, because the backup container arrives in I-10. I-10 repeats the searches against a backup made by the container | Here |

**Rule.** No Canvas adapter is approved, or enabled, until its own cases in the I-11 column pass (D-112).

### 10.2b Criteria Completed Across Increments (REV-026 PLAN-003)

| Criterion | Earlier part, and where it is accepted | Completed at, with what |
|---|---|---|
| AC-03.1 | I-0: the authorization decision refuses another section's resources, tested with fixtures | I-5: refusal of another section's evidence through the user interface and the API (HTTP 403) |
| AC-24.1, AC-24.3 | I-1: official 4.27, diagnostic 3.25, the flag and "2 of 2" computed by the engine | I-7: shown in the report, with the diagnostic always labelled |
| AC-24.4 | I-1: thresholds as engine inputs, and the values used recorded in each result; I-2: threshold changes audited | I-8: a finalized snapshot keeps the values recorded at finalization |
| AC-25.5 | I-1: the 95% threshold as an engine input | I-2: the threshold change is audited |
| AC-26.3 – AC-26.5 | I-1: the engine produces observation counts only, and exact means independent of histogram bins | I-7: report wording, the statistical-limitations statement, histograms as display aids |
| AC-04.2 | I-2: program rename and discontinuation keep their history | I-8: a finalized program report shows the name and state recorded at finalization |
| AC-02.12 | I-2: the application's claim check against a test OIDC provider in CI: an Administrator token without an acceptable `amr` or `acr` is refused and the refusal audited; one with it proceeds; a Director is unaffected | I-12: on staging with the real Authentik configuration, a demonstration that the provider requires a second factor for an Administrator, and that the application still refuses a token lacking an acceptable claim with provider MFA configured; both settings documented in the operator guide. Repeated on production at go-live and after any provider configuration change (§7.4) |
| AC-35.1 | I-10: restore scripts; a restore drill on staging by the development agent, timed against the RTO | I-12: the owner carries out the restore on staging following the operator guide (§7.4 repeats it before go-live) |
| AC-34.1 | Each increment: its own audited actions (§10.1, item 8) | I-10: purges and snapshot reissues |
| AC-06.5 | I-3: a pending course can be included in curricula and have CLOs | I-8: sections, evidence, mappings and submissions on a pending course; the finalize refusal through the user interface and the API; Administrator reopening; task lists and the progress view |
| AC-07.1, AC-08.4 | I-3: a revision creates a new version | I-8: a finalized report or section keeps the earlier version and unchanged results |
| AC-09.3 | I-3: no ABET-organized calculation exists | I-7: PLO reports carry the mapped framework outcome code |
| AC-10.3 | I-3: "addressed in the curriculum" | I-7: "evidence collected" for the selected term |
| AC-10.4 | I-3: designation of expected CLOs | I-7: coverage reports use the designation |
| AC-11.5 | I-4: the progress view lists required sections | I-8: listing by every status, and identification of sections not yet finalized |
| AC-13.6 | I-5: malformed, oversized and macro-enabled files are rejected, with nothing persisted | I-11: an archive with path traversal is rejected, for each confirmed QTI definition format |
| AC-15.4 | I-5: CSC 499 withheld with its record; the other three sections' evidence retained | I-7: PLO 2 = 206/56 (3.68) and "1 section withheld (fewer than 5 students)" in the report |
| AC-16.4 | I-5: evidence versions cannot be updated in place | I-8: a correction after finalization requires reopening and creates a new version |
| AC-18.2 | I-6: mode change with confirmation, removal of mappings and audit, while a draft | I-8: refused once submitted or finalized; allowed when returned for revision |
| AC-22.3, AC-29.1 | I-7: term-effective mappings and direct evidence only; preliminary results labelled | I-8: only finalized assessments in official results; preliminary and finalized distinguished |
| AC-27.4, AC-28.4 | I-8: reopening with a reason creates a new version; snapshots are immutable | I-10: the BR-R08 exception and snapshot reissue |

AC-18.4 and AC-18.5 need PLO resolution and the contribution analysis, so they are assigned whole to I-7. Their calculations are already verified at engine level in I-1 (AC-22.1, AC-24.1). AC-01.2 is assigned to I-4 only, where sections exist; AC-05.2 is assigned to I-7 only, where PLO reports exist; AC-02.6 and AC-02.7 are assigned to I-2, which delivers user administration and settings.

### 10.3 MVP Acceptance

The MVP is accepted when:

- every SRS acceptance criterion assigned to I-0 – I-10 passes, and those of I-11 for each confirmed format;
- the **end-to-end scenario** passes on staging with synthetic data: an Administrator sets up the CS program, terms and users; a Director defines PLOs (by ABET adoption), courses, CLOs, mappings and sections; instructors import, map and submit; the Director returns one, finalizes the rest and finalizes the program report; findings are recorded and exported; a correction below 5 students purges a section and reissues the snapshot; a restore from a pre-purge backup replays the ledger and the section stays purged;
- the moderated usability test (UI design §17) meets its success criterion, and the UAT script is signed off by the owner (Phase 9).

## 11. How the Work Is Run

### 11.1 Per Increment

1. A branch per increment from `main` (for example, `impl/i-1-engine`).
2. Development with tests, under the definition of done (§10.1).
3. An **increment report** in `docs/implementation/` (work, files, requirements, decisions, assumptions, tests and results, limitations, next steps), and `PROJECT_STATUS.md` updated.
4. Codex reviews the increment; findings are classified and addressed as for earlier phases.
5. The owner approves the increment; it is merged into `main`.

### 11.2 Commits (D-113)

`CLAUDE.md` requires explicit authorization for every commit, merge and push. Under D-113 (a), during Phase 8 the development agent may commit to, and push, **its own increment branches** without asking each time. Limits: never commit or push to `main`; never force-push; never commit real data, credentials or secrets. **Merging an increment into `main` still requires the owner's approval of that increment** (§11.1).

### 11.3 Changes to Approved Designs

Implementation may reveal that an approved design needs to change. The development agent then stops that part of the work and proposes the change as a Q- or PD- item, as in earlier phases (`CLAUDE.md`). Small clarifications that change no approved behaviour are recorded in the increment report and reviewed by Codex.

### 11.4 Repository Layout

```text
backend/          Flask application (modules of architecture §5.1), Alembic, tests
frontend/         React application (feature modules of UI design §16), tests
importers/        Browser import adapter library (TypeScript), synthetic fixtures
deploy/           Compose files, nginx, backup and pull scripts, restore scripts
tools/            Synthetic data generator, break-glass CLI
docs/             Project documentation (existing), guides added in I-12
```

## 12. Subsequent Development Phases

| Release | Candidate contents |
|---|---|
| **MVP (v1.0)** | §2 |
| **v1.1** | Canvas formats confirmed after the MVP; multi-term aggregation and trends (CAL-012, RPT-009); accreditation-organized calculation and reports (CAL-011, RPT-008); CLO coverage percentages and per-unit shares (MR-41, MR-42) |
| **v1.2** | Cross-term mapping reuse (CMP-007); grouped components (CMP-003); Excel import and export; PDF; email notifications; self-service password reset |
| **Future** | LTI 1.3, if DSU approves a registration; Watermark packaging once DSU's modules are known; other class F items |

Each release follows the same plan, review and approval cycle.

## 13. Assumptions

| ID | Assumption | To be confirmed |
|---|---|---|
| IA-01 | GitHub Actions runs CI on the existing GitHub repository, with code and synthetic data only | Confirmed (D-113 (b)) |
| IA-02 | The owner's laptop runs Docker for MySQL 8.4 and the development stack | Owner |
| IA-03 | The staging server is available by I-10 | Owner |

## 14. Open Questions

| ID | Question | Recommendation |
|---|---|---|
| Q-82 | **Canvas test files are late.** D-087 required test-only Canvas export files before Phase 7, to confirm the file layouts before the MVP is finalized, and none has been supplied. Strictly, D-087 and D-091 would now leave no Canvas format in the MVP. Should the confirmation deadline move (A) to before each Canvas adapter is built in Phase 8 (I-11), with any format still unconfirmed when the MVP is otherwise complete moved to v1.1; (B) to before Phase 7 approval, holding the plan until the files arrive; or (C) should Canvas files be dropped from the MVP? | **Answered (D-112): Option A.** |
| Q-83 | **Working authorization for Phase 8.** (a) May the development agent commit to, and push, its own increment branches during Phase 8 without asking each time, with merges into `main` still requiring the owner's approval of each increment? (b) May CI run on GitHub Actions, on the existing repository, with code and synthetic data only? | **Answered (D-113): yes to both** (§11.2, §6.4). |

## 15. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-01 | First draft, for independent review |
| 0.2 | 2026-12-01 | Q-82 answered (D-112): Canvas formats are confirmed before each adapter is built; unconfirmed formats move to v1.1. Q-83 answered (D-113): standing commit and push authorization for increment branches; CI on GitHub Actions. No questions open. |
| 0.3 | 2026-12-01 | REV-025 (PLAN-001, PLAN-002) accepted: privacy acceptance cases split between I-5 (anonymous inputs and shared server safeguards) and I-11 (student-row cases per adapter) (§10.2, §10.2a); I-6 delivers the single-section preview on the I-1 engine, so AC-20.1 is complete at its gate (§3, §4, §10.2). |
| 0.4 | 2026-12-01 | REV-026 (PLAN-003) accepted: AC-15.4 completed at I-7, with its withheld-record and retention part at I-5. A sweep of every gate for the same problem moved or split 31 further criteria, so that each is accepted only at the increment that delivers what it needs (§10.2 rule, new §10.2b); I-0 – I-8 gates revised; definition of done item 8 (audit tests per increment); backup searches at I-5 use a harness dump and are repeated at I-10 (§10.2a). |
| 0.5 | 2026-12-02 | REV-027 (PLAN-004) accepted: AC-02.12's application claim check accepted at I-2 against a test provider; the provider demonstration completed at I-12 on staging, with the operator guide, and repeated on production at go-live. The same check applied to every demonstration or deployment criterion: AC-35.1's owner-run documented restore also completed at I-12 (part at I-10). §8 dependency row and §7.4 aligned. |
| 1.0 | 2026-12-02 | Approved by the owner (D-114), without a further follow-up review of v0.5. Content unchanged from v0.5. |
