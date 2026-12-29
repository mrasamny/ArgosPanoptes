# System Architecture — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/architecture/ARCHITECTURE.md` |
| Version | 1.3 (approved; amended by D-103, D-131 and D-140) |
| Date | 2026-11-29 |
| Phase | Phase 4 — System Architecture (`CLAUDE.md` numbering, D-054) |
| Author | Claude Code (development agent) |
| Baseline | SRS v1.6; methodology M-1.0; integration feasibility v1.0; decisions D-001 – D-103 |
| Status | **Approved by the owner (D-101), 2026-11-29.** Phase 4 is complete. Q-69 – Q-76 answered or superseded (D-093 – D-100); revised for REV-015 – REV-019. The owner approved without a further follow-up review of v0.13. Changes now require owner approval. Amended by D-103 (binary log off, §17.3) and D-131 (Administrator return in the fallback, §7). |
| ADRs | `docs/decisions/ADR-001` – `ADR-012` |

## 1. Scope of This Document

The specification's Phase 4 combines architecture and database design. Under D-054 they are separate checkpoints:

| This phase (P4, architecture) | Phase 5 (database design) |
|---|---|
| Technology stack; high-level architecture; components and responsibilities | Entity-relationship diagram |
| Conceptual domain model (§6) | Logical and physical schema |
| Role and permission matrix; authentication and authorization architecture | Keys, cardinalities, unique constraints, indexes |
| Import, sanitization and privacy architecture | Representative SQL for distinct-evidence resolution |
| Evidence storage architecture; identity and deduplication strategy | Physical versioning tables |
| Calculation, statistics and reporting architecture; dynamic versus persisted results | Schema-level constraints for evidence and mappings |
| Historical data and versioning strategy (architectural level) | — |
| API design; deployment architecture; ADRs | — |

Where this document needs a database idea, it states the architectural rule and leaves its schema to Phase 5.

**No production code is written in this phase.**

## 2. Architectural Drivers

The design is driven by these approved constraints, in priority order:

| # | Driver | Source |
|---|---|---|
| 1 | No student-linked information is ever persisted; no evidence is retained from a section with fewer than 5 eligible students | Spec §4.1; D-004, D-064 – D-073, D-086; BR-R07, BR-R08 |
| 2 | Exact, reproducible calculations: ΣT/ΣN over distinct datasets, exact rationals, finalized results reproducible from recorded versions | M-1.0; D-055, D-057; BR-R04, BR-R10 |
| 3 | One reusable calculation engine; evidence separate from mappings | `CLAUDE.md`; NFR-ARC-001; CAL-016 |
| 4 | Server-enforced, scoped, deny-by-default authorization, with small-population display controls | D-034, D-035, D-076; BR-R09, BR-R15 |
| 5 | One operator: simple to deploy, back up, restore and upgrade alone (RPO 4 months, RTO 1 week) | D-043, D-062; NFR-OPS-001 |
| 6 | Pilot scale (about 20 users, 60 sections per term), without precluding university-wide use | D-062; NFR-PRF-001 |
| 7 | The owner's familiar stack (Python/Flask, React, MySQL); any other stack needs permission | D-044 |
| 8 | Avoid unnecessary complexity and proprietary dependencies | Spec §4.6, §6.3 |

## 3. Key Decisions (Summary)

| ADR | Decision | Main alternative rejected |
|---|---|---|
| ADR-001 | **Modular monolith:** one deployable backend with internal modules and enforced dependency rules | Microservices; a layered monolith without module boundaries |
| ADR-002 | **Stack:** Python and Flask, SQLAlchemy and Alembic, MySQL 8.4 LTS; React with TypeScript, built with Vite | PostgreSQL; Django; server-rendered templates |
| ADR-003 | **Canvas and standardized files are sanitized in the browser.** The server never receives a file containing student data and exposes no file-upload endpoint. | Server-side in-memory sanitization (the SRS v1.4 wording of AC-13.11) |
| ADR-004 | **Exact arithmetic:** raw scores and maxima stored as exact decimals; normalized values and every statistic derived as exact rationals; floating point never used in calculation | Storing normalized values; floats |
| ADR-005 | **One aggregation primitive** (SIMP-03). Preliminary results are calculated on demand. Finalized results are persisted as immutable snapshots. No result cache in the MVP. | Materialized results; a cache layer |
| ADR-006 | **Scoped versioning** (SIMP-04): immutable versions bound to term sequence, plus snapshot manifests | Full bitemporal modelling |
| ADR-007 | **Authentication:** server-side sessions; local accounts with Argon2id and TOTP; OIDC (Authlib, authorization code with PKCE); Administrator MFA claim check | Stateless JWT sessions |
| ADR-008 | **Authorization:** one policy module with scope resolution at access time; visibility applied in one reporting filter | Per-endpoint permission checks |
| ADR-009 | **Purge ledger** kept outside the database backup set, copied to the staging server, which confirms each record with a signed receipt before a correction is acknowledged, and replayed before the system accepts users | Ledger inside the database |
| ADR-010 | **Deployment:** one RHEL server; Docker Compose projects for nginx, the application (with MySQL and a backup container) and Authentik; encrypted backups pulled nightly by the staging server (D-100); no background job system | Bare-metal install; managed cloud services |
| ADR-012 | **Encryption at rest without tenancy disk encryption:** MySQL InnoDB data-at-rest encryption with a separate keyring volume; field-level encryption of secrets; backups encrypted to an offline key | Host LUKS volume; no encryption at rest |
| ADR-011 | **API:** REST and JSON under `/api/v1`, OpenAPI 3.1 generated from code, same-origin single-page app, RFC 9457 errors, optimistic concurrency | GraphQL; a separate API origin |

ADR-003 resolves D-041, which left the location of sanitization to Phase 4. The owner accepted it, with AC-13.11 and AC-13.12 reworded in SRS v1.5 (D-093).

## 4. Technology Stack (ADR-002)

| Layer | Choice | Justification |
|---|---|---|
| Backend language and framework | **Python 3.13 and Flask 3** | The owner's stack (D-044). Python's `fractions.Fraction` and `decimal` give exact arithmetic in the standard library. Flask is small, so modules stay explicit. |
| Data access | **SQLAlchemy 2** (ORM and Core) | Typed models, explicit transactions, and Core for the eligibility queries |
| Migrations | **Alembic** | NFR-ARC-002; versioned, reviewable migrations |
| Database | **MySQL 8.4 LTS** | The owner's stack (D-044). It has exact `DECIMAL`, enforced `CHECK` constraints, recursive CTEs, JSON columns and table-level privileges (used for the append-only audit table). Long-term support covers the 10-year retention period better than short-cycle releases. |
| API and documentation | **flask-smorest** (marshmallow schemas, OpenAPI 3.1) | NFR-ARC-003: the API documents itself from the same schemas that validate requests |
| Authentication | **Authlib** (OIDC client), **argon2-cffi**, **pyotp** | Mature, focused libraries; no external authentication service is required |
| Frontend | **React with TypeScript**, built with **Vite** | React is the owner's stack. TypeScript adds compile-time checking to the import adapters (ADR-003), which carry privacy-critical logic. Approved (D-093). |
| Frontend libraries | Papa Parse (CSV), fflate (ZIP, for QTI exports), a charting library chosen in Phase 6 | Small, dependency-light, browser-only |
| Testing | pytest with Hypothesis (calculation properties, NFR-TST-001); Vitest (import adapters); Playwright with axe-core (end-to-end and WCAG checks) | Covers NFR-TST-001 – NFR-TST-003 and NFR-USA-004 |
| Runtime | gunicorn behind nginx; Docker Engine and Docker Compose on Red Hat Enterprise Linux (D-094) | ADR-010 |

**Evaluated against spec §6.3:**

- **Maintainability:** one language per tier; explicit modules; generated API documentation.
- **Security:** mature authentication libraries; deny-by-default policy; no file-upload surface (ADR-003).
- **Development effort:** the owner's familiar stack, so oversight is practical.
- **Institutional deployment:** one server; no proprietary services.
- **Scalability:** a stateless application tier; the database is the only stateful component.
- **Libraries:** all are open source and widely used.
- **Cost:** no licence fees.

**Alternatives considered:**

- **PostgreSQL** has richer SQL, but nothing in the requirements needs it, and D-044 makes MySQL the default.
- **Django** offers more built in (admin, auth), but less explicit modularity, and the owner knows Flask.
- **Server-rendered pages** would make client-side sanitization (ADR-003) awkward and reduce interactivity in mapping screens.

## 5. High-Level Architecture (ADR-001)

```mermaid
flowchart LR
  subgraph Browser["User's browser"]
    UI["React SPA<br/>(feature modules)"]
    ADP["Import adapters<br/>(parse · de-identify · R-02 · count · tabulate)"]
    UI --- ADP
  end
  subgraph Server["Application server (Docker Compose)"]
    RP["Reverse proxy<br/>TLS, security headers, size limits"]
    APP["Flask application<br/>(modular monolith)"]
    DB[("MySQL 8.4<br/>encrypted volume")]
    LED[["Purge ledger<br/>(separate volume)"]]
    RP --> APP --> DB
    APP --> LED
  end
  OIDC["Authentik (OIDC)<br/>same host, separate stack"]
  BK[("Off-server backup<br/>and ledger mirror")]
  Browser -- "HTTPS: anonymous JSON only" --> RP
  APP -- "OIDC code flow" --> OIDC
  Server -- "encrypted backups; ledger mirror" --> BK
  CF["Canvas export files<br/>(on the user's computer)"] -. "read locally; never uploaded" .-> ADP
```

**Tiers:**

1. **Presentation (browser):**
   - the React single-page application;
   - the **import adapters**, a separately tested TypeScript library that turns Canvas and standardized files into anonymous evidence payloads (§8).
2. **Application (server).** A single Flask process tree, organized as the modules in §5.1. Only the API layer handles HTTP.
3. **Data:** MySQL, plus the purge ledger (ADR-009).

### 5.1 Backend Modules

| Module | Responsibility | May depend on |
|---|---|---|
| `api` | HTTP routing, request validation, serialization, error mapping, CSRF, rate limits | services of every module below |
| `identity` | Users, local credentials, TOTP, OIDC sign-in and linking, sessions, MFA claim check | `audit`, `settings` |
| `access` | Role assignments, scope resolution, the policy decision function, viewer classes | `org` |
| `org` | Colleges, departments, programs | — |
| `terms` | Terms, sessions, sequence, periods | — |
| `curriculum` | Courses, curriculum inclusions, responsible program, CLOs, PLOs, frameworks, CLO→PLO and PLO→outcome mappings, versions | `org`, `terms` |
| `sections` | Sections, section groups, instructor assignments, "not required" flags | `curriculum`, `terms` |
| `evidence` | Instruments, components, evidence datasets and versions, score frequencies, eligibility declarations, withheld records, ingestion, deduplication, purge | `sections`, `audit` |
| `mapping` | Component→CLO mappings, selection mode (BR-R03), reuse across sections | `evidence`, `curriculum` |
| `workflow` | Section assessment state machine (AC-27.1), finalization authority (BR-R15), program report finalization and snapshots | `access`, `evidence`, `mapping`, `reporting` |
| `resolution` | Eligibility queries: the distinct evidence set E(o) for any outcome, scope and period | read-only access to `curriculum`, `sections`, `evidence`, `mapping`, `workflow` state |
| `engine` | **Pure calculation:** normalization, aggregation, statistics, targets, diagnostics, contributions. No database, HTTP or framework imports. | nothing (standard library only) |
| `reporting` | Report models (section, course, program), the visibility filter (BR-R09), export (Markdown and CSV) | `resolution`, `engine`, `access` |
| `findings` | Findings linked to result and report versions | `reporting` |
| `settings` | Methodology version, configured values (targets, thresholds, categories) as term-effective versions | `terms` |
| `audit` | Append-only audit writer and reader | — |
| `ops` | Health checks, purge-ledger replay at startup, backup hooks | `evidence`, `audit` |

**Rules, enforced by an import-linter check in CI:**

- `engine` imports nothing from the application.
- Only `api` imports Flask request objects.
- Modules call each other through service functions, never through another module's ORM models.
- Writes that must be audited go through the owning module's service, which writes the audit record in the same transaction.

### 5.2 Frontend Structure

- **Feature modules** mirror the backend: administration, curriculum, sections, evidence import, mapping, workflow, reports and findings.
- **The import adapter library** (`importers/`) has no React or network code. It is a pure function from file bytes to an anonymous evidence payload or a withheld notice, so it can be tested in isolation with synthetic files.
- **The API client** is generated from the OpenAPI document, so the frontend and backend share one contract.

## 6. Conceptual Domain Model

Concepts only; Phase 5 produces the entity-relationship diagram and schema. **There is no Student concept** and no student identifier anywhere.

```mermaid
classDiagram
  direction LR
  OrgUnit <|-- College
  OrgUnit <|-- Department
  College "1" o-- "*" Department
  OrgUnit "1" o-- "*" Program : owns
  OrgUnit "1" o-- "*" Course : owns
  Program "*" -- "*" Course : CurriculumInclusion (effective terms)
  Course "1" -- "0..1" Program : responsible program
  Course "1" *-- "*" CLO
  Program "1" *-- "*" PLO
  CLO "*" -- "*" PLO : CLO–PLO mapping (program-specific, versioned)
  PLO "*" -- "*" AccreditationOutcome : PLO–outcome mapping
  Framework "1" *-- "*" AccreditationOutcome
  Term "1" o-- "*" Session
  Period "*" -- "*" Term
  Course "1" o-- "*" Section
  Term "1" o-- "*" Section
  SectionGroup "0..1" o-- "*" Section
  User "*" -- "*" Section : instructor assignment
  User "1" *-- "*" RoleAssignment
  Section "1" *-- "*" Instrument
  Instrument "1" *-- "*" Component
  Component "1" -- "*" EvidenceDataset : per reporting unit
  EvidenceDataset "1" *-- "*" EvidenceVersion
  EvidenceVersion "1" *-- "*" ScoreFrequency
  Component "*" -- "*" CLO : Component–CLO mapping (selection mode)
  Section "1" -- "1" SectionAssessment : workflow
  SectionAssessment "1" *-- "*" EligibilityDeclaration
  Section "1" -- "*" WithheldRecord
  ProgramReportSnapshot "*" -- "1" Program
  ProgramReportSnapshot "*" -- "1" MethodologyVersion
  Finding "*" -- "1" ResultReference
```

| Concept | Meaning | Key rules |
|---|---|---|
| **Instrument** | An assessment (exam, assignment, quiz, rubric-scored work) in one section | Has a source and an external ID; Total or Items mode (BR-R03) |
| **Component** | A scored part of an instrument: its total, a question, or a rubric criterion | Has a maximum, and a minimum for rubrics (BR-R01) |
| **Evidence dataset** | The observations of one component in one reporting unit (section or section group) | The unit of distinct-evidence counting (BR-R04) |
| **Evidence version** | One immutable state of a dataset: import, revision or correction | Finalized versions are immutable (AC-16.4) |
| **Score frequency** | (raw score, count) for one evidence version | Raw values are exact decimals; normalization is derived (ADR-004) |
| **Eligibility declaration** | The audited eligible-student count for a unit, declared or counted | Must be at least 5 and not below the largest component N (BR-R07) |
| **Withheld record** | That evidence existed but was not retained | No counts or scores |
| **Purge ledger entry** | Non-identifying identifiers of purged evidence | Kept outside the database (ADR-009) |
| **Methodology version / settings version** | M-1.0; term-effective configured values | Recorded with every result (MR-40) |
| **Program report snapshot** | An immutable finalized program report, with a manifest of every version it used | Reproducible (AC-28.2); reissued only under BR-R08 |

**Separation of evidence and mappings** (spec §4.3) is structural:

- evidence versions never reference CLOs or PLOs;
- mappings reference components and outcomes, never evidence values;
- the `resolution` module joins them only when a result is calculated.

## 7. Role and Permission Matrix

**Notation.**

| Symbol | Meaning |
|---|---|
| **I** | Institution-wide |
| **P** | Within the user's scope: programs, or programs under a department or college they hold |
| **U** | Within the user's scope over the course's owning unit |
| **R** | The course's responsible program is within the user's manage scope (D-076) |
| **S** | Sections assigned to the user |
| **r** | Read only |
| — | Denied |

The read-only Director and the stakeholder columns are read-only grants of the same scopes (D-034). Every endpoint denies by default (AC-03.4), and scope is evaluated at the time of access (AC-03.5).

| Action | Administrator | Director (manage) | Director (read-only) / stakeholder | Instructor | Source |
|---|---|---|---|---|---|
| Users, role assignments, identity links, per-user login controls | I | Create instructor accounts and assign them to sections in scope | — | — | US-01; spec §5.2.2 |
| Global settings, methodology, thresholds, categories (Directors: their program's categories) | I | P (performance categories, D-081) | r | — | D-077, D-081 |
| Colleges, departments, programs | I | — | r | — | US-04 |
| Terms, sessions, periods | I | r | r | r | US-05 |
| Frameworks and accreditation outcomes | I | r; adopt as PLOs (P) | r | — | US-09 |
| Courses; curriculum inclusion | I | P (courses included in their program's curriculum) | r | r (their courses) | US-06; AC-11.8 |
| Responsible program assignment | I | — | r | — | AC-06.1 |
| CLOs | I | U | r | r (their sections) | US-08; AC-08.1 |
| PLOs, targets, CLO→PLO and PLO→outcome mappings | I | P | r | r (relevant mappings) | US-07, US-10 |
| Sections, section groups, instructor assignment, "not required" | I | P | r | r (S) | US-11 |
| Instruments, components, evidence import, component→CLO mapping, preview | Correct only (audited, spec §5.2.1) | — (may return for revision) | — | S | US-12 – US-20; AC-27.2 |
| Submit a section assessment | — | — | — | S | US-27 |
| Return, finalize or reopen a section assessment | Reopen; finalize or return only as fallback (BR-R15; D-131) | R (finalize: not if self-submitted) | — | — | BR-R15; AC-27.3, AC-27.8; D-131 |
| Reassign a section's assessment | I | P | — | — | AC-27.6 |
| Section reports: full detail, including N < 5 datasets | I | R | — | S | BR-R09; D-035 |
| Course reports | I | P; full detail if R, otherwise course-level aggregates | r (course level, restricted viewer) | S's course (aggregates and anonymized comparisons) | AC-03.2, AC-29.4 |
| Program reports; finalize a program report | I (read) | P (finalize: P) | r (restricted viewer) | — | US-28, US-30 |
| Findings | I (read) | P (course, CLO, PLO, program, period) | r | S (section, CLO) | US-32 |
| Export | I | P | r (restricted visibility applied) | — | US-33; AC-31.4 |
| Audit log | I (read) | — | — | — | US-34 |

**Notes:**

1. **Administrators and evidence.** Under spec §5.2.1, an Administrator may correct assessment records. Every such correction is audited, and evidence is never edited in place after finalization (AC-16.4).
2. **Pending assignment.** For a course pending assignment, column R is empty: no Director is a full-detail viewer and no one can finalize (AC-06.5).
3. **The test.** The matrix is the specification for the automated role × scope × access test (NFR-TST-003). Phase 7 turns each row into test cases.

## 8. Import, Sanitization and Privacy Architecture (ADR-003)

### 8.1 Where Sanitization Runs

D-041 prefers client-side sanitization and leaves the decision to Phase 4. **Decision: every file containing student rows is parsed and sanitized in the browser.**

| Criterion | Browser (chosen) | Server, in memory (SRS v1.4 wording) |
|---|---|---|
| Identifiers reach the server | **Never** | Yes, transiently |
| Leak channels to control | Browser memory only. The file already exists on the user's disk as the Canvas download, so no new copy is made. | Upload spooling, worker memory, swap, crash dumps, proxy buffers, error reporters, logs (AC-13.11, AC-13.12) |
| File-parsing attack surface on the server | None: no upload endpoint | ZIP and XML parsing on the server (NFR-SEC-004) |
| Trust | The server cannot verify row-level processing; it relies on the application's own browser code | The server sees rows |
| Logic duplication | None: row-level rules (R-02 classification, counting, attempt selection) exist only in the adapters; normalization and aggregation exist only in the engine | None |

**The trust limitation is acceptable.** An instructor can already submit any anonymous distribution through manual entry with a declaration (US-14), so a tampered browser gains nothing that the approved workflow does not already allow. The eligibility basis ("counted from a gradebook CSV" or "declared") is recorded and audited with the user (AS-07).

### 8.2 Pipeline

```mermaid
sequenceDiagram
  participant U as Instructor
  participant B as Browser (import adapter)
  participant S as Server (evidence module)
  U->>B: select Canvas file(s) + section/unit + declarations (D-086, D-089)
  B->>B: detect format by column signature; reject unknown, malformed, oversized
  B->>B: split by section; exclude Test Student and withdrawn; classify R-02
  B->>B: eligible count (gradebook rows) or declared count
  alt eligible < 5
    B->>S: withheld notice (unit, instrument names; no counts or scores)
    S->>S: write withheld record + audit
  else eligible ≥ 5
    B->>B: select attempts (D-089); pair maxima (§5.5); tabulate raw-score frequencies
    B->>B: drop identifiers and file contents from memory
    B->>S: POST preview (anonymous payload)
    S-->>B: normalized distributions, N, exclusions (engine); nothing stored
    U->>B: confirm
    B->>S: POST commit (same payload + declaration)
    S->>S: validate; check declaration ≥ max N; fingerprint; dedupe or revise; persist; audit
  end
```

**The anonymous evidence payload** is a versioned JSON schema, and the only way evidence enters the system. It is the "standardized internal representation" of spec §5.11.5. Per reporting unit, it carries:

- the instrument: name, source, external ID, mode, group-graded flag;
- the components, with maxima and minima;
- for each component, the raw-score frequencies and the exclusion counts by R-02 reason;
- the capped and floored counts;
- the eligibility basis and count;
- the attempt policy, if any;
- unmatched or declined items, with reasons.

It carries **no identifier, no row, no row order and no per-student linkage across components** (AC-13.3).

**Server-side safeguards:**

- **Schema validation.** The server rejects any payload with unexpected fields, rather than ignoring them, so identifiers cannot be smuggled in extra fields.
- **Small units.** The server refuses a payload that carries distributions for a unit whose eligible count is below 5, and logs only the refusal.
- **Consistency checks:** each component N ≤ eligible count (AC-14.4); maxima are positive (AC-17.3).
- **Logging.** Request bodies on evidence endpoints are never logged (NFR-SEC-006). The reverse proxy limits body size and does not log bodies.

**Browser-side safeguards:**

- file contents are held only in memory, never in browser storage, IndexedDB, a service worker cache or the URL;
- references are dropped after commit or cancel;
- no third-party scripts are loaded, enforced by the Content Security Policy;
- ZIP extraction for QTI files has size and ratio limits; XML is parsed with the browser's `DOMParser`, which does not resolve external entities.

**Other inputs use the same payload:**

- manual entry and the standardized anonymous CSV (US-14), also parsed in the browser;
- the bulk course and section CSVs, which contain no student data; for uniformity they are parsed in the browser into JSON rows.

The server therefore has **no file-upload endpoint at all**.

### 8.3 Adapters

One adapter per format, each a pure function from file bytes to a payload, with its own synthetic test fixtures:

- Gradebook CSV;
- Classic Quizzes Student Analysis, optionally with a QTI export;
- New Quizzes Student Analysis, with Item Analysis or a QTI export;
- Bulk Download Rubrics CSV;
- standardized anonymous CSV.

Formats stay provisional until confirmed with test-only files before Phase 7 (D-087). An unconfirmed adapter is disabled. Adding an LMS or format means adding an adapter; the engine and server are unchanged (spec §5.11.5).

### 8.4 SRS Alignment (PD-046, approved as D-093)

AC-13.11 and AC-13.12 described server-side processing. The owner accepted the rewording below (D-093), and it is applied in SRS v1.5.

- **AC-13.11 (SRS v1.5).** Files containing student rows are read, parsed, de-identified and checked for retention eligibility in the user's browser. The server exposes no endpoint that accepts an uploaded file. It accepts only anonymous evidence payloads, which contain no identifier, no row-level data and no row order, and it refuses a payload carrying distributions for a unit with fewer than 5 eligible students. The browser holds file contents only in memory, never in browser storage, and releases them after confirmation or cancellation.
- **AC-13.12 (SRS v1.5).** Given each of: a gradebook file for a section with 4 eligible students; an import abandoned by closing the browser during parsing; and an anonymous upload with no declaration, each seeded with synthetic identifiers and distinctive score values (for example, 7.3141), then afterwards none of the seeded identifiers appears in any request captured at the reverse proxy in a test environment. Nor does any seeded identifier, or any seeded value of the withheld sections, appear in the database, logs, error reports, other file stores or a backup taken afterwards.

## 9. Evidence Storage, Identity and Deduplication

**Storage model** (spec §5.13.1; D-004):

- each evidence version stores exact raw-score frequencies, (raw value, count), for one component in one reporting unit, together with:
  - the component's maximum and minimum at that version;
  - exclusion counts by reason;
  - capped and floored counts;
  - source and timestamp;
  - the rules applied (AC-17.5).
- Normalized values are **derived, not stored** (ADR-004). Because the raw values are stored, a future methodology version could normalize differently without re-importing.

**Evidence identity:**

- **Identity key:** (reporting unit, instrument identity, component identity, administration number), where:
  - *instrument identity* is (source, external ID) when the source supplies one, otherwise a user-confirmed key;
  - *administration number* is 1 unless the user explicitly declares a new administration (AC-16.2).
- **Fingerprint** (revised for REV-015 ARCH-001-03). SHA-256 over a canonical serialization of the **entire** sanitized payload for that unit and instrument. It is computed **on the server from the anonymous payload** (AC-16.3), and cannot identify students because no identifiers ever enter it.
  - **Canonical form:** sorted keys and component order; exact decimals as strings; no insignificant whitespace.
  - **Included:** every field that can affect a result, a retention decision or a disclosure. The payload schema marks each field as included or excluded, and a schema test fails if a new field has no marking. The included fields are:
    - instrument mode and group-graded flag;
    - component keys, maxima **and minima**;
    - raw-score frequencies;
    - exclusion counts by reason;
    - capped and floored counts;
    - the **eligibility basis and count**;
    - the attempt policy;
    - declined and unmatched items, with reasons;
    - the payload schema version.
  - **Excluded:** only transport metadata, namely the client timestamp and the request identifier.
- **Classification compares named field groups, not just the hash.** When the fingerprints differ, the server compares the groups below to classify the change. Only an identical fingerprint is a duplicate.

| Incoming payload, same identity | Result |
|---|---|
| Identical fingerprint | Exact duplicate: no change, and the user is told (AC-16.1) |
| Frequencies, exclusions, capped or floored counts, or attempt policy differ | **Score revision** proposed. On confirmation, a new version replaces the old one in current calculations (AC-16.2). |
| Components, maxima, minima, mode or group-graded flag differ | **Definition revision** proposed: a new version, with affected mappings flagged for review. Example: a rubric minimum changed from 0 to 1, with raw 2 and maximum 5, changes the normalized value from 2.00 to 1.25, so it is a definition revision, never a duplicate. |
| Only the eligibility basis or count differs | **Eligibility correction:** a new, audited declaration version for the unit. If the count falls below 5, the BR-R08 purge follows (§9.1). |
| Several groups differ | One revision covering all of them, listed for confirmation |

**Other cases:**

| Incoming payload | Result |
|---|---|
| New identity | New dataset |
| A declared new administration | New dataset with the next administration number |

Observation counts cannot inflate: each identity has exactly one current version, and resolution reads only that version, or the version bound at finalization.

### 9.1 Purge Protocol (BR-R08; ADR-009; revised for REV-015 – REV-019 and D-100)

A purge follows a correction showing that a unit has fewer than 5 eligible students.

**Rule 1: the ledger is at least as durable as every backup** (restated after D-099). Purged evidence can come back only through a database backup taken before the purge. A correction is therefore acknowledged as **recorded** once its purge `intent` is durably stored, and verified, **in every location that holds a database backup, including the host's local backup volume**. Wherever a pre-purge backup can be restored from, the `intent` that removes its evidence is there too (REV-017 ARCH-003-01).

**Rule 2: no backup leaves the host before the ledger does.** A database backup may be held at an off-server location only once that location holds every ledger record, verified through an authenticated channel. Either the server reads the record back, or the location returns a **receipt signed with its own key**, which the server checks (D-100).

- A hand-copied file cannot meet this. The manual "download and select" check of v0.8 is **withdrawn**, because it proved the selected bytes, not that they were off-server (ARCH-003-02).
- For the same reason, **database backups are not copied off-server by hand.** A pre-purge copy held without the ledger could resurrect purged evidence.

**Off-server location: the staging server, by pull (D-100).** The staging server is reachable only from inside DSU, so production cannot push to it; staging connects out to production instead.

| What | When | How |
|---|---|---|
| Ledger records and `head` | About every 15 minutes | Staging pulls new records over SSH and checks the chain **from each file's plaintext envelope, without decrypting anything** (below). It stores them append-only and writes a **receipt** back to production: the highest sequence number and file hash it holds, signed with staging's key |
| Database backups (MySQL and Authentik's PostgreSQL) | Nightly, **after** that session's ledger pull has succeeded | Staging pulls the encrypted dump files. If the ledger pull failed, no backup is pulled. |

- **Staging holds ciphertext only.** Dumps are encrypted to the owner's offline key; ledger payloads are encrypted with the ledger key (ADR-012). Staging holds neither key, never decrypts the files, and is never restored from them; its own data stays synthetic (D-095 as amended by D-100).
- **Retention on staging:** 14 nightly copies plus 12 monthly copies (D-140).
- **Staging's access to production is narrow:**
  - a dedicated account, accepted only from staging's address (`from=` in `authorized_keys` and a firewalld source rule);
  - one key with a forced read-only command (`rrsync -ro`), limited to the dump and ledger directories;
  - one key whose forced command only accepts a receipt, which production checks before storing it;
  - staging pins production's SSH host key, so it pulls only from the genuine server;
  - production holds no credential for staging, so a compromised production server cannot delete or alter the copies there;
  - **no standing credential lets staging write anything else to production.** Restores use a temporary restore key (below).

**Local-only mode, until the pull is working (D-099, D-100).** Backups do not block deployment. If the pull is not working at go-live, then until it is:

- database backups and the ledger both stay **on the host**. The ledger is on its own volume, and backups are on a local backup volume, which also holds a **ledger mirror**: a live copy of every ledger record and `head`, outside the dump files (Rule 1; REV-018 ARCH-004-04);
- a correction is acknowledged once its `intent` and `head` are fsynced to **both** the ledger volume and the mirror, and the mirror copy is read back and compared. If either write fails, the correction waits, held and unacknowledged;
- **why this is safe:** a host loss destroys the backups together with both ledger copies, so no surviving backup can bring purged evidence back; loss of the ledger volume alone leaves the backups with a mirror at least as current as every acknowledged correction; loss of the backup volume alone removes only the backups;
- **NFR-ARC-005 does not apply** during this period, by the owner's exception (D-100; SRS v1.6 AC-35.1). A host loss loses all data.

The mirror is kept in both modes; in pull mode it covers the single-volume case on production.

**Ledger records.** Each record is its own file, named `<sequence>-<purge-id>-<type>.rec`, and is never overwritten. Record types:

- `intent`: purge ID, unit ID, the dataset and version IDs to purge, the correction ID, the time;
- `committed`: purge ID, the time.

**Record format: a plaintext envelope around an encrypted payload** (REV-019 ARCH-005-01):

| Part | Contents | Readable by staging |
|---|---|---|
| Envelope (plaintext) | Format version; **sequence number**; record type; purge ID (a random identifier); **`prev_hash`**: the SHA-256 of the **entire previous record file**, envelope and payload | Yes |
| Payload (encrypted) | The record fields above, encrypted with the **ledger key** by authenticated encryption (AES-256-GCM), with the envelope as associated data | No |

- **The envelope exposes nothing new.** Its fields are already in the file name, and none identifies a course, section, program or person.
- **The hash covers the whole file.** Changing any byte of a record, including its ciphertext, changes its hash and breaks the next record's `prev_hash`.
- **The envelope is bound to the payload.** Decryption fails if the envelope was altered, so the key holder detects any tampering staging could not see.
- **`head`:** the latest sequence number and the SHA-256 of the latest record file; plaintext; the only file that is replaced.
- **The ledger key** is a symmetric key kept on the host with the other application keys and in the owner's offline recovery kit, so production can read its own ledger at every restart (ADR-012).

**What staging checks on every pull, without any key:**

1. the sequence numbers are contiguous from 1, and none is missing;
2. each file's `prev_hash` equals the SHA-256 of the previous file;
3. `head` names the highest sequence number and the hash of that file;
4. every record staging already holds is **byte-identical** to the copy on production. Records are append-only on staging; a changed or removed record is refused, the pull fails, and the Administrators are alerted.

If any check fails, staging issues no receipt and pulls no backups that night.

**What only the key holder checks:** that each payload decrypts and authenticates against its envelope. Production does this at every startup, and the rebuilt server does it at restore. A failure keeps users out (stage 3 below).

**Residual limit.** An attacker who controls production could write a new record whose envelope is valid but whose payload is garbage. Staging would accept it, and the key holder would reject it at the next startup or restore, so the system fails closed rather than serving evidence.

**Where the ledger lives:**

- the local ledger volume, outside the database backup set;
- the ledger mirror on the local backup volume (written and verified synchronously, never part of a dump);
- the staging server, by pull (D-100).

**Receipts.** A receipt states the highest sequence number and record-file hash that staging holds and has checked as above, and the time, signed with staging's private key. It claims only what staging can check: a complete, unaltered chain of files. It does not claim that the payloads decrypt. Production keeps staging's public key and accepts a receipt only if the signature is valid and the sequence number and hash match its own chain. A receipt covers every record up to that sequence number.

The database records each applied purge ID in `purges_applied`.

#### Write sequence

| Step | Action | If it fails or the system crashes here |
|---|---|---|
| 1 | The user confirms the correction. The server writes the `intent` record to the ledger volume and the mirror (fsync). It places a **provisional hold** on the unit, which is excluded from every result and readable by no one, and records the correction as **awaiting off-server confirmation**. The user sees: "Not yet recorded. The section is hidden, but the correction is protected only once the off-server copy is confirmed, normally within 15 minutes." | Nothing has been acknowledged. On restart, a held correction waits for step 2. |
| 2 | Staging's next ledger pull collects the `intent` and `head` and returns a signed receipt. The server **waits for a valid receipt covering the `intent`'s sequence number**. (In local-only mode, this step is skipped.) | The correction stays awaiting confirmation and the unit stays on hold. The submitter's and Administrators' task lists show it, and Administrators are alerted when it is not confirmed within one hour. |
| 3 | **Recorded.** The correction is marked recorded and the user is told so. In the same transaction, the purge runs: evidence versions and derived statistics are deleted, the withheld record is added, affected snapshots are reissued (AC-16.6), and the purge ID is inserted into `purges_applied`. | Replay completes it from the `intent` |
| 4 | Write the `committed` record and `head` locally; staging collects them on its next pull | Harmless: replay sees the purge ID in `purges_applied` |

**When staging cannot pull** (staging down, network blocked):

- corrections stay *awaiting confirmation*, held locally, and are **not** acknowledged as recorded;
- no manual path substitutes for step 2;
- nightly dumps continue on the local backup volume; **no database backup is copied off-server by hand** (Rule 2; REV-018 ARCH-004-03);
- every backup path therefore either delivers and verifies the ledger first, or keeps the backup on the host.

**Why a backup on staging never lacks an acknowledged purge.** Suppose staging holds a backup taken before a purge. If the correction was acknowledged, a receipt had shown that staging held its `intent`, so the `intent` is there too. If staging does not yet hold the `intent`, there was no such receipt, so the correction has not been acknowledged.

#### Replay and the restore gate (fail closed)

Replay runs at every startup, before the system accepts users (AC-35.2). It works in four stages.

**1. Assemble the ledger.** Replay combines the records from every available location: the ledger volume, the mirror and, after a restore, the ledger delivered by staging. Records present in one location and missing from another are combined; two different records with the same sequence number stop the system.

**2. Check that the set is complete:**

- the sequence numbers are contiguous from 1;
- each record's `prev_hash` matches the hash of the previous file, and every payload decrypts and authenticates against its envelope;
- the highest record matches the most recent authoritative `head`: after a restore in pull mode, the `head` **signed by staging after the restore began** (below); otherwise the local `head` files.

**3. Decide whether users can be admitted:**

| Situation | Result |
|---|---|
| **After a restore** (the restore script sets a restore marker with its start time) | **Pull mode:** users are admitted only after staging has delivered its complete ledger with a `head` signed **later than the restore marker**, and the completeness check passes. A signature from before the restore cannot be replayed, so an older copy cannot open the system. **Local-only mode:** the ledger volume or, if it is lost, the mirror must pass the check. **Otherwise users are not admitted.** |
| **Normal restart** (no restore marker) | Users are admitted if the local ledger passes its own chain check. |

**4. Complete every unapplied purge.** For each `intent` whose purge ID is not in `purges_applied`, replay places the unit on hold and performs step 3. This is idempotent, and it rolls forward, never back: an `intent` exists only for a confirmed correction, and keeping the evidence would breach BR-R07.

**No manually supplied ledger can open the system** (REV-018 ARCH-004-02). The `--ledger-dir` restore of v0.9 is **withdrawn**: a folder placed by hand carries its own `head`, and nothing independent of it shows that it is current. Only a `head` freshly signed by staging, or the local copies in local-only mode, is accepted.

#### Restore after production is lost

**Restore access** (REV-019 ARCH-005-02). Pushing to production is never a standing permission. For a restore, the operator creates a **temporary restore key**:

| Property | Setting |
|---|---|
| Where it is made | A new key pair generated on staging by the restore script at the start of each restore. Only the public key leaves staging. |
| How production learns it | The operator adds the public key to a dedicated `restore` account on the rebuilt server, using their own administrator shell access. Copying a public key by hand is safe; it grants nothing until it is installed. |
| What it allows | One forced command, `rrsync -wo /srv/restore-inbox`: **write-only**, to one empty inbox directory. No shell, no forwarding, no reads, no other path. |
| Who may use it | Staging's address only (`from=` and the firewalld source rule) |
| How long | `expiry-time` in `authorized_keys`, 7 days, which covers the 1-week RTO |
| Removal | The production restore script deletes the key and empties the inbox when the restore completes. If it does not, the expiry still ends it. The restore script on staging also deletes its private key. |

**Steps:**

1. The operator rebuilds production: Compose files, and the keys from the offline recovery kit (the owner's backup key, the ledger key, the keyring, and staging's receipt public key).
2. **On staging**, the operator starts the restore script, which creates the restore key and prints its public key. The operator installs it on production as above.
3. The script pushes the chosen encrypted dumps, every ledger record and a `head` **signed by staging at that moment** into the inbox.
4. **On production**, the operator runs the restore script. It checks staging's signature and that the signed `head` is later than the restore marker, decrypts and restores the dumps with the owner's key, checks and decrypts every ledger record with the ledger key, replays, and admits users only when the gate in stage 3 passes.
5. The operator reinstalls staging's normal pull and receipt keys, and pulls resume. The temporary key is removed.

If staging is unavailable, the system stays closed (§20). A restore after a local failure, without host loss, uses the local dumps, and in pull mode still waits for staging's freshly signed `head`.

| When production is lost | What a restore from a pre-correction backup does |
|---|---|
| After step 2 (the correction was acknowledged) | Staging holds the `intent`, as its receipt showed. The gate requires staging's complete ledger, and replay purges the unit before any user is admitted. **The evidence is never served.** |
| Before step 2 completes | The correction was **never acknowledged**: the user was shown that it was not yet recorded, and it was on the task lists and in the Administrator alert. The system holds the evidence as of the backup date, as if the correction had not been entered. It must be entered again. |

**Residual risk.** In the second case, the information exists only in the user's knowledge, and the system has said so. No design can preserve information the host never succeeded in storing elsewhere. The window is normally under 15 minutes, and the hold, the task-list entries and the alert make an outage visible.

#### Verification (Phase 8; drills in Phase 9)

- simulated crashes after each step;
- production lost before and after step 2, with a restore from a pre-correction backup;
- a deliberately missing record; an older but internally consistent ledger placed on the host after a later purge; a `head` signed by staging before the restore marker: users stay blocked (ARCH-004-02);
- **on staging, without decrypting any record** (ARCH-005-01): a missing record, altered ciphertext, a mismatched `prev_hash`, a mismatched `head`, and a changed copy of a record staging already holds are each rejected, no receipt is issued and no backups are pulled;
- a record with a valid envelope but a payload that fails authentication: production refuses to admit users at startup or restore;
- staging unavailable at restore: users stay blocked;
- a forged or mismatched receipt: rejected, and the correction stays awaiting confirmation;
- a failed ledger pull: that night's backups are not pulled;
- loss of the ledger volume with the backup volume intact: a restore replays the mirror and removes the evidence before users are admitted, within the RTO (ARCH-004-04);
- staging's account cannot read outside the dump and ledger directories, and production holds no credential that can delete staging's copies;
- a restore after simulated production loss on an arbitrary day after the pull is working, within 1 week, **using only the documented credentials**: the temporary restore key can write only to the inbox, cannot read, expires, and is removed afterwards (AC-35.1; ARCH-004-01; ARCH-005-02).

## 10. Calculation and Statistics Architecture

### 10.1 One Aggregation Primitive (ADR-005; SIMP-03)

Every level uses the same calculation over a different evidence set:

```
attain(E) where E = a set of distinct evidence versions
  for each version v in E:
      for each (raw, count) in v.frequencies:
          x = normalize(raw, v.max, v.min)      -- exact Fraction, capped to [0, 5] (BR-R01)
          dist[x] += count
  N = Σ counts;  T = Σ x·count;  attainment = T / N (exact)  -- undefined when N = 0 (MR-10)
  return (N, T, dist)
```

Section CLO, course CLO, PLO and accreditation results differ only in **which E** the `resolution` module supplies (§10.2). Statistics are pure functions of `dist`:

| Statistic | Computation |
|---|---|
| Mean | T/N |
| Population SD | Exact variance as a fraction; the square root with `decimal` at 34 significant digits |
| Type-7 quantiles | Exact rational interpolation (MR-30) |
| % at or above threshold | Exact comparison (BR-R10) |
| Displayed values | Rounded half-up to 2 decimals only at presentation |

The pooled distribution's mean equals the official attainment **by construction**, because both are computed from the same `dist`.

### 10.2 Distinct-Evidence Resolution

E(o) for an outcome, scope and period is a **set of evidence-version identifiers**, formed as a union with set semantics. A dataset reached through several mapping paths therefore appears once (BR-R04).

For a PLO *p* of program *g* in period *P*, the path is: section → evidence version → component → (component→CLO mapping) → CLO → (CLO→PLO mapping of *g*) → *p*. Each section in E(o) must meet all of these conditions:

- it is in a term of *P*;
- it is **finalized**, and the version used is the one bound at finalization (BR-R05);
- its course is in *g*'s curriculum, effective in the section's term;
- each mapping on the path is effective at the term's sequence, and confirmed where required (BR-R14).

In addition:

- **Evidence type:** only direct evidence counts (D-028).
- **Duplicates:** the result is `SELECT DISTINCT evidence_version_id` over the path join.

Phase 5 supplies the SQL and the indexes. Course CLO attainment, accreditation outcomes and preliminary previews use the same query, with different end points and status filters.

**Performance (NFR-PRF-002).** At pilot scale, one term has roughly 60 sections × 10 components × about 20 distinct raw values, about 12,000 frequency rows. Ten years is about 240,000 rows. Resolution is an indexed join returning version identifiers. Aggregation reads only the frequency rows of those versions. Both are well within the targets in §15.

### 10.3 Dynamic, Persisted or Cached

| Option | Assessment |
|---|---|
| Calculate on demand | Always consistent with current data. Cheap at this scale. **Chosen for preliminary results and previews.** |
| Persist finalized results | Required: finalized results are authoritative snapshots (D-055). **Chosen for program report snapshots.** |
| Materialized or incremental results | Must be invalidated on every mapping, version or setting change. Complexity without need at this scale. **Rejected for the MVP.** |
| Result cache | Same invalidation problem. **Deferred:** added only if the Phase 8 load test misses §15, keyed on the version manifest so it can never be stale. |

### 10.4 Snapshots and Reproducibility

Finalizing a program report (US-28) stores:

- **the report model**, with exact values serialized as rational strings, for example "177/45";
- **a manifest** recording:
  - the period's terms;
  - the sections and the evidence versions bound at finalization;
  - the mapping and outcome versions;
  - the methodology version;
  - **the values themselves**, not only their identifiers: every target, threshold and category boundary used, and each component's maximum, minimum and mode.

**Reproduction** re-runs resolution and the engine against the manifest and must match exactly (AC-28.2). This is a standing automated test.

**Why values are copied.** Copying them into the manifest means reproduction never depends on a mutable row (REV-015 ARCH-001-02). It is also guarded by the versioning rule in §14: any change to such a value creates a new version.

**Reissue under BR-R08** writes a new snapshot without the purged unit, adds the audited note, and deletes the original (AC-16.6).

## 11. Reporting Architecture

The pipeline is:

1. **Report builder.** Assembles the section, course or program model from engine results, with the coverage, diagnostic, contribution and target comparisons defined in M-1.0. Configured thresholds are recorded with each result (MR-40).
2. **Visibility filter (BR-R09).** **One function, applied to every report model before serialization**, for the UI, the API and exports alike:
   - it classifies the viewer as full-detail or restricted for each unit;
   - for restricted viewers, it suppresses units below 5 observations, applies complementary suppression across disjoint units, and replaces values with labels;
   - for full-detail viewers, it adds badges.

   No serializer can bypass it.
3. **Serializers:**
   - JSON for the UI;
   - the export package: a Markdown report and CSV files (R-06), with formula neutralization (AC-33.3) and labels for preliminary and restricted content (AC-33.2, AC-31.4).
4. **Charts** are rendered in the browser from the filtered JSON. Each has an accessible data-table alternative (AC-29.3).

**Findings** reference a result or report version identifier, so they stay linked after revisions (AC-32.2).

## 12. Authentication Architecture (ADR-007)

### 12.1 Sessions and Local Accounts

- **Sessions are server-side.** Sessions are stored in the database with an opaque, random cookie. Each records the authentication method, so per-method termination is possible (AC-02.9, AC-02.10). Deactivation, password change or method disablement deletes the affected sessions (AC-01.4, AC-02.8).
- **Cookie and timeouts:**
  - the cookie is `Secure`, `HttpOnly` and `SameSite=Lax`, scoped to the application's host;
  - timeouts: idle 30 minutes, absolute 12 hours (approved, D-093).
- **CSRF:** a per-session token in a header, required for every state-changing request, in addition to SameSite.
- **Local accounts:**
  - passwords are hashed with Argon2id (NFR-SEC-007);
  - minimum length 12, with no composition rules;
  - a breached and common password check against an **offline list** bundled with the application, so no external service is called and nothing leaves the server;
  - throttling and temporary lockout, with responses that do not reveal whether an account exists (AC-02.3).
- **Administrator TOTP** (AC-02.4): TOTP secrets are encrypted at the application level with a key held outside the database.
- **Break-glass:** one documented local Administrator account remains when local login is disabled globally (AC-02.7).

### 12.2 OIDC

- **Flow:** Authlib, authorization code with PKCE, `state` and `nonce`, and a confidential client. The ID token's signature, issuer, audience and expiry are verified.
- **Linking:** account linking follows AC-02.5 and AC-02.11. There is no self-registration (AC-01.5).
- **Administrator MFA claim check** (D-078, D-079). For a user holding the Administrator role, sign-in is accepted only if one of these holds:
  - `amr` contains `mfa`;
  - `acr` equals a configured value on an explicit allow-list.

  Otherwise the sign-in is refused and audited. There is no fallback.

**Phase 4 finding on the provider (D-078).** Authentik's source code (main branch, read 2026-11-29) was checked; see Appendix A:

- **`amr`:**
  - a password stage followed by an authenticator validation stage (TOTP, WebAuthn and others) yields `amr = ["pwd", "mfa"]`;
  - a password-only login yields `["pwd"]`.
- **`acr`:** Authentik emits the **same default value for every login** (`goauthentik.io/providers/oauth2/default`), whether or not a second factor was used.

**Consequences:**

- the check can rely on `amr` containing `mfa`;
- the `acr` allow-list **must not contain Authentik's default value**, or a password-only Administrator login would pass. The application refuses to start with that value configured;
- the deployment demonstration (AC-02.12) confirms both points against the installed Authentik version, because the finding comes from source code, not a live token.

## 13. Authorization Architecture (ADR-008)

- **One decision function:** `authorize(user, action, resource) → allow | deny`, in the `access` module. It is called by a decorator on every API operation. An operation without a declared action fails a CI check (deny by default, AC-03.4).
- **Scope resolution happens at access time.** The resource's position in the organization (section → course → owning unit; course → curriculum programs → units) is resolved and compared with the user's role assignments. A department scope therefore covers programs added later (AC-03.5).
- **Queries are filtered in the same place.** List endpoints apply the same policy as a query predicate. A user cannot see that an inaccessible resource exists (AC-03.1).
- **The viewer class** (full-detail or restricted) is computed by the same module and consumed by the visibility filter (§11).
- **Workflow authority** (BR-R15, D-076) is part of the policy:
  - finalize: R, not the submitter, and not pending assignment;
  - Administrator fallback: when no eligible Director can act;
  - reopen: R or Administrator.

## 14. Historical Data and Versioning (ADR-006)

| Item | Strategy |
|---|---|
| PLOs, CLOs, mappings, component definitions, targets and settings | Immutable versions, effective from a term sequence (BR-R06). Revisions create new versions. Replacements create new outcomes (BR-R14). **Edited in place**, with an audit record, only for corrections to **descriptive fields that cannot change any result**: titles, descriptions and wording or formatting (D-032). **Every change to a result-affecting field creates a new version, even when the user classifies it as a correction.** Result-affecting fields are: targets, thresholds and category boundaries; mapping existence; effective terms; selection mode; component maxima and minima; status; and the confirmation state of mappings. The data layer enforces this: result-affecting columns of a version are immutable once the version exists (REV-015 ARCH-001-02). |
| Evidence | Immutable versions; the current version replaces the previous one only through the revision flow; finalized versions are never changed |
| Sections | Bound at finalization to the outcome, mapping and evidence versions in effect (AC-11.6) |
| Organizational units and names | Simple change history, without effective dating (SIMP-04) |
| Finalized program results | Snapshots with manifests (§10.4) |
| Deletions | Records used in finalized results are deactivated, not deleted. Only the BR-R08 privacy purge deletes evidence. |

## 15. Performance Targets (NFR-PRF-001, NFR-PRF-002)

Proposed targets, at 20 concurrent users with 60 sections × 10 years of synthetic evidence. Phase 8 load-tests them.

| Operation | Target (95th percentile) |
|---|---|
| Ordinary API reads and writes | ≤ 1 s |
| Import preview and commit (server part) | ≤ 2 s |
| Section or course report, one term | ≤ 2 s |
| Program report, one term, all PLOs (includes distinct-evidence resolution, NFR-PRF-002) | ≤ 3 s |
| Program report, ten-year multi-term period (post-MVP) | ≤ 10 s |
| Program report finalization, including snapshot and reproduction check | ≤ 30 s |

## 16. API Design (ADR-011)

**Conventions:**

- REST and JSON, under `/api/v1`, with OpenAPI 3.1 generated from the code and published to authenticated users.
- The app is served **same-origin**: the reverse proxy serves the built single-page app and the API on one host, so no CORS configuration is needed.
- Errors are RFC 9457 problem details. A 403 never discloses whether a resource exists.
- Editable resources carry a `version`. Updates require `If-Match` (optimistic concurrency), and a conflict returns 412.
- Lists are paginated with filters. There is no unbounded list.
- State changes that are workflow transitions are explicit actions, for example `POST …/submit`, rather than field edits.

**Representative resources:**

| Area | Endpoints |
|---|---|
| Session | `POST /auth/login`, `POST /auth/totp`, `GET /auth/oidc/start`, `GET /auth/oidc/callback`, `POST /auth/logout` |
| Administration | `/users`, `/users/{id}/roles`, `/users/{id}/identities`, `/org-units`, `/programs`, `/terms`, `/periods`, `/frameworks`, `/settings` |
| Curriculum | `/courses`, `/courses/{id}/curriculum`, `/courses/{id}/clos`, `/programs/{id}/plos`, `/programs/{id}/clo-mappings`, `/programs/{id}/outcome-mappings` |
| Sections | `/sections`, `/sections/{id}/instructors`, `/section-groups`, `POST /sections:bulk` (JSON rows) |
| Evidence | `/sections/{id}/instruments`, `POST /sections/{id}/evidence:preview`, `POST /sections/{id}/evidence` (commit), `POST /sections/{id}/withheld`, `GET /sections/{id}/evidence/{datasetId}/versions` |
| Mapping | `/sections/{id}/component-mappings`, `POST /sections/{id}/component-mappings:copy` (US-19) |
| Workflow | `POST /sections/{id}/assessment:submit`, `:return`, `:finalize`, `:reopen`, `:reassign`; `GET /tasks` |
| Reports | `GET /reports/sections/{id}`, `/reports/courses/{id}?term=`, `/reports/programs/{id}?period=`, `POST /reports/programs/{id}:finalize`, `GET /snapshots/{id}` |
| Findings and export | `/findings`, `GET /exports/programs/{id}?period=` (ZIP of Markdown and CSV) |
| Audit | `GET /audit` (Administrators) |

The full specification is generated in Phase 7. These endpoints define its shape.

## 17. Deployment Architecture (ADR-010, ADR-012)

The environment is set by the owner (D-094):

- **Host:** Red Hat Enterprise Linux.
- **Containers:** the application and all its components run in Docker containers.
- **TLS:** the owner's domain and TLS certificate, behind an nginx reverse proxy.
- **Encryption:** no disk encryption from the tenancy.
- **Authentik:** runs on the same physical server for now.

```mermaid
flowchart TB
  subgraph Host["RHEL server (Docker Engine, SELinux enforcing, firewalld: 443 only)"]
    subgraph Edge["compose project: edge"]
      NGX["nginx<br/>TLS (owner's certificate), HSTS, CSP,<br/>body limits, no body logging"]
    end
    subgraph AppP["compose project: assessment"]
      APP["app: gunicorn + Flask<br/>(API + built SPA)"]
      DB[("mysql:8.4<br/>InnoDB encryption at rest")]
      KR[["keyring volume"]]
      LED[["purge-ledger volume"]]
      BK["backup: scheduled container<br/>(dump → encrypt → local backup volume)"]
      MIG["migrate: one-shot container"]
      APP --> DB
      DB --- KR
      APP --> LED
      BK --> DB
      MIG --> DB
    end
    subgraph AuthP["compose project: authentik"]
      AKS["authentik server + worker"]
      AKDB[("authentik PostgreSQL")]
      AKS --> AKDB
    end
    NGX -->|"https://&lt;domain&gt;/"| APP
    NGX -->|"https://&lt;domain&gt;/auth/"| AKS
    APP -->|"OIDC via nginx: https://&lt;domain&gt;/auth/"| NGX
  end
  USERS["Users' browsers"] -->|HTTPS 443| NGX
  STG[("Staging server, inside DSU (D-100)<br/>encrypted backups + ledger copy")]
  STG -->|"SSH pull: ledger ~15 min, dumps nightly;<br/>signed receipt back"| BK
```

### 17.1 Containers

**Projects.** Three Compose projects share one external Docker network:

| Project | Contents |
|---|---|
| `edge` | nginx only |
| `assessment` | This application. Containers:<br/>- `app` (gunicorn and Flask, also serving the built single-page app);<br/>- `mysql` (MySQL 8.4);<br/>- `backup` (a small scheduler image that dumps and encrypts to the local backup volume, from which staging pulls the files; everything stays in containers, as the owner requires);<br/>- `migrate` (a one-shot Alembic run before each start). |
| `authentik` | Authentik's server and worker, with Authentik's own PostgreSQL. Authentik requires PostgreSQL, so it is used **only by Authentik**, never by this application. Some Authentik versions also need Redis, which is added if so. |

Separate projects let the application and Authentik be upgraded, backed up and restored independently.

**Docker on RHEL:**

- RHEL ships Podman, not Docker. Docker Engine is installed from Docker's official RHEL repository.
- SELinux stays **enforcing**. Bind mounts use `:Z` labels.
- firewalld exposes only port 443, plus SSH for the operator.

**Networks:**

- each project has an internal network; MySQL and PostgreSQL are never published;
- only nginx joins the shared `edge` network with the `app` and `authentik` server containers.

**Hardening:**

- containers run as non-root, with read-only root file systems where possible;
- core dumps are disabled, and no-new-privileges is set;
- the application database account has `INSERT` and `SELECT` only on the audit table (AC-34.2).

### 17.2 TLS and Hostnames

**Production:**

- nginx terminates TLS with the owner's certificate on **one hostname, `pemacs.app`** (D-096, D-098);
- it routes by path:
  - `https://pemacs.app/` to the application;
  - `https://pemacs.app/auth/` to Authentik, which is configured to run under that path (`AUTHENTIK_WEB__PATH=/auth/`, supported by current Authentik releases; its static-file routing is checked on staging). nginx redirects `/auth` to `/auth/`;
- HSTS is enabled; HTTP redirects to HTTPS.
- **Staging** mirrors this on `staging.pemacs.app`, with the wildcard certificate `*.pemacs.app` (D-097): the application at `/` and Authentik at `/auth/`.

**Shared origin (corrected for REV-015 ARCH-001-04).** With one hostname, the application and Authentik share a browser origin, and **nothing in the browser separates them**:

- a script running on any Authentik page, through a flaw in Authentik, could call the application's API with the signed-in user's session;
- it could read the CSRF token the application issues, and act as that user;
- the reverse is also possible.

The measures listed in v0.5 (a distinct `__Host-` cookie, the application's CSP, no user-supplied HTML, patched Authentik) **reduce the chance of such a flaw, but they do not create a boundary**. v0.5 was wrong to present them as isolation.

**Decision (D-098): the single hostname is kept, and the shared-origin risk is accepted.** A separate subdomain was proposed (Q-73 (b)). The owner chose to host Authentik at `https://pemacs.app/auth`, so:

- **The accepted residual risk.** A script flaw on either the application's or Authentik's pages could act on the other with the signed-in user's session. The measures above lower the likelihood but are not a boundary.
- **A deployment test of the actual trust boundary** runs on staging before production go-live and after each Authentik upgrade:
  1. a test script, injected into an Authentik page in the staging environment only, attempts an authenticated call to the application's API;
  2. the result is recorded honestly. It is expected to succeed, because no browser boundary exists. This documents the risk rather than claiming isolation.
  3. the same test confirms that the application's CSP blocks inline and third-party scripts on the application's own pages.
- **Additional likelihood controls:**
  - Authentik is kept on supported, patched releases;
  - the Authentik admin interface is reachable only to Administrators;
  - nginx applies a restrictive CSP to `/auth/` where Authentik's pages allow it.
- **Separation stays possible later.** Moving Authentik to `auth.pemacs.app`, which the wildcard certificate covers, gives a real boundary with only a DNS entry and a routing change.

**The application reaches Authentik at its public issuer URL**, `https://pemacs.app/auth/application/o/<app-slug>/`:

- Inside Docker, that name resolves to nginx on the shared network, through a network alias. Traffic stays on the host, and TLS is verified normally.
- The OIDC issuer the browser sees and the one the application validates are therefore identical, as OIDC requires.
- **TLS verification is never disabled.**

**Staging server.** The staging server is internal, reachable only from the DSU network (D-095). The owner proposed a self-signed certificate. Better options, in order of preference:

1. **Reuse the owner's certificate** on a subdomain such as `staging.<domain>`, if it is a wildcard. There is no browser warning, and the configuration is the same as production. Internal DNS points the name at the staging server.
2. **A certificate from DSU's internal certificate authority,** if DSU IT runs one. DSU-managed computers usually trust it already, which suits an internal-only server.
3. **Let's Encrypt with a DNS-01 challenge** for `staging.<domain>`. The server does not need to be reachable from the internet; only a DNS TXT record is published, which needs an API at the domain's DNS host. The certificate is free and renews automatically.
4. **A private certificate authority** (for example `step-ca` or `mkcert`). Its root is installed in testers' browsers and mounted into the `app` container, so the OIDC calls to Authentik verify.

**A bare self-signed certificate is not recommended:** browsers warn on every visit, and it tempts turning TLS verification off. **HTTP-01 Let's Encrypt cannot work** on a server that is unreachable from the internet.

**Decision (D-097): option 1.** DSU IT will not issue a test certificate, so staging uses the owner's **wildcard certificate** (`*.<domain>`) under a name such as `staging.<domain>`. This needs:

- **the certificate itself to be a wildcard.** If the owner's current certificate covers only one name, a wildcard certificate is obtained from the same provider before staging is set up;
- **an internal DNS entry** pointing `staging.<domain>` at the staging server. No public DNS record is needed;
- **the private key copied to staging securely** (root-only, never committed), and replaced on both servers at each renewal.

Production keeps using `https://<domain>/` with the same certificate. A wildcard covers `staging.<domain>` but **not** the bare `<domain>` unless the certificate also lists it; most wildcard certificates include both names.

### 17.2a Environments (D-095)

| | Development | Staging | Production |
|---|---|---|---|
| Where | The owner's laptop | An internal DSU server, reachable only from the DSU network or VPN | The DSU cloud server (RHEL) |
| Data | Synthetic only | **Synthetic only** in the staging application; production backups held only as ciphertext (D-100) | Real anonymous evidence |
| Containers | The same Compose projects, with a development override file | The same Compose files as production | Compose files (§17.1) |
| TLS | **None.** The app is served at `http://localhost`, which browsers treat as a secure context | As production, with the certificate from §17.2 | The owner's certificate |
| Authentik | A local container at `http://localhost:<port>`, with test accounts | Its own Authentik container on the staging server, reachable internally | Co-located Authentik (§17.1) |
| Encryption at rest; off-server backups | Off (synthetic data) | On, to rehearse production. **Also stores production's encrypted backups and ledger copy**, pulled from production, never decrypted or restored on staging (D-100) | On; copies pulled by staging (ADR-012, ADR-009) |
| Purpose | Development; automated tests (pytest, Vitest, Playwright) | Deployment rehearsal; restore drills (AC-35.1); the MFA-claim demonstration (AC-02.12); usability tests with synthetic data | Operation |

**Rules that keep development safe and close to production:**

- **Plain HTTP is allowed only in the development configuration,** and only for `localhost`.
  - The production and staging configurations refuse to start with plain HTTP, an `http://` OIDC issuer, non-`Secure` cookies or disabled TLS verification.
  - Every relaxation lives in one development override file, never in shared code.
- **Browser engines.** Chromium and Firefox accept `Secure` cookies on `http://localhost`. Safari's handling has varied, so automated end-to-end tests run on Chromium and Firefox in development. Safari is tested on staging over HTTPS.
- **Processor architecture.** A laptop with an Apple-silicon (ARM) processor and an x86-64 RHEL server need images built for both architectures (`docker buildx`), or built on the server. The project's images are built multi-architecture, so the same image tag runs in all three environments.
- **No real data.** No real Canvas export is ever used on the laptop or staging (`CLAUDE.md`, D-016, D-087). Test-only files from D-087 may be used in both. The encrypted production backups held on staging (D-100) are not data in this sense: staging has no key to read them, and they are never restored there.

### 17.3 Encryption at Rest (ADR-012)

The tenancy has no disk encryption. The data at rest contains **no student identifiers** (ADR-003), but it does hold:

- anonymous evidence;
- account data and password hashes;
- TOTP secrets;
- the audit trail.

NFR-SEC-002 still requires encryption at rest.

| Layer | Mechanism |
|---|---|
| Application database | **MySQL InnoDB data-at-rest encryption:** `default_table_encryption=ON`, with redo and undo log encryption. **The binary log is off** (D-103): there is no replication, backups are nightly dumps, and a binary log would keep copies of purged evidence (`DATABASE_DESIGN.md` §12.2). The keyring component file sits on a separate `keyring` volume (ADR-012). |
| Sensitive fields | TOTP secrets and the OIDC client secret are additionally encrypted by the application, with a key from the environment file |
| Backups | Encrypted to a public key whose private key the owner keeps offline. A stolen backup is unreadable on its own. |
| Authentik's PostgreSQL | **Approved (D-098; REV-015 ARCH-001-01):** a **LUKS-encrypted volume** holding Authentik's PostgreSQL data. Standard PostgreSQL has no built-in table encryption, and Authentik's live database holds identities, sessions and MFA enrolment, so encrypted backups alone do not meet NFR-SEC-002 (v0.5 was wrong to leave it to host access controls). Details below. |
| Purge ledger | Holds only non-identifying identifiers. Each record's payload is encrypted with a symmetric ledger key (AES-256-GCM) kept on the host and in the offline recovery kit; a plaintext envelope carries only the sequence number, type, purge ID and previous-record hash, so staging can check the chain (§9.1; REV-019). |

**Key placement trade-off.** The owner chose **A**, because unattended restarts are required (D-096):

| | A. Key file on the host (**chosen**) | B. Operator-supplied at startup |
|---|---|---|
| Where the key is | A root-only keyring volume | Entered by the operator after each restart; never on disk |
| Protects against | Copies of the database volume or of tenancy snapshots that do not include the keyring volume; stolen backups | Copies or snapshots of the whole disk |
| Restarts | Unattended restarts and reboots work | Every reboot needs the operator, so an unplanned reboot leaves the system down until they act (still within RTO) |

**Encrypted volume for Authentik (approved, D-098):**

- **What it is:** a file-backed LUKS2 container on the host, for example `/srv/crypt/authentik.img`, opened as `/dev/mapper/authentik` and mounted at the path used by Authentik's PostgreSQL volume.
- **Unlocking, consistent with key option A (D-096):**
  - a systemd unit opens it at boot with a root-only key file kept **outside** the image file, before Docker starts;
  - restarts stay unattended.
- **What it protects:** a detached copy of the image file, such as a tenancy snapshot of that file or a copied volume, is unreadable without the key file.
- **The cost:** LUKS runs on the host, not in a container, because the kernel performs the encryption. It is a small, one-time piece of host setup, documented in the operator guide, and every application component still runs in Docker.
- **Rejected alternatives:**
  - an encrypted file system inside a privileged container (gocryptfs/FUSE), because it weakens container isolation;
  - Percona's PostgreSQL distribution with the `pg_tde` extension, because Authentik is not documented against it, which adds an upgrade risk.
- **Verification:** a copy of the image file, opened without the key file, shows no readable PostgreSQL data. Restarting the host brings Authentik up unattended.

**Possible simplification.** The same LUKS mechanism could hold MySQL's data too, replacing InnoDB encryption with a single mechanism. It is not proposed: InnoDB encryption already meets NFR-SEC-002 for MySQL inside Docker, as the owner preferred.

### 17.4 Operations

**Configuration and secrets.** A root-only environment file per Compose project, or Docker secrets, holds:

- the database passwords;
- the session and field-encryption keys;
- the OIDC client secret;
- the backup public key.

**Backups (D-099, D-100).** Backups do **not** block deployment.

- **Nightly dumps.** The `backup` container takes a nightly, encrypted, consistent dump of MySQL and of Authentik's PostgreSQL to a **local backup volume**, with 14 daily copies kept. Each file is encrypted to the owner's offline public key before it is written.
- **Off-server copies: the staging server pulls them** (D-100). Staging connects to production over SSH, pulls the purge ledger about every 15 minutes and the nightly dumps after a successful ledger pull, and keeps 14 nightly and several monthly copies (§9.1). It holds ciphertext only and never decrypts it.
- **Recovery objective.** With the pull working, at most about a day of data is lost and NFR-ARC-005 (RPO 4 months, RTO 1 week) is met. If the pull is not working at go-live, the owner's exception applies until it is (D-100; AC-35.1): a host loss in that period loses all data.
- **Prerequisites, checked during staging setup:**
  - staging can open SSH connections to production (confirmed possible by the owner, D-100; DSU IT may need to allow staging's address);
  - production's firewall accepts SSH from staging's address;
  - enough disk on staging for the retained copies.
- **OneDrive** (D-096 (a), D-097 (a)) is **superseded** by the staging pull and is not used. The rclone token risk and the tenant-approval dependency fall away with it.

**Restore** (AC-35.1, AC-35.2):

- after a local failure: a documented script restores a local dump, starts the stack, and **replays the purge ledger before accepting users**;
- after production is lost: the operator rebuilds production, installs a temporary write-only restore key, and runs the restore script **on staging**, which pushes the dump and the current ledger with a freshly signed `head` into an inbox; the production restore script completes it (§9.1);
- drilled on the staging server with synthetic data, and the off-server path drilled against a scratch production-like host (AC-35.1).

**Upgrades:**

- each release is a new image tag; `migrate` runs before `app` starts;
- rollback means restoring the pre-upgrade backup and the previous tag;
- Authentik is upgraded separately, followed by the D-078 MFA-claim demonstration (AC-02.12).

**Shared-server risk.** Authentik and the application share one host, so one host compromise or outage affects both:

- an Authentik outage blocks OIDC sign-in; local accounts and the break-glass Administrator still work (AC-02.7);
- moving Authentik to its own server later changes only its hostname's routing.

**Sizing.** Authentik needs about 2 GB of memory. A server with at least 4 vCPUs, 8 GB of memory and 100 GB of disk is recommended for both stacks together, including local backup staging.

**Logging:**

- structured JSON to standard output, rotated by Docker;
- nginx logs no request bodies;
- no external error-reporting service.

## 18. Cross-Cutting Concerns

| Concern | Approach |
|---|---|
| Audit (US-34) | Written by the owning module's service in the same transaction as the change. Records user, time, entity, action, and previous and new values. Append-only by database privilege. |
| Validation before calculation (NFR-INT-003) | Payload schema, component and declaration consistency, and mapping selection mode are all checked before evidence is persisted. The engine also asserts its inputs. |
| Configuration | Environment for infrastructure; versioned settings in the database for methodology values |
| Accessibility (NFR-USA-004) | Component library and patterns chosen in Phase 6; axe-core in end-to-end tests; data tables for every chart |
| Security (NFR-SEC-005) | CSP without inline scripts, HSTS, `X-Content-Type-Options`, `frame-ancestors 'none'`; dependency scanning in CI; an OWASP review before release |
| Testability | The pure engine (property tests); pure adapters (fixture tests); the policy table (generated matrix tests); MySQL in Docker for integration tests |

## 19. Requirements Addressed

| Area | Requirements and rules |
|---|---|
| Architecture and stack | NFR-ARC-001 – NFR-ARC-006; spec §6.3 |
| Privacy | PRV-001 – PRV-013; BR-R07 – BR-R09; NFR-SEC-006; NFR-TST-002 |
| Import | IMP-001 – IMP-011; spec §5.11.5; D-086, D-087, D-089 |
| Evidence and deduplication | EVD-*; NFR-INT-001 – NFR-INT-003; spec §5.13.4, §6.4 |
| Calculation and statistics | CAL-*; STA-*; M-1.0; BR-R01 – BR-R04, BR-R10 – BR-R13 |
| Workflow and history | WKF-*; HIS-001 – HIS-003; BR-R14, BR-R15; D-055 |
| Authentication and authorization | USR-*; NFR-SEC-001, NFR-SEC-007; R-05; D-078, D-079 |
| Reporting and export | RPT-*; EXP-001, EXP-002, EXP-008, EXP-009; R-06 |
| Operations | NFR-OPS-001, NFR-OPS-002, NFR-ARC-005; US-35 |
| Performance | NFR-PRF-001, NFR-PRF-002 (targets in §15) |
| Simplifications | SIMP-03 and SIMP-04 adopted (ADR-005, ADR-006). SIMP-08 and SIMP-09 are left to Phases 5 and 6. SIMP-02 is in effect through D-060. |

## 20. Risks

| Risk | Level | Mitigation |
|---|---|---|
| Client-side processing cannot be verified by the server | Medium | It is equivalent to the approved manual-entry trust (AS-07); the basis is recorded and audited; strict payload schema; small-unit refusal on the server |
| Unconfirmed Canvas formats | Medium | Adapters are disabled until confirmed (D-087); the standardized CSV is the fallback |
| Authentik `amr` behaviour changes between versions | Medium | Fail closed (D-079); demonstration at deployment and after upgrades |
| Staging's SSH access to production | Low | Dedicated account accepted only from staging's address; forced read-only command limited to the dump and ledger directories; restores only through a temporary, expiring, write-only key to an inbox; a receipt-only key; production holds no credential for staging (§9.1) |
| Staging and production both inside DSU: a DSU-wide incident could affect both | Low | Accepted for the MVP; backups are encrypted to the owner's offline key, so a further copy elsewhere can be added later without design change |
| Application and Authentik share one origin (`pemacs.app`, D-098): a script flaw in either can act on the other; no browser boundary exists | Medium | **Accepted by the owner (D-098).** Staging test of the actual trust boundary before go-live and after Authentik upgrades; patched Authentik; restricted Authentik admin access; CSP. Moving to `auth.pemacs.app` remains possible later. |
| Authentik's live database unencrypted at rest | Resolved | LUKS-encrypted volume, unlocked at boot with a key file (D-098) |
| A crash or restore during a purge | Low | Purge protocol §9.1: acknowledged only after the `intent` is in every backup location (the local mirror, and staging's signed receipt); hash-chained ledger with `head`; after a restore, no users are admitted until staging delivers its ledger with a `head` signed after the restore began; no manually supplied ledger can open the system |
| After production is lost, staging is unavailable at restore time | Medium | Fail closed: users stay blocked, which can exceed the 1-week RTO. Staging's pull runs every 15 minutes, so a failure is noticed at once; the off-server restore is drilled. |
| Host lost before staging's receipt covers a correction | Low | The correction was never acknowledged as recorded, and the user was told so; the window is normally under 15 minutes. It sits on task lists, and Administrators are alerted after one hour. It must be re-entered after a restore. |
| Single server, single operator | Medium | Docker Compose; scripted backup and restore; drills; nightly copies pulled by staging (D-100) |
| Authentik on the same server: one compromise or outage affects both | Medium | Separate Compose projects and networks; local and break-glass login survive an Authentik outage; Authentik can move later with only a routing change |
| No tenancy disk encryption | Medium | InnoDB encryption at rest; field-level encryption of secrets; backups encrypted to an offline key. With key option A (D-096), a copy of the whole disk includes the key; this is accepted for unattended restarts. |
| Docker on RHEL is outside Red Hat's default (Podman) | Low | Docker's official RHEL repository; SELinux kept enforcing |
| **The staging pull is not working at go-live** (D-100 (d)): until it is, loss of the host loses all data, including Authentik's, under the owner's exception to NFR-ARC-005 | High while it lasts | Set up and test the pull on staging before go-live; nightly local dumps cover operator error, corruption and single-volume loss. No end date was set for the exception. |
| An off-server backup held without the purge ledger could resurrect purged evidence | Low | Rule 2 (§9.1): staging pulls backups only after a successful ledger pull; corrections are acknowledged only on staging's receipt; no hand-copied database backups |
| Browser memory pressure with large exports | Low | Size limits; streaming CSV parsing |

## 21. Open Questions

| ID | Question | Recommendation |
|---|---|---|
| Q-69 | Server environment | **Answered (D-094).** Red Hat Enterprise Linux; every component in Docker; the owner's domain and TLS certificate behind nginx; a staging server, for which the owner proposed self-signed TLS; no tenancy disk encryption, so containerized encryption may be used; Authentik on the same physical server. Applied in §17. |
| Q-70 | PD-046: browser-side sanitization, TypeScript, Docker Compose, session timeouts | **Accepted (D-093).** SRS v1.5 rewords AC-13.11 and AC-13.12. |
| Q-71 | Remaining deployment choices | **Answered (D-096):** (a) backups in the owner's OneDrive; (b) key option A, for unattended restarts; (c) Authentik on the same hostname behind nginx (path `/auth/`); (d) clarified in Q-72. |
| Q-72 | OneDrive account; staging certificate | **Answered (D-097):** (a) the owner's DSU Microsoft 365 OneDrive; (b) DSU IT will not issue a test certificate, so staging uses the owner's wildcard certificate (§17.2). |
| Q-73 | **From review REV-015:**<br/>(a) **Authentik's live database.** Encrypt Authentik's PostgreSQL data with a LUKS-encrypted volume on the host, unlocked automatically at boot with a key file (§17.3)? This is a small piece of host setup outside Docker. The alternative is an approved exception to NFR-SEC-002 for Authentik's data.<br/>(b) **Authentik's address.** Move Authentik from `https://<domain>/auth/` to its own subdomain `https://auth.<domain>/`, which your wildcard certificate already covers, so the browser isolates it from the application (§17.2)? The alternative is keeping the single hostname, with the cross-application risk explicitly accepted. | **Answered (D-098):** (a) accepted, so Authentik's database is on a LUKS volume (§17.3); (b) Authentik is hosted at `https://pemacs.app/auth`, keeping the single hostname, with the shared-origin risk accepted and tested on staging (§17.2). |
| Q-74 | Purge-ledger location; rclone as a go-live prerequisite | **Answered (D-099):** (a) **no.** Backups will be addressed later and must not stop deployment. (b) The staging server cannot be reached from outside, so the off-server location is **to be determined**. §9.1 and §17.4 are adapted: the ledger and backups stay on the host until a location is decided. |
| Q-75 | **From review REV-018: recovery while backups are local only.** Until an off-server destination exists, losing the server loses everything, so the approved recovery requirement (NFR-ARC-005: at most 4 months of lost data, restore within 1 week) **cannot be met** in that period, however soon a destination is added.<br/>(a) Grant a **temporary, documented exception** to NFR-ARC-005: it applies from the day an off-server backup is in place, and until then the risk of total loss on server failure is accepted?<br/>(b) If (a), should the exception **end by a set date** (for example, 4 months after go-live)?<br/>(c) The alternative is to keep NFR-ARC-005 from go-live, which makes an off-server backup a deployment prerequisite and reverses D-099 (a). | **Superseded by Q-76 (D-100).** The staging pull meets NFR-ARC-005 once working. The exception applies only if the pull is not working at go-live, until it is; no end date was set (SRS v1.6, AC-35.1). |
| Q-76 | Staging server pulls backups (owner's proposal) | **Answered (D-100):** (a) staging can reach production over SSH; (b) staging may hold encrypted production backups; (c) disk space accepted, retention set later; (d) backups do not block deployment. Applied in §9.1, §17.2a and §17.4. |

## 22. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-11-29 | First draft, for independent review |
| 0.2 | 2026-11-29 | Owner answers applied: Q-70 accepted (D-093; SRS v1.5); Q-69 environment (D-094). §17 rewritten for RHEL, all-Docker deployment, nginx with the owner's certificate, co-located Authentik, a staging certificate recommendation and encryption at rest (new ADR-012). Q-71 added. |
| 0.3 | 2026-11-29 | Environments added (§17.2a, D-095): development on the owner's laptop without TLS; an internal-only staging server with synthetic data; staging certificate options revised for an internal server. |
| 0.4 | 2026-11-29 | Q-71 answered (D-096): OneDrive backups through rclone; key option A; Authentik under `/auth/` on the same hostname, with shared-origin mitigations; Q-72 opened |
| 0.5 | 2026-11-29 | Q-72 answered (D-097): backups in the owner's DSU Microsoft 365 OneDrive, with scope and tenant-approval mitigations and a manual fallback (§17.4); staging uses the owner's wildcard certificate (§17.2) |
| 0.6 | 2026-11-29 | Revised for REV-015 (ARCH-001):<br/>- fingerprint covers the entire payload, with classification by field group, including minima and eligibility (§9);<br/>- purge protocol with intent records, quarantine, verified mirror, roll-forward replay and the manual fallback (§9.1);<br/>- result-affecting fields always versioned, with values copied into snapshot manifests (§10.4, §14);<br/>- shared-origin risk stated correctly, and a separate subdomain proposed (§17.2);<br/>- LUKS volume proposed for Authentik's database (§17.3);<br/>- baseline updated; Q-73. |
| 0.7 | 2026-11-29 | Q-73 answered (D-098): LUKS volume for Authentik's database approved; Authentik at `https://pemacs.app/auth` on the single hostname, with the shared-origin risk explicitly accepted and a staging boundary test (§17.2); hostnames made concrete (`pemacs.app`, `staging.pemacs.app`) |
| 0.8 | 2026-11-29 | Revised for REV-016 (ARCH-002): §9.1 reworked so that a correction is accepted only after its `intent` record is verified off-server; per-record ledger files; byte-for-byte remote verification (`rclone check --download`); manual fallback verified by the SHA-256 of the copy downloaded back from OneDrive; restore cases and the residual risk while a correction is pending stated |
| 0.9 | 2026-11-29 | Revised for REV-017 (ARCH-003). §9.1 reworked again:<br/>- a correction is acknowledged only after its off-server `intent` is verified;<br/>- the manual hash path is withdrawn;<br/>- a hash-chained ledger with a `head` file;<br/>- a fail-closed restore gate, including a `--ledger-dir` restore when rclone is unavailable.<br/>Q-74 added. |
| 0.10 | 2026-11-29 | Q-74 answered (D-099): backups deferred and not a deployment prerequisite; the off-server location is to be determined.<br/>- §9.1 Rule 1 restated: the ledger is at least as durable as every backup;<br/>- Rule 2: no backup leaves the host before the verified ledger does;<br/>- local-only mode until a location is decided;<br/>- §17.4: local nightly dumps, with the host-loss risk and the NFR-ARC-005 deadline stated. |
| 0.11 | 2026-11-29 | Revised for REV-018 (ARCH-004):<br/>- §17.4 and §20 no longer claim NFR-ARC-005 is met in local-only mode; Q-75 opened;<br/>- the `--ledger-dir` restore withdrawn, because a manually supplied ledger cannot be shown to be current; the gate requires the server to read the off-server `head` itself;<br/>- the stray manual backup-copy instruction removed from §9.1;<br/>- a ledger mirror on the local backup volume, written and verified before acknowledgment, so a single-volume failure leaves a safe restore. |
| 0.12 | 2026-11-29 | Q-76 answered (D-100): the staging server pulls the purge ledger about every 15 minutes and encrypted backups nightly, and returns signed receipts; corrections are acknowledged on receipt; restores after production loss are driven from staging with a freshly signed `head`; OneDrive superseded; local-only mode only until the pull works, under the owner's exception (SRS v1.6). Q-75 superseded. |
| 0.13 | 2026-11-29 | Revised for REV-019 (ARCH-005):<br/>- ledger records get a plaintext envelope (sequence, type, purge ID, hash of the previous file) around an authenticated-encrypted payload, so staging checks the chain without a key; the receipt claims only what staging can check;<br/>- the ledger key is a symmetric host key, also in the offline recovery kit (ADR-012 corrected);<br/>- a temporary, expiring, write-only restore key for the restore after production loss. |
| 1.0 | 2026-11-29 | Approved by the owner (D-101). Content unchanged from v0.13 apart from status and references. ADR-001 – ADR-012 accepted. |
| 1.1 | 2026-11-29 | Amended by owner decision D-103 (Q-77 (c), Phase 5): the MySQL binary log is off, replacing binary-log encryption (§17.3; ADR-012). |
| 1.2 | 2026-12-07 | Amended by owner decision D-131 (I-8): an Administrator in the BR-R15 fallback may return an assessment for revision as well as finalize it (§7). |
| 1.3 | 2026-12-28 | Amended by owner decision D-140: staging keeps 12 monthly copies in addition to 14 nightly (§9.1). |


## Appendix A. Sources for the OIDC Finding (accessed 2026-11-29)

Authentik source code (github.com/goauthentik/authentik, main branch):

- `authentik/providers/oauth2/id_token.py`:
  - `amr` is built from the login event's method and method arguments;
  - `mfa` is added when `mfa_devices` is present;
  - `acr` defaults to a constant.
- `authentik/common/oauth/constants.py`: `AMR_PASSWORD = "pwd"`, `AMR_MFA = "mfa"`, `AMR_WEBAUTHN = "user"`, `ACR_AUTHENTIK_DEFAULT = "goauthentik.io/providers/oauth2/default"`.
- `authentik/stages/authenticator_validate/stage.py`: a successful validation appends the device to `mfa_devices` in the method arguments.

**Not read:** the password stage and the login-event code. This finding is therefore labelled *source code, partially traced*, and is confirmed by the deployment demonstration (AC-02.12).
