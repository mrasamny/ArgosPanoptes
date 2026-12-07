# User Interface and Workflow Design — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/workflows/UI_WORKFLOW_DESIGN.md` |
| Version | 1.1 |
| Date | 2026-12-01 |
| Phase | Phase 6 — User Interface and Workflow Design (`CLAUDE.md` numbering, D-054; authorized by D-107) |
| Author | Claude Code (development agent) |
| Baseline | SRS v1.6; methodology M-1.0; architecture v1.1 and ADR-001 – ADR-013; database design v1.0; decisions D-001 – D-110 |
| Status | **Approved by the owner (D-110).** Phase 6 complete, after reviews REV-023 and REV-024. Q-80 and Q-81 answered (D-108, D-109). No questions open. |
| New ADR | `docs/decisions/ADR-014-frontend-ui-foundation.md` |

## 1. Scope

This document is the spec §7 "Phase 5: User Interface and Workflow Design" deliverable, which `CLAUDE.md` numbers Phase 6 (D-054). It proposes:

- the application's navigation (§4);
- the workflows of each role, as state and sequence diagrams (§6 – §12);
- low-fidelity wireframes for every area the spec lists (§5 – §13; index in §18);
- the interaction, content and accessibility rules that every screen follows (§3, §14, §15).

Wireframes are **low fidelity**. They fix content, order and actions, not visual styling. All data in them is **synthetic** (`CLAUDE.md`; D-016). **No production code is written in this phase.**

**The spec's emphasis**, carried through every section:

- **Fewer steps for instructors** (spec §7 Phase 5; NFR-USA-001 – NFR-USA-003). §6.1 counts them.
- **Results and limitations without the data model or the algorithms.** The interface speaks of courses, sections, outcomes, observations and targets. It never shows tables, versions, revision numbers or formulas, except on request in a "How this was calculated" panel (§14).

## 2. Users and Their Goals

| Role | Main goals in the interface | Frequency (SRS §2.2) | Design consequence |
|---|---|---|---|
| **Instructor** | Import a section's evidence, map it to CLOs, check it, submit it, respond to a return, record findings | Once a term per section | A single guided workspace per section (§6); no prior knowledge assumed; everything reachable from the task list |
| **Director (manage)** | Keep curriculum, outcomes and mappings current; set up sections; review and finalize assessments; read and finalize program reports; record findings; export | Each term | A progress-centred dashboard; bulk operations; review queue; traceable reports |
| **Director (read-only) and stakeholders** | Read reports within their grant | Occasional | Reports first; no edit controls rendered at all |
| **Administrator** | Users, roles, terms, structure, frameworks, settings, responsible programs, audit, fallback finalization, reopening, system health | Occasional; at term start | Administration area; exceptions surfaced on the dashboard |

A user holding several roles sees the union of their navigation (AC-01.3). There is no role switcher: each item states its scope.

## 3. Design Principles

| ID | Principle | Source |
|---|---|---|
| UI-01 | **Task first.** Every user lands on their task list; every pending action is one click from it. | AC-27.7; NFR-USA-001 |
| UI-02 | **One workspace per section** holds the whole instructor path (evidence → mapping → review → submit), with progress always visible. | Spec §7 Phase 5; §6.2 |
| UI-03 | **Status is always explicit:** assessment status, preliminary or official, and result state (§14.2) are stated in words, never by colour alone. | AC-29.1, AC-23.1; spec §6.2 |
| UI-04 | **Say "observations", never "students"** for N. The only student count shown is the eligible-student count the instructor declared or the import counted. | AC-26.3; BR-R10 |
| UI-05 | **Privacy is visible.** The import screen says that the file never leaves the computer. A withheld section shows only the withheld statement. Suppressed values are labelled, never blank. | AC-13.4, AC-13.11, AC-31.1 |
| UI-06 | **No numbers computed in the browser.** The server's report models carry exact values and their display strings (half-up, 2 decimals); the browser only formats layout. The import adapters count and tabulate but never compute attainment. | AC-21.4, AC-26.6; ADR-004, ADR-005 |
| UI-07 | **Irreversible or consequential actions are confirmed** with a dialog that states the consequence in one sentence. Submission, finalization, reopening, mode changes, purges and program-report finalization are never one click. | AC-18.2, AC-27.4; spec §5.16 |
| UI-08 | **Blocked actions explain themselves.** A disabled action shows why, and what would enable it. A refused action (for example, finalizing a pending-assignment course) states the reason with no option to proceed. | AC-06.5, AC-18.1 |
| UI-09 | **Versions are invisible until they matter.** Editing an outcome or mapping asks what kind of change it is and from which term (§9.2); the user never chooses a version number. | ADR-006; AC-07.2 |
| UI-10 | **Help is in one consistent place** (a "Help" panel on the right of every page) and every methodological term has an inline definition. | NFR-USA-001; WCAG 2.2 SC 3.2.6 |
| UI-11 | **Accessible by construction:** WCAG 2.2 AA (§15), with one documented exception: the 12-hour absolute session limit does not meet SC 2.2.1 (D-109). The design never claims unqualified conformance. Charts always have a data table; nothing depends on drag, hover or colour. | NFR-USA-004; AC-29.3 |
| UI-12 | **Nothing disappears silently.** Unmatched components, declined items, excluded observations, withheld sections and unconfirmed mappings are listed where they matter. | AC-19.1, AC-13.9, AC-23.3 |

## 4. Information Architecture and Navigation

### 4.1 Page Layout

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Argos        Home  Assessments  Reports  Curriculum  Sections  Admin   [?] [User ▾]│  ← global header; items by role
├──────────────────────────────────────────────────────────────────────────────┤
│ Breadcrumb: Assessments › Fall 2025 › CSC 201-01                              │
├───────────────────────────────────────────────────────────┬──────────────────┤
│                                                           │ Help panel       │
│   Page content                                            │ (collapsible;    │
│                                                           │  same place on   │
│                                                           │  every page)     │
└───────────────────────────────────────────────────────────┴──────────────────┘
```

- **Name** (D-108): the header shows **Argos**; the browser title is "*Page* — Argos Program Assessment", so each tab names its page first (WCAG 2.4.2).
- **Terminology** (D-108): the interface says "PLO"; its inline definition adds "also called SLO at DSU".
- **Header items appear only when the user holds a permission they lead to** (ADR-008). A Director without Administrator rights never sees "Admin"; a stakeholder sees only "Home" and "Reports".
- **The user menu** holds the profile, sign-out and, for local accounts, password change and TOTP enrolment.
- **The help panel** opens with contextual help for the current page and a link to the full guide (AC-35.4).
- **Banners** under the header, in fixed priority: session expiring (§15.3); corrections not yet recorded (§7.5); system notices for Administrators (§10.8).

### 4.2 Navigation Map

```mermaid
flowchart LR
  Home["Home<br/>task list + dashboard"] --> A["Assessments<br/>(my sections; review queue)"]
  A --> WS["Section workspace<br/>Evidence · Mapping · Review · Submit"]
  A --> RV["Review a submitted section"]
  Home --> R["Reports"]
  R --> RS["Section report"]
  R --> RC["Course report"]
  R --> RP["Program report"] --> TR["Trace: PLO → CLO → course → section → instrument → dataset"]
  RP --> SN["Finalized snapshots"]
  RP --> EX["Export"]
  Home --> C["Curriculum"]
  C --> PG["Program: PLOs, targets, categories, CLO→PLO map, gap analysis, expected evidence"]
  C --> CO["Courses: curriculum inclusions, CLOs"]
  C --> NC["Mappings needing confirmation"]
  Home --> S["Sections"]
  S --> SL["Term sections, groups, progress"]
  S --> IN["Instructor accounts<br/>(create and assign; Directors)"]
  Home --> AD["Admin"]
  AD --> U["Users and roles"]
  AD --> T["Terms, sessions, periods"]
  AD --> O["Colleges, departments, programs"]
  AD --> F["Frameworks"]
  AD --> ST["Settings"]
  AD --> AU["Audit log"]
  AD --> SY["System status"]
```

### 4.3 Screen Inventory

Routes are single-page application paths; each loads data from the API in architecture §16. "Roles" follows the permission matrix (architecture §7).

| # | Screen | Route | Roles | Requirements |
|---|---|---|---|---|
| S-01 | Sign in; TOTP; OIDC | `/sign-in` | all | US-02 |
| S-02 | Home: task list and role dashboard | `/` | all | AC-27.7; spec Phase 5 dashboards |
| S-03 | My assessments / review queue | `/assessments` | Instructor; Director (R) | AC-11.5, AC-27.7 |
| S-04 | Section workspace (instructor) | `/assessments/:unit` | Instructor (S); Administrator (correction) | US-12 – US-20, US-27 |
| S-05 | Section review (Director) | `/assessments/:unit/review` | Director (R); Administrator | US-27 |
| S-06 | Reports home and filters | `/reports` | all with report access | AC-29.2 |
| S-07 | Section report | `/reports/sections/:unit` | full-detail viewers | AC-29.5 |
| S-08 | Course report | `/reports/courses/:course?period=` | per AC-03.2, AC-29.4 | AC-29.5, AC-29.6 |
| S-09 | Program report and traceability | `/reports/programs/:program?period=` | Director, stakeholder, Administrator | US-30, US-23 – US-26 |
| S-10 | Contribution analysis | `/reports/programs/:program/outcomes/:plo/contributions` | as S-09; instrument detail only for full-detail courses (§11.5) | US-25 |
| S-11 | Program report finalization and snapshots | `/reports/programs/:program/snapshots` | Director (P) | US-28 |
| S-12 | Export | dialog on S-09 | Director, stakeholder, Administrator | US-33 |
| S-13 | Findings | panel on S-07 – S-10; list `/findings` | Instructor, Director | US-32 |
| S-14 | Program curriculum: PLOs, targets, categories | `/curriculum/programs/:program` | Director (P); Administrator | US-07, US-09, MR-44 |
| S-15 | CLO→PLO mapping and curriculum map | `/curriculum/programs/:program/map` | Director (P) | US-10 |
| S-16 | Courses and CLOs | `/curriculum/courses`, `/curriculum/courses/:course` | Director (P, U); Administrator | US-06, US-08 |
| S-17 | Mappings needing confirmation | `/curriculum/confirmations` | Director (P) | AC-08.2 |
| S-18 | Term sections, groups, instructor assignment; bulk import | `/sections?term=` | Director (P); Administrator | US-11 |
| S-19 | Users and roles | `/admin/users` | Administrator | US-01, AC-02.9 – AC-02.11 |
| S-19a | Instructor accounts (reduced form) | `/sections/instructors`; dialog on S-18 | Director (P); Administrator | AC-01.2 |
| S-20 | Terms, sessions, periods | `/admin/terms` | Administrator | US-05 |
| S-21 | Colleges, departments, programs | `/admin/organization` | Administrator | US-04 |
| S-22 | Frameworks and outcomes | `/admin/frameworks` | Administrator | US-09 |
| S-23 | Settings (targets, thresholds) | `/admin/settings` | Administrator | BR-R11 – BR-R13 |
| S-24 | Audit log | `/admin/audit` | Administrator | US-34 |
| S-25 | System status | `/admin/system` | Administrator | architecture §9.1, §17.4 |

## 5. Dashboards (Home)

Every home page starts with the **task list** (AC-27.7). Below it is the role dashboard. A user with several roles sees one task list, merged, and each dashboard section in turn.

### 5.1 Instructor

```text
Home                                                   Term: [Fall 2025 ▾]
──────────────────────────────────────────────────────────────────────────────
Your tasks (3)
  ● CSC 201-01  Not started      Due 15 Dec 2025          [Start assessment]
  ● CSC 201-02  Returned         "Map the lab rubric…"    [Continue]
  ● CSC 330-01  Correction not yet recorded (see note)       [View]
──────────────────────────────────────────────────────────────────────────────
Your sections — Fall 2025
  Section      Status          Evidence        Mapping      Last change
  CSC 201-01   Not started     —               —            —
  CSC 201-02   Returned        3 instruments   2 of 3       28 Nov
  CSC 340-01   Finalized       4 instruments   4 of 4       20 Nov   [Report]
──────────────────────────────────────────────────────────────────────────────
Recent findings you wrote (2)                                    [All findings]
```

- The task list holds: sections not started or in progress before the deadline; returned sections, with the first line of the Director's comment; corrections not yet recorded (§7.5); findings flagged for review (D-103 – D-105).
- **Overdue** is a text label ("Overdue: due 15 Dec") as well as a colour.

### 5.2 Director

```text
Home — Director: Computer Science (manage); Mathematics (read-only)   Term: [Fall 2025 ▾]
──────────────────────────────────────────────────────────────────────────────
Your tasks (5)
  ● 3 sections submitted for review                       [Open review queue]
  ● 2 CS mappings need confirmation (CLO revised by Mathematics)  [Review]
  ● 1 section in your scope has no instructor assigned    [Assign]
  ● 2 findings need review after a correction             [Review]
──────────────────────────────────────────────────────────────────────────────
Assessment progress — Fall 2025 (sections of courses CS is responsible for)
  Not started 6 | In progress 9 | Submitted 3 | Returned 1 | Finalized 21 | Not required 2
  [██████░░░░░░░░░░░░░░…]  21 of 40 required sections finalized     [Progress view]
  Courses pending responsible-program assignment: 1 (an Administrator must assign)
──────────────────────────────────────────────────────────────────────────────
Program reports
  Program            Period              Status                Actions
  BS Computer Sci.   Fall 2025           Preliminary           [Open] [Finalize…]
  BS Computer Sci.   AY 2024–25          Finalized 12 Jun 2025 [Open] [Export]
──────────────────────────────────────────────────────────────────────────────
Curriculum health: 1 PLO with no mapped CLO · 3 CLOs not mapped to any PLO   [Gap analysis]
```

- Progress counts use only sections the Director can see: for full detail, sections of courses whose responsible program is in their manage scope (BR-R09, BR-R15).
- The progress bar has its numbers in text beside it.

### 5.3 Administrator

```text
Home — Administrator
──────────────────────────────────────────────────────────────────────────────
Attention
  ⚠ Backups: staging receipt last received 2 h ago (expected every 15 min)   [System status]
  ● 1 correction not recorded after 1 hour (awaiting off-server receipt)    [View]
  ● 1 course pending responsible-program assignment (CSC 412)                [Assign]
  ● 1 section needs Administrator finalization (all CS Directors submitted)  [Review]
──────────────────────────────────────────────────────────────────────────────
Terms: Fall 2025 active (deadline 15 Dec) · Spring 2026 planned                [Terms]
Users: 23 active · 2 without any role or section                               [Users]
Recent audit events                                                            [Audit log]
```

- The "Attention" items come from architecture §9.1 (unconfirmed corrections alerted after one hour; ledger and backup status) and BR-R15 (fallback finalization, pending assignment).

### 5.4 Read-Only Director and Stakeholder

The task list shows only findings flagged for review, if any. The dashboard lists the **program reports** in their grant, newest period first, and a link to reports. No edit control is rendered (AC-03.3).

## 6. The Instructor Assessment Workflow

### 6.1 Step Count

**Goal (spec §7 Phase 5):** a first-time instructor completes a section from the task list with the in-app help only (NFR-USA-001 – NFR-USA-003, verified by the usability test in §17).

The typical case: one Canvas gradebook export holding all the section's assignments, mapped in Total mode.

| # | Action | Interactions |
|---|---|---|
| 1 | Open the section from the task list | 1 click |
| 2 | Choose the gradebook file | 1 file choice |
| 3 | Tick the assignments that are assessment instruments | 1 click per instrument |
| 4 | Check the preview and confirm the import | 1 click |
| 5 | Map each instrument's total to its CLO(s) | 1 click per mapping |
| 6 | Check the preliminary results | 0 – 1 (read; optional expand) |
| 7 | Submit and confirm | 2 clicks |

**About 10 interactions for a section with 3 instruments**, plus one per extra instrument or mapping. Measures that keep it there:

- **One file, many instruments.** A gradebook export covers every assignment; the instructor only ticks which ones count (§6.3).
- **Total mode is the default** for a new instrument, so the common case needs no mode choice. Items mode is one explicit switch (§6.5).
- **Second and later sections of the same course in the term:** "Copy mappings from CSC 201-01" maps everything in one action and reports anything unmatched (AC-19.1).
- **Autosave.** Mapping changes are saved as they are made (drafts, AC-27.2); there is no "save" step. The file itself is never saved (AC-13.11).
- **Nothing to type** in the common path. Typing is needed only for a declared count (quiz, rubric and anonymous imports), a manual entry, or a finding.

### 6.2 The Section Workspace

One page per reporting unit (section or section group, DB-04). Four steps along the top; each step is a tab that can be revisited in any order, with its completeness shown.

```text
CSC 201-01 · Data Structures · Fall 2025                  Status: In progress
Instructors: Dr. A. Rivera · Due 15 Dec 2025 · Responsible program: BS Computer Science
┌──────────────┬──────────────┬──────────────┬──────────────┐
│ 1 Evidence ✓ │ 2 Mapping ⚠  │ 3 Review     │ 4 Submit     │
│ 3 instruments│ 2 of 3 mapped│              │              │
└──────────────┴──────────────┴──────────────┴──────────────┘
```

**Read-only states.** When the status is Submitted or Finalized, every step is read-only, with a banner stating why and what can change it ("Submitted on 28 Nov. Your Director can return it to you for changes."). When Returned, a banner shows the Director's comment in full, and the steps are editable again.

**Workflow states** (AC-27.1; §8 for the Director side):

```mermaid
stateDiagram-v2
  [*] --> NotStarted
  NotStarted --> InProgress: first evidence or mapping saved
  InProgress --> Submitted: instructor submits
  Submitted --> Returned: Director returns, or Administrator fallback (comment required)
  Returned --> Submitted: instructor resubmits
  Submitted --> Finalized: Director (R, not the submitter) or Administrator fallback
  Finalized --> InProgress: reopen (reason required) — new cycle
  NotStarted --> NotRequired: Director marks "not required"
  NotRequired --> NotStarted: Director clears it
```

### 6.3 Step 1 — Evidence: Canvas Import

```text
1 Evidence
──────────────────────────────────────────────────────────────────────────────
 🔒 Your file is read on this computer only. Student names, IDs and individual
    scores are never sent to or stored on the server.            [How this works]

 Import from Canvas                                   Other ways to add evidence
 [ Choose Canvas export file… ]                       • Standardized file (template)
 Supported: Gradebook CSV; quiz Student Analysis;     • Enter scores by hand
 rubric Bulk Download (with definition files)
──────────────────────────────────────────────────────────────────────────────
 File: CSC201_gradebook.csv — recognized as a Canvas Gradebook export
 Sections in file: 01 (yours) ✓   02 (not assigned to you; its rows are ignored)

 Which assignments are assessment instruments for CSC 201-01?
   ☑ Midterm Exam            max 100     ☐ Homework 1     (assignment)
   ☑ Lab 4                   max 20      ☐ Attendance
   ☑ Final Project           max 50      ✕ Assignment group totals (not mappable)

 Eligible students: 28, counted from the file (excluding Test Student and withdrawn)
──────────────────────────────────────────────────────────────────────────────
 Preview (not yet saved)
   Instrument     N obs   Excluded (by reason)               Distribution
   Midterm Exam   27      1 excused                          [▁▃▅█▆] [table]
   Lab 4          28      —                                  [▂▅█▇▃] [table]
   Final Project  26      1 missing, 1 ungraded              [▁▂▆█▅] [table]
                                                  [Cancel]  [Save evidence]
```

**Behaviour:**

- **Format detection** by column signature (architecture §8.2). An unrecognized, malformed, oversized or macro-enabled file is refused with a specific message, and nothing leaves the browser (AC-13.6).
- **Combined shells** (AC-13.5): rows of sections the user is not assigned to are dropped in the browser, without showing their count. A file with no section column asks for the attestation ("This export comes from a Canvas course containing only CSC 201-01") or a declared section group; otherwise it is refused.
- **Pre-selection:** nothing is ticked on a first import; on a reimport, the instruments already imported are ticked.
- **Small sections (AC-13.4, AC-15.3):** if fewer than 5 eligible students are counted, the preview is replaced by:

  > **Evidence withheld (fewer than 5 students).** No scores will be stored for CSC 499-01. The instruments named in this file will be recorded as withheld: Midterm Exam, Lab 4, Final Project. [Record and close]

  No N, count, statistic or distribution appears anywhere on the screen.
- **Quiz and rubric exports (AC-13.13, AC-13.14):** the form asks, in the same submission, for the eligible-student count (with the definition from AC-14.2) and, for quizzes with question-level data, the quiz's scoring policy. When question-level import is declined, the preview says why and that the overall score from the gradebook is unaffected.
- **Definition files (AC-13.9):** when a quiz needs its question maxima, the form asks for the definition file; unmatched questions are listed and excluded, never estimated.
- **Reimports (AC-16.1, AC-16.2):**
  - an exact duplicate: "This file matches what is already saved. Nothing was changed.";
  - a changed file: a dialog lists the changed instruments and asks, per instrument: "Replace the saved scores (a correction or regrade)" or "Add as a separate administration (the assessment was given twice)". Replace is the default.
- **The "Save evidence" button sends the anonymous payload** (architecture §8.2); after saving or cancelling, the browser releases the file (AC-13.11).

### 6.4 Step 1 — Evidence: Standardized File and Manual Entry

```text
Enter scores by hand — CSC 205-01
──────────────────────────────────────────────────────────────────────────────
 Instrument  [Oral presentation        ]   Type [Project ▾]   Direct evidence ☑
 Components  [+ Add component]
   Name               Level      Max    Min (rubrics)   Entry
   Overall score      Total ▾    4      1               [Score frequencies ▾]
     Score   Count                       
     [4]     [6]    [+ row]                             
     [3]     [9]
     [2]     [3]
 Eligible students in this section *  [  20 ]   ⓘ enrolled at grading, excluding
                                                 withdrawn students and the Test Student
──────────────────────────────────────────────────────────────────────────────
 Preview appears after the eligible-student count is entered (at least 5, and
 not below the largest component's number of scores).      [Cancel] [Preview]
```

- **Individual scores or a frequency table** per component (AC-14.6).
- **The declaration is required and kept with the entry** (AC-14.2, AC-14.7): no N, distribution or statistic is shown until a count of at least 5, not below the largest component N, is accepted. A count of 4 gives the withheld statement; a count below the largest N is refused with "The count cannot be lower than the 18 scores entered for Overall score" (AC-14.3, AC-14.4).
- **The standardized file** follows the same screen after "Choose file", with a downloadable template and instructions (AC-14.1).
- **WCAG 3.3.7 (redundant entry):** the declared count, once entered in a submission, is pre-filled for further components of the same submission.

### 6.5 Step 2 — Mapping

```text
2 Mapping — map each instrument to the CLOs it measures
──────────────────────────────────────────────────────────────────────────────
 [Copy mappings from another section… ]                    CLOs of CSC 201 ⓘ

 Midterm Exam      Mapping mode: (●) Total score  ( ) Individual questions  ⓘ
                                     CLO 1   CLO 2   CLO 3   CLO 4
   Total score (max 100)              ☑       ☑       ☐       ☐

 Lab 4             Mapping mode: (●) Total score  ( ) Rubric criteria       ⓘ
   Rubric total (max 20)              ☐       ☐       ☑       ☐

 Final Project     Mapping mode: ( ) Total score  (●) Rubric criteria       ⓘ
   Criterion: Design (max 5)          ☐       ☐       ☑       ☐
   Criterion: Testing (max 5)         ☐       ☐       ☐       ☑
   Criterion: Docs (max 5)            ☐       ☐       ☐       ☐   (not mapped)
──────────────────────────────────────────────────────────────────────────────
 Coverage: CLO 1 ✓  CLO 2 ✓  CLO 3 ✓  CLO 4 ✓        Saved automatically · 2 min ago
```

- **A checkbox grid** per instrument: rows are components, columns are the course's CLOs in effect for the term. Grids use real checkboxes, so they work by keyboard and screen reader, and no dragging is needed (WCAG 2.5.7).
- **The mode switch shows only the rows the mode allows** (BR-R03), so the exclusive rule is structural rather than an error. An API refusal (AC-18.1) can still occur if another session changed the mode; it is shown with the current mode named.
- **Changing the mode** (AC-18.2) opens a confirmation: "Switching Midterm Exam to individual questions removes its 2 current mappings. Results will count each question as separate evidence, which gives this exam more weight. [What this means] [Cancel] [Switch and remove mappings]". It is available only while the assessment is a draft or returned.
- **The ⓘ next to "Mapping mode"** explains, in two sentences and an example, that mapping questions counts more observations than mapping the total (METH-01, R-01; AC-18.5).
- **Copy mappings** (US-19): a dialog lists the course's other sections this term that the user can see, then shows the proposed result per instrument, matched by instrument and component identity, with **unmatched components listed** before anything is applied (AC-19.1).
- **Instrument details** (AC-12.1 – AC-12.5) open from the instrument name: direct or indirect evidence, group-graded flag, type, date, and names. Changing direct/indirect or group-graded asks for confirmation, because it changes results.
- **Coverage line:** which CLOs have at least one mapped component. A CLO with none is a warning, not an error (§6.6).

### 6.6 Evidence Validation (shown on every step, collected on Step 4)

A **checklist panel** lists everything that would make the submission incomplete or surprising. Each item links to the place to fix it.

| Check | Severity | Message (example) |
|---|---|---|
| No evidence saved | Blocks submission | "No evidence has been added yet." |
| Instrument saved but not mapped | Warning | "Homework 3 is not mapped to any CLO, so it will not count." |
| CLO with no mapped evidence | Warning | "CLO 4 has no evidence in this section." |
| Component with no valid observations | Warning | "Final Project: no valid scores; it cannot be calculated." |
| Excluded items (unmatched maxima, declined question-level import) | Information | "Quiz 2: 3 questions excluded: no maximum found." |
| Withheld evidence | Information | "Evidence for this section was withheld (fewer than 5 students)." |
| Course pending responsible-program assignment | Information | "This section can be submitted, but it cannot be finalized until an Administrator assigns a responsible program." (AC-06.5) |

Only "no evidence" blocks submission. A section with fully withheld evidence can still be submitted, so its workflow can complete.

### 6.7 Step 3 — Review (Preliminary Results)

```text
3 Review — PRELIMINARY: not official until finalized
──────────────────────────────────────────────────────────────────────────────
 CLO 1  Analyze algorithm efficiency
   Attainment 3.94 of 5     Target 3.50 ✓ met     81% of observations ≥ 3.00 (target 75%) ✓
   55 observations · from 2 instruments                     [Distribution] [Table]
     Contribution: Midterm Exam 27 obs (49%) · Lab 4 28 obs (51%)
 CLO 2  …
 CLO 4  Not assessed — no evidence mapped
──────────────────────────────────────────────────────────────────────────────
 How this was calculated ⓘ                       Comparison with other sections ⓘ
```

- Same engine and same report model as official results, labelled "Preliminary" in the heading and on every value (AC-20.1, AC-29.1).
- **Result states** follow §14.2.
- **Comparison with other sections** shows the course-level aggregate and anonymized other-section figures, subject to BR-R09 (AC-29.4).

### 6.8 Step 4 — Submit

```text
4 Submit
──────────────────────────────────────────────────────────────────────────────
 Checklist: ✓ Evidence  ✓ Mapping (3 of 3 instruments)  ⚠ 1 warning [view]
 After you submit, you cannot change this assessment unless your Director
 returns it to you.
 Note to your Director (optional)  [                                        ]
                                                       [Submit for review]
```

- Confirmation dialog: "Submit CSC 201-01 for review? You will not be able to change it unless it is returned." (UI-07).
- **Findings** can be added before or after submission (§12).

### 6.9 Correcting Evidence after Finalization; Corrections below 5 Students

- **Reopening** is a Director or Administrator action (§8.3). The instructor then works in the workspace as before; the banner says "Reopened on 3 Dec: correction. The previous finalized results stay in official reports until this is finalized again." (D-103 (a)).
- **A correction that shows fewer than 5 eligible students** (BR-R08), whether by a gradebook reimport or a new declaration, opens a dedicated confirmation:

  > **This correction shows fewer than 5 eligible students.** All evidence for CSC 330-01, in every version, will be permanently removed, and finalized program reports that included it will be reissued without it. Findings recorded on this section will be deleted, and findings that cover it will have their text removed for their authors to rewrite. This cannot be undone. Type **CSC 330-01** to confirm. [Cancel] [Remove evidence]

  The typed name prevents an accidental click (UI-07). Afterwards, the workflow of architecture §9.1 is shown as the section's status (§7.5).

### 6.10 Instructor Sequence (Typical First Import)

```mermaid
sequenceDiagram
  actor I as Instructor
  participant W as Workspace (browser)
  participant S as Server
  I->>W: Open CSC 201-01 from task list
  I->>W: Choose gradebook file; tick 3 instruments
  W->>W: Parse, de-identify, count, tabulate (file stays local)
  W->>S: Preview payload
  S-->>W: N, exclusions, distributions (nothing stored)
  I->>W: Save evidence
  W->>S: Commit payload (+ counted eligibility)
  I->>W: Tick mappings (autosaved)
  W->>S: Mapping changes
  I->>W: Review tab
  S-->>W: Preliminary CLO results
  I->>W: Submit (confirm)
  W->>S: POST …/assessment:submit
  S-->>I: Task moves to the Director's queue
```

## 7. Status, Messages and Notifications

### 7.1 Status Badges

| Status | Text | Shape and colour (never the only cue) |
|---|---|---|
| Not started | "Not started" | outline, neutral |
| In progress | "In progress" | half-filled, blue |
| Submitted | "Submitted" | filled, purple |
| Returned | "Returned for revision" | filled, amber, with icon |
| Finalized | "Finalized" | filled, green, lock icon |
| Not required | "Not required" | outline, grey |

### 7.2 Messages

- **Validation errors** appear beside the field and in an **error summary** at the top of the form, which receives focus (WCAG 3.3.1, 3.3.3).
- **Server problems** (RFC 9457) map to plain messages; the technical detail is available under "Details" for support.
- **Edit conflicts** (HTTP 412, ADR-011): "Someone else changed this while you were editing. [Show their version] [Reload]". The user's unsaved input is kept on screen.
- **Refusals** state the rule, never only "Forbidden"; a resource the user may not see is simply absent (AC-03.1).

### 7.3 Notifications

There are **no email notifications in the MVP** (AC-27.7). The task list is the notification channel. A count badge on "Home" shows pending tasks.

### 7.4 Empty States

Every list has an empty state that says what would fill it and who does it, for example: "No sections for Fall 2025 yet. Your Director creates sections and assigns instructors."

### 7.5 Corrections That Remove Evidence: Status by Backup Mode (REV-023 UI-002)

What protects a correction depends on the backup mode (architecture §9.1; ADR-009; D-100). **The interface never infers the mode or the state:** the server reports each correction's state, and the screen shows the text for that state.

| Server state | When | Section status | Banner and task text | Task list |
|---|---|---|---|---|
| `awaiting_receipt` | Pull mode, after step 1, until staging's signed receipt covers the correction | "Correction not yet recorded" | "The section is hidden from all results. The correction is protected once the off-server copy is confirmed, normally within 15 minutes." | Submitter and Administrators. Administrators are alerted after 1 hour (§5.3). |
| `awaiting_local_write` | Local-only mode, only if writing or verifying the local ledger or its mirror failed (it normally succeeds at once) | "Correction not yet recorded" | "The section is hidden from all results. The correction could not be recorded on this server yet; an Administrator has been alerted." | Submitter and Administrators, with an immediate Administrator alert |
| `recorded` | Pull mode after the receipt; local-only mode after the local ledger and mirror are written and verified | The withheld state | "Correction recorded. The section's evidence has been removed." | The task is removed |

- **In local-only mode** a correction normally goes straight to `recorded`: the staging step is skipped, so no "awaiting off-server confirmation" text ever appears.
- **The mode itself** is shown only to Administrators, on the system status page (§10.8); other users need only the state of their correction.

## 8. Director Review and Workflow Management

### 8.1 Review Queue and Progress View

```text
Assessments — review queue · Fall 2025 · Courses CS is responsible for
──────────────────────────────────────────────────────────────────────────────
 Filter: [Status: Submitted ▾] [Course ▾] [Instructor ▾]      [Progress view]
 Section      Instructor    Submitted   Warnings   Action
 CSC 201-01   A. Rivera     28 Nov      1          [Review]
 CSC 310-02   You           27 Nov      0          Needs another Director or an Administrator
 CSC 330-01   M. Chen       26 Nov      0          [Review]
```

- The **progress view** (AC-11.5) lists required sections by status, for the term, with filters by course and status, and identifies sections not finalized and courses pending assignment (AC-06.5).
- A self-submitted assessment shows why the Director cannot finalize it (AC-27.3).

### 8.2 Reviewing a Submitted Section

```text
Review CSC 201-01 · Submitted 28 Nov by A. Rivera
──────────────────────────────────────────────────────────────────────────────
 [Evidence] [Mapping] [Results (preliminary)] [History]        read-only
 ...the instructor's workspace content, read-only...
──────────────────────────────────────────────────────────────────────────────
 Checklist: 1 warning — Homework 3 is not mapped
                          [Return for revision…]   [Finalize…]
```

- **The Director cannot edit evidence or mappings** (AC-27.2); the view is the workspace, read-only.
- **Return for revision:** a comment is required ("What needs to change?"). It appears on the instructor's task and banner.
- **Finalize:** confirmation: "Finalize CSC 201-01? Its results become official and can be changed only by reopening." Finalize is **absent, with an explanation**, when the Director submitted it, the course is pending assignment (no option to proceed, AC-06.5), or the Director lacks R scope.
- **History** shows the workflow events: who did what and when, with comments (AC-27.1).

### 8.3 Reopen, Reassign, Not Required

| Action | Where | Who | Dialog |
|---|---|---|---|
| Reopen | Finalized section | Director (R); Administrator | Reason required. "The finalized results stay in official reports until this is finalized again." (AC-27.4; D-103 (a)) |
| Reassign | Section, any status | Director (P); Administrator | New instructor; reason required (AC-27.6) |
| Mark not required | Section not yet started | Director (P); Administrator | Optional note; reversible (AC-11.4) |
| Administrator fallback finalize or return | Review page | Administrator, only when no eligible Director can act | The page states why the fallback applies (BR-R15; AC-27.8). Return requires a comment, as for a Director (D-131). |

Reasons for reopening and reassignment are stored with the section's own records, which the BR-R08 purge clears (database design §7.3); the dialog says nothing about this, because it does not affect the user.

### 8.4 Director Workflow Sequence

```mermaid
sequenceDiagram
  actor D as Director (R)
  participant Q as Review queue
  participant S as Server
  D->>Q: Open submitted section
  alt changes needed
    D->>S: Return (comment)
    S-->>D: Status Returned; instructor's task updated
  else acceptable
    D->>S: Finalize (confirm)
    S->>S: Check authority (BR-R15) and stamp revision
    S-->>D: Status Finalized; results official
  end
```

## 9. Curriculum Management

### 9.1 Program Page: PLOs, Targets and Performance Categories

```text
BS Computer Science · Department of Computing                [Program report]
──────────────────────────────────────────────────────────────────────────────
 [PLOs] [CLO→PLO map] [Expected evidence] [Targets] [Performance categories]
 PLOs in effect for: [Fall 2025 ▾]
  Code   Title                                  Framework        Target   Status
  PLO 1  Analyze complex computing problems     ABET SO 1        4.00*    Active
  PLO 2  Design computing solutions             ABET SO 2        (3.75)   Active
  …                                   * outcome target  ( ) program target
 [+ Add PLO]   [Adopt framework outcomes…]
```

- **Adopt framework outcomes** (AC-09.2): pick a framework version; the outcomes are listed with checkboxes; adopting creates the PLOs and their 1:1 mappings from the framework text, with no typing.
- **Targets tab** (BR-R11; AC-07.3, AC-07.5): three measures, each showing the value in effect and where it comes from ("Institution default", "Program", "This outcome"). Clearing a program or outcome value falls back to the next level, and the screen says so.
- **Performance categories** (MR-44): an ordered list of labels and lower bounds from 0 to 5; the editor checks contiguity and shows the bands on a 0 – 5 scale.

### 9.2 Editing a Versioned Outcome or Mapping

Every edit to a PLO, CLO, target or mapping goes through one **change dialog** (AC-07.2; ADR-006; BR-R14):

```text
Change PLO 2 — what kind of change is this?
──────────────────────────────────────────────────────────────────────────────
 ( ) Wording only — fixes a typo or formatting; meaning unchanged
 (●) Revision — the outcome's meaning changes
       Effective from: [Spring 2026 ▾]   (terms in sequence order)
       Comparable with the previous version?  ( ) Yes — justification [      ]
                                              (●) No
 ( ) Replacement — a new outcome replaces this one
 ( ) Discontinue — no longer assessed from [term ▾]
 Results already finalized are not affected.               [Cancel] [Save]
```

- **"Wording only"** is offered only when the user changed descriptive text alone (title, description). Changing a result-affecting value (a target, status, mapping existence) always creates a version, as a correction (same effective term) or a revision (later term), and the dialog says which (architecture §14).
- **Shared CLOs** (AC-08.2): revising a CLO that other programs map shows "Mathematics maps this CLO. Their mapping will need confirmation and will not count from Spring 2026 until they confirm it."

### 9.3 CLO→PLO Mapping and the Curriculum Map

```text
CLO→PLO map · BS Computer Science · Fall 2025                    [Gap analysis]
──────────────────────────────────────────────────────────────────────────────
 Filter: [Course ▾] [Required/elective ▾] [Show: Addressed | Evidence collected]
                      PLO 1   PLO 2   PLO 3   PLO 4   PLO 5   PLO 6
 CSC 201 CLO 1          ☑       ☐       ☐       ☐       ☐       ☐
 CSC 201 CLO 2          ☑       ☑       ☐       ☐       ☐       ☐
 CSC 330 CLO 1          ☐       ☐       ☑       ☐       ☐   ⚠ needs confirmation
 MAT 210 CLO 3 (shared, owned by Mathematics)   ☐  ☑  ☐  ☐  ☐  ☐
```

- **Toggling a box** opens the change dialog in compact form: effective term, defaulting to the selected term.
- **"Addressed" versus "evidence collected"** (AC-10.3): the second view marks each mapped cell with whether finalized evidence exists for the term.
- **The relationships view** (AC-10.5) lists course → program, course → CLO, CLO → PLO and PLO → framework outcome for the term, as nested lists with a data-table alternative.
- **Gap analysis** (AC-10.2): four lists: unmapped PLOs, unmapped CLOs, PLOs without contributing courses, and PLOs reached by several paths (informational: the evidence is still counted once, BR-R04).
- **Expected evidence** (AC-10.4): a checklist of (course, CLO) pairs for a term or period.

### 9.4 Courses and CLOs

```text
Courses                                       [+ Add course] [Import courses…]
 Subject  Number  Title             Owning unit   Programs        Responsible
 CSC      201     Data Structures   Computing     CS, Math        CS
 CSC      412     Capstone II       Computing     CS              Pending assignment ⚠
```

- **Course page:** attributes (CRS-001 only, AC-06.4); curriculum inclusions with effective terms and required/elective; responsible program (Administrators only; ending the responsible program's inclusion is refused with the AC-06.6 message); CLOs.
- **CLOs** are editable only by Directors of the owning unit (AC-08.1); others see them read-only with "Owned by Department of Mathematics".
- **Bulk course import** (AC-11.8, AC-11.9) follows the bulk pattern in §10.3.

### 9.5 Mappings Needing Confirmation

A list per program of mappings flagged after another program's revision of a shared CLO (AC-08.2): the old and new CLO text side by side, and "Confirm mapping" or "End mapping" per row.

## 10. Sections and Administration

### 10.1 Term Sections

```text
Sections · Fall 2025     [+ Add section] [Import sections…] [Groups] [Instructors]
 Filter: [Course ▾] [Status ▾] [Instructor ▾]
 Section     CRN     Instructors           Status        Actions
 CSC 201-01  41023   A. Rivera             In progress   [Edit] […]
 CSC 201-80  41190   —  ⚠ no instructor    Not started   [Assign]
 CSC 205-01  41055   B. Osei, C. Diaz      Not required  […]
```

- **Section form** (AC-11.1, AC-11.7): course, term, section number as text ("01" stays "01"), optional CRN and Canvas ID, instructors.
- **Groups** (AC-11.3): select sections of the same course and term and name the group; the form only offers eligible sections.
- **Instructor accounts for Directors** (AC-01.2; REV-023 UI-003). Directors do not see the Admin area, so they provision instructors from **Sections**:
  - the **assign instructor** dialog (from [Assign] or the section form) searches existing accounts by name or username and, below the results, offers **[Create instructor account]**;
  - the **Instructors** tab lists the instructors of sections in the Director's scope, with **[+ Add instructor account]**.

  The reduced form has only: display name, username, email, and the section(s) in scope to assign. Creating the account generates a one-time password, shown once to the Director, which the instructor must change at first sign-in (as AC-02.6). If OIDC email linking is enabled, the instructor can sign in through OIDC instead (AC-02.5). The form has **no role, scope, sign-in-method, identity-linking, reset or deactivation controls**; those remain Administrator-only (§10.2). Both actions are audited.

### 10.2 Users and Roles

```text
Users                                                   [+ Add user]
 Name            Username   Roles                              Status
 Dr. A. Rivera   arivera    Instructor (2 sections)            Active
 Dr. K. Lee      klee       Director: CS (manage)              Active
──────────────────────────────────────────────────────────────────────────────
User: Dr. K. Lee
 Details [Edit]   Sign-in: Local ☑  OIDC ☑   [Reset password] [Deactivate]
 Linked identities: pemacs.app/auth · subject 7f3c…  [Unlink]   [+ Link identity]
 Role assignments
   Director · manage · Program: BS Computer Science          [Remove]
   [+ Add role]  Role [Director ▾] Access [Manage ▾] Scope [Program ▾] [BS CS ▾]
```

- Administrators manage everything here (US-01). This page is Administrator-only; Directors create and assign instructor accounts from Sections (§10.1).
- **Deactivate** confirms that all sessions end and both sign-in methods are refused (AC-01.4).
- **Per-method sign-in switches** state their effect ("Ends this user's OIDC sessions only", AC-02.9, AC-02.10).
- There is no self-registration page (AC-01.5).

### 10.3 Bulk Import Pattern (Courses, Sections)

1. Download the template; choose the file (parsed in the browser, architecture §8.2).
2. **Validation table:** every row with ✓ or the reason it is rejected (AC-11.2, AC-11.8).
3. "Create 47 valid rows; 3 rows will be skipped". Confirm.
4. Result summary: created and rejected counts, downloadable list of rejected rows with reasons (AC-11.9).

### 10.4 Terms, Sessions and Periods

```text
Terms (in sequence order)                                   [+ Add term]
 Seq  Code     Name               Year        Dates               Status
 10   FA2025   Fall 2025          2025–26     25 Aug – 12 Dec     Active
        FA25A1  Fall Accel. I     (session)   25 Aug – 17 Oct     Active
        FA25A2  Fall Accel. II    (session)   20 Oct – 12 Dec     Active
 11   SP2026   Spring 2026        2025–26     12 Jan – 8 May      Planned
Periods  [+ Add period]
 Fall 2025 including sessions  = FA2025, FA25A1, FA25A2
 Fall 2025 without sessions    = FA2025
```

- Order is by sequence, never by date or code (BR-R06). Sessions are indented under their parent and cannot have sessions (AC-05.3).
- A term's sequence is editable only while it is planned (database design §5.3).
- **Periods** are built by ticking terms and sessions (AC-05.2).

### 10.5 Colleges, Departments and Programs

A two-level tree (college → department) with programs listed under their owning unit (AC-04.1, AC-04.4). Renaming a program states that finalized reports keep the name they were finalized with (AC-04.2).

### 10.6 Frameworks

Agency → framework → framework version, with its outcomes and effective period (AC-09.1).

### 10.7 Settings

Institution-wide values with their current value, default and effective term: mean target, observation threshold, percentage target (BR-R11), diagnostic difference and low-N thresholds (BR-R12), instrument and course share thresholds (BR-R13). Each change uses the change dialog's effective-term field and states: "Finalized results keep the values they were finalized with." *k* = 5 is shown as fixed, with no control (AC-15.5).

### 10.8 Audit Log and System Status

- **Audit log** (AC-34.3): search by date range, user, action and entity; results paginated; each event expandable to its previous and new values. Free-text fields appear as "changed" (database design §5.11).
- **System status:** the last staging receipt and backup pull; whether local-only mode applies (D-100); corrections awaiting confirmation; ledger replay at the last startup. Read-only.

## 11. Reports and Visualization

### 11.1 Report Filters

All report pages share one filter bar (AC-29.2): term (with or without sessions, i.e. a period), program, course, section, PLO, CLO. Filters outside the MVP list are not shown.

### 11.2 Result Card

Every outcome result, at every level, uses one component:

```text
┌─ PLO 2  Design computing solutions ───────────────── OFFICIAL · Fall 2025 ─┐
│ Attainment  3.68 of 5        Mean target 3.75   ✗ below target             │
│ 76% of observations ≥ 3.00   Percentage target 75%   ✓ met                 │
│ 56 observations · 3 sections · 4 datasets · 1 section withheld (<5)        │
│ Coverage: 3 of 4 mapped CLOs assessed · 3 of 3 expected                    │
│ Diagnostic (equal-weighted CLOs): 3.41  · difference 0.27                  │
│ Indicators: ⚑ Instrument share ≥ 50% (Midterm Exam, 54%)                   │
│ [Distribution] [Contributions] [Trace] [Findings (1)] [How calculated]     │
└────────────────────────────────────────────────────────────────────────────┘
```

- **"OFFICIAL" or "PRELIMINARY"** in the card header, in text (AC-29.1).
- **Target comparisons** are stated in words (✓ met / ✗ below target), not colour alone. Each measure is compared separately (MR-38).
- **The diagnostic** is labelled as such and never larger or more prominent than official attainment (AC-24.3).
- **Indicators** are shown under their own label, separate from findings (AC-32.3). An instrument-share indicator names the instrument and its share only when the viewer is full-detail for that instrument's course; otherwise it reads "⚑ An instrument contributes ≥ 50% of observations", with no name, course or share (§11.5).
- **Different definitions** shown together are labelled (AC-28.3).

### 11.3 Section and Course Reports

- **Section report** (AC-29.5): per CLO: result card, distribution, contributions by instrument, exclusions by reason, and the section's status.
- **Course report** (AC-29.5, AC-29.6): pooled course results; a section breakdown subject to BR-R09; each section's instruments and observation counts; the note "Sections used different instruments; results are not like-for-like" when applicable.
- **Restricted viewers** see no section breakdown at all: their smallest unit is course × term (BR-R09). Suppressed course units read "Suppressed (fewer than 5 observations)" and "Suppressed to protect a small group" for complementary suppression, never an empty cell (AC-31.1). Full-detail viewers see a "Small population" badge (AC-31.2).

### 11.4 Program Report and Traceability

```text
Program report · BS Computer Science · Fall 2025 (incl. sessions) · PRELIMINARY
Methodology M-1.0 · Generated 1 Dec 2025          [Finalize report…] [Export…]
──────────────────────────────────────────────────────────────────────────────
 Summary: 6 PLOs · 4 meet the mean target · 1 below · 1 not assessed
 [Result card PLO 1] [Result card PLO 2] …
──────────────────────────────────────────────────────────────────────────────
 Coverage · Shared-course evidence · Withheld sections (listed separately from
 sections never imported, AC-23.3) · Statistical limitations
```

**Trace** (AC-30.2) opens a drill-down from a PLO:

**Trace depth depends on the viewer, course by course** (REV-023 UI-001; BR-R09, AC-03.2):

| Viewer, for a given course | Trace levels | Never shown |
|---|---|---|
| **Full-detail:** Directors with manage scope over the course's responsible program; Administrators | PLO → CLO → course × term → section or section group → instrument → evidence dataset | — |
| **Restricted:** everyone else, including Directors of other programs that include the course, read-only Directors and stakeholders | PLO → CLO → course × term, and stops | Section and section-group nodes, section numbers or identifiers, and instrument and dataset nodes. Aggregate counts that AC-30.1 and AC-15.4 require on the PLO card ("3 sections", "1 section withheld") remain. A course × term with fewer than 5 observations is suppressed, with complementary suppression (AC-31.1). |

Full-detail viewer:

```text
PLO 2 › CLO 2 of CSC 201 (course result 3.80, 40 obs)
          › CSC 201-01 (3.94, 27 obs) › Midterm Exam › Total score
          › CSC 201-02 (2.50, 4 obs) [Small population]
        › CLO 1 of CSC 330 (shared: also used by Mathematics) …
```

Restricted viewer (for example, a Mathematics Director viewing CSC 201):

```text
PLO 2 › CLO 2 of CSC 201 (course result 3.80, 40 obs)
        › CLO 1 of CSC 330 (shared: also used by Mathematics) …
```

- **The API enforces the same depth.** The visibility filter (architecture §11) removes section and instrument nodes, and their identifiers, from the report model before serialization, so a restricted viewer cannot obtain them from the API response either. The interface only renders what it receives.
- A viewer can be full-detail for one course and restricted for another in the same report; each course's branch follows that viewer's class for that course.
- Each level shows its result card in brief.
- **Shared-course evidence** is marked (AC-30.3).
- **Cross-program comparisons** carry a caution and are never sorted as rankings (AC-30.4).

### 11.5 Contribution Analysis

```text
Contributions to PLO 1 · Fall 2025 · 330 observations
 By instrument (shares sum to 100%)         Mode     Items  Obs   Share
   Midterm Exam (CSC 201)  ██████████████    Items    10     300   90.9% ⚑
   Capstone (CSC 499)      █                 Total    —      30     9.1%
 By course (shares sum to 100%)  CSC 201 90.9% ⚑ · CSC 499 9.1%
 Contributing CLOs (not shares; a dataset can reach several CLOs):  CSC 201 CLO 1, CSC 499 CLO 2
 Dichotomous share: 0%   Group-graded instruments: none
```

- Instrument and course shares are exclusive and may be shown as bars (MR-42). **CLOs are listed without percentages** (AC-25.3).
- Each instrument shows its mode, mapped item count and observations (AC-18.5, AC-25.1).
- Warnings name the threshold used ("≥ 50%, institution setting") (AC-25.5).

**Visibility of contribution detail (REV-024 UI-004; BR-R09, AC-03.2).** An instrument belongs to one section or section group, so its name, mode, item count, observations and share are detail below course × term. Contribution analysis therefore follows the same per-course rule as the trace (§11.4):

| Element | Course where the viewer is full-detail | Course where the viewer is restricted |
|---|---|---|
| Instrument rows: name, mode, mapped item count, observations, share | Shown (AC-25.1, AC-18.5) | **Absent.** The course's instruments are summarized as one line: "Instruments in CSC 201 (detail not available at your access level)", with the course's observations |
| Course share and course warning | Shown | Shown (course × term is the restricted unit), subject to suppression below 5 observations (AC-31.1) |
| Instrument-share warning | Names the instrument and its share | Unattributed: "An instrument contributes ≥ 50% of observations", with no name, course or share value |
| Group-graded flag | Names the instrument | "Includes group-graded evidence" on the course line, without naming the instrument |
| Contributing CLOs | Listed | Listed (course-level outcomes, not section detail) |
| Dichotomous share | Outcome-level percentage | The same outcome-level percentage (an aggregate over the whole outcome) |
| Instrument chart and its table | Shown | The instrument bars of restricted courses are replaced by the course's single line; the table matches |

- **One rule, every output.** The visibility filter (architecture §11) applies this to the report model before serialization, so the cards, tables, charts, API responses and exports (R-06 contribution CSV and Markdown) all receive the same filtered model. A restricted course's instrument names, identifiers, item counts and instrument-level shares appear in none of them.
- **Mixed scope.** In one program report, a Director may be full-detail for CSC 201 and restricted for MAT 210: CSC 201 keeps its full instrument analysis, and MAT 210 shows only its course line.
- **Shares still sum to 100%** across the instrument and course-line rows together, so the bar chart stays exclusive (MR-42).

### 11.6 Charts

Four chart types, all bar-based, all rendered from the filtered report model (architecture §11) and each paired with a table (AC-29.3):

| Chart | Shows | Accessible alternative |
|---|---|---|
| Histogram | Pooled distribution of normalized scores | Table of value and observation count |
| Actual versus target | Attainment against each target | Table of measure, value, target, met |
| Contribution | Instrument and course shares | Table as in §11.5 |
| Official versus diagnostic | The two values and their difference | Table |

Every chart states its period, methodology version, N (observations) and meaning in its caption (AC-29.3). Charts use patterns as well as colour, and their colours pass 3:1 contrast against the background (WCAG 1.4.11).

### 11.7 Finalizing a Program Report and Snapshots

```text
Finalize program report · BS Computer Science · Fall 2025 (incl. sessions)
──────────────────────────────────────────────────────────────────────────────
 Included: 38 finalized sections. Not included: 2 sections not finalized
 (CSC 310-02 Submitted, CSC 412-01 course pending assignment)  [List]
 After finalization this report cannot change. A correction under the
 small-population rule would reissue it with a note.     [Cancel] [Finalize]
```

- The snapshot page lists finalized reports per period, each with its date, methodology version and a "Reissued: amended under the small-population rule" label where applicable (AC-16.6, AC-28.4).
- Opening a snapshot shows the report as finalized, with names as they were then (AC-04.2).

## 12. Findings

```text
Findings · PLO 2 · BS Computer Science · Fall 2025 (official report of 12 Dec)
──────────────────────────────────────────────────────────────────────────────
 ⓘ Do not include student names, IDs or any information about individual
   students. Do not quote the statistics of individual small sections.
 [ Finding text …                                                         ]
                                                         [Cancel] [Save]
 Existing findings
   K. Lee · 14 Dec 2025 · "Design scores improved after…"     [Edit]
   ⚠ Needs your review: the text was removed after a correction under the
     small-population rule. Please rewrite it.                [Rewrite]
```

- **Where:** a "Findings" button on each result card opens this panel for that result (AC-32.1). Instructors: section and CLO; Directors: course, CLO, PLO, program, period.
- **Link:** the panel states the result or report version it is linked to (AC-32.2).
- **Warning** (AC-32.4), extended to small-section statistics (database design §7.3).
- **Needs review** (D-103 – D-105): flagged findings show the fixed notice and appear in the author's task list.

## 13. Export (Watermark-Ready)

Watermark-specific packaging is deferred (D-047; AC-33.4). The MVP's **general export** (R-06) is what users take to Watermark.

```text
Export · BS Computer Science · Fall 2025
──────────────────────────────────────────────────────────────────────────────
 Source: (●) Finalized report of 12 Dec 2025   ( ) Current preliminary results
 Contents: Markdown report + CSV files (PLO results, course CLO results,
           contributions, distributions, findings)
 ⓘ Your view applies: values hidden from you are hidden in the export.
                                                   [Cancel] [Download ZIP]
```

- A preliminary package is labelled preliminary inside every file (AC-33.2).
- **Restricted courses** appear in the export only at course level: no section rows and no instrument rows or names in the contribution CSV or the Markdown report (§11.5).
- A full-detail viewer's export with small-population detail is labelled "Contains small-population detail — restricted distribution", and the dialog says so before download (AC-31.4).
- The help panel explains how to paste the Markdown into Watermark or upload the CSVs.

## 14. Communicating Results and Limitations

### 14.1 Wording Rules

| Rule | Example |
|---|---|
| Observations, not students | "56 observations", never "56 students" (AC-26.3) |
| Scale stated | "3.68 of 5" |
| Preliminary always labelled | "Preliminary: includes evidence not yet finalized" |
| No evidence is never zero | "Not assessed", never "0.00" (AC-21.1) |
| Diagnostic named as diagnostic | "Diagnostic (equal-weighted CLOs)" (AC-24.3) |
| Indicators are not findings | "Indicator: instrument share ≥ 50%" |
| No inferential claims | No significance, confidence or trend language (AC-26.5) |
| Plain terms with definitions | "CLO" has an inline definition on first use per page |

### 14.2 Result States

| State (AC-23.1) | Shown as | Explanation on the card |
|---|---|---|
| Calculated | the value | Target comparison follows |
| Below target | the value, "✗ below target" | A calculated result, not a missing one |
| Incomplete coverage | the value, "Incomplete coverage: 3 of 5 expected CLOs assessed" | AC-23.2 |
| Insufficient evidence | "Insufficient evidence" | No valid observations in mapped evidence |
| Not assessed | "Not assessed" | No evidence mapped for the period |

### 14.3 "How This Was Calculated"

A collapsible panel on every result card explains, in plain language: which evidence was included (finalized only, direct only, terms in the period), that each observation counts once even when reached by several paths, the targets used and where they came from, and the methodology version. It links to the statistical-limitations statement. It never shows SQL, tables or version identifiers; Administrators can additionally see the snapshot or result manifest.

### 14.4 Numbers

All values are formatted on the server (UI-06): 2 decimals, half-up from the exact value (AC-26.6); percentages to 2 decimals in tables and whole numbers on cards, with the exact table value available.

## 15. Accessibility (WCAG 2.2 AA; NFR-USA-004)

**Conformance statement.** The design targets WCAG 2.2 Level AA, **except** SC 2.2.1 for the 12-hour absolute session limit, which the owner accepted as a documented exception (D-109; §15.3). The idle limit meets SC 2.2.1. The accessibility statement in the user guides states the exception; no document or page claims unqualified AA conformance (REV-023 §5).

### 15.1 Criteria Requiring Specific Design

| Criterion | How the design meets it |
|---|---|
| 1.1.1 Non-text content; 1.4.1 Use of colour | Charts have data tables (§11.6); status, targets and indicators use words and icons as well as colour |
| 1.3.1 Info and relationships | Mapping grids and report tables are real tables with headers and captions; forms use labels and fieldsets |
| 1.4.3, 1.4.11 Contrast | Text ≥ 4.5:1; chart marks and focus indicators ≥ 3:1 |
| 1.4.10 Reflow; 1.4.4 Resize | Layout reflows to 320 CSS px for reading; wide grids scroll inside their own region with sticky headers |
| 2.1.1 Keyboard | Every action, including mapping and file choice, works by keyboard; no hover-only content |
| 2.2.1 Timing adjustable | The idle-timeout warning (§15.3); the 12-hour absolute limit is a documented exception (D-109) |
| 2.4.3, 2.4.7, 2.4.11 Focus | Logical order; visible focus; sticky header and help panel never cover the focused element |
| 2.5.7 Dragging movements | No drag interactions anywhere; ordering (performance categories) uses up/down buttons |
| 2.5.8 Target size | Interactive targets at least 24 × 24 CSS px, including grid checkboxes |
| 3.2.6 Consistent help | Help panel in the same place on every page (UI-10) |
| 3.3.1, 3.3.3 Errors | Inline messages and an error summary with suggestions (§7.2) |
| 3.3.7 Redundant entry | Declarations and filters are carried forward within a task |
| 3.3.8 Accessible authentication | Password managers and paste allowed; TOTP code can be pasted; no cognitive test |
| 4.1.3 Status messages | Autosave, preview results and validation counts are announced through live regions |

### 15.2 Verification

- Automated: axe-core in the Playwright end-to-end tests on every screen in §4.3 (architecture §4).
- Manual, before release: keyboard-only walk-through of the instructor path and the Director review; screen-reader review with NVDA on Windows and VoiceOver on macOS.

### 15.3 Session Timeouts

The approved timeouts are 30 minutes idle and 12 hours absolute (D-093).

- **Idle:** two minutes before expiry, a dialog says "You will be signed out in 2:00 for security. [Stay signed in]". Activity anywhere in the page, including typing and ticking mappings, resets the timer. This meets WCAG 2.2.1 for the idle limit.
- **Absolute:** 15 minutes before the 12-hour limit, a banner warns that the session will end and that saved work is safe. Saved drafts are on the server, so signing in again resumes them; an **in-progress file import** is lost and must be re-chosen. The absolute limit cannot be extended, which WCAG 2.2.1 allows only for limits of 20 hours or more or where the limit is essential. **The owner kept the 12-hour limit as a documented conformance exception (Q-81, D-109)**; the accessibility statement in the user guides records it.

### 15.4 Responsive Design

| Width | Support |
|---|---|
| ≥ 1280 px (desktop) | Primary; all screens |
| 768 – 1279 px (tablet) | Full support (SRS §2.3): navigation collapses to a menu; help panel becomes an overlay; mapping grids scroll horizontally with sticky first column |
| < 768 px (phone) | Reading reports and the task list; editing screens show a notice recommending a larger screen, without blocking |

## 16. Frontend Structure and Libraries (ADR-014)

| Concern | Choice | Why |
|---|---|---|
| Accessible UI primitives | **React Aria Components** (Adobe) | WCAG-oriented keyboard, focus and screen-reader behaviour for dialogs, menus, tabs, comboboxes, tables, date and file inputs; unstyled, so the visual design stays ours |
| Styling | CSS Modules with design tokens (colour, spacing, type) | No runtime styling library; tokens enforce contrast |
| Charts | **In-house SVG components** for the four bar-based charts (§11.6); no charting library | Four simple chart types; full control of accessibility and of the exact server values; no dependency (spec §6.3; `CLAUDE.md`: no unnecessary dependencies). This settles the "charting library chosen in Phase 6" left open by architecture §4. |
| Routing | React Router | Standard; route-level code splitting |
| Server state | TanStack Query | Caching, refetch after mutations, uniform handling of 412 conflicts and errors |
| API client | Generated from OpenAPI (architecture §5.2) | One contract |
| Import adapters | `importers/` library (architecture §8.3) | Unchanged |

Feature modules mirror architecture §5.2: `admin`, `curriculum`, `sections`, `evidence`, `mapping`, `workflow`, `reports`, `findings`, plus `shell` (layout, navigation, help, session) and `ui` (shared components: result card, status badge, change dialog, bulk import, chart and table pairs).

## 17. Usability Verification (NFR-USA-001 – NFR-USA-003)

A moderated usability test in Phase 9, on staging with synthetic data:

- **Participants:** at least 5 faculty who have not used the application, and 2 Directors.
- **Tasks:** instructors import a synthetic gradebook, map, check and submit, then copy mappings to a second section; Directors return one assessment, finalize another and find a PLO's contributing instruments.
- **Success:** each instructor completes the import → map → submit task with in-app help only (SRS §5); time and interaction counts are compared with §6.1; every problem found is logged and triaged.
- **Earlier check (Phase 8):** a clickable prototype of the workspace is walked through with the owner before the full build.

## 18. Requirements Addressed

| Spec Phase 5 item | Section |
|---|---|
| Administrator dashboard | §5.3 |
| Director dashboard | §5.2, §5.4 |
| Instructor dashboard | §5.1 |
| User and role management | §10.2; §10.1 (Directors' instructor accounts) |
| Academic term management | §10.4 |
| Program management | §9.1, §10.5 |
| PLO and accreditation outcome management | §9.1, §9.2, §10.6 |
| Course and CLO management | §9.4, §9.2 |
| Curriculum mapping | §9.3, §9.5 |
| Course-section management | §10.1, §10.3 |
| Canvas assessment import | §6.3 |
| Standardized file import | §6.4 |
| Assessment instrument-to-CLO mapping | §6.5 |
| Assessment evidence validation | §6.6 |
| Assessment result preview | §6.7 |
| Assessment submission and review | §6.8, §8 |
| Reporting and visualization | §11 |
| Assessment contribution analysis | §11.5 |
| Findings documentation | §12 |
| Watermark-ready report export | §13 (general export; Watermark packaging deferred, D-047) |

| Area | Requirements |
|---|---|
| Usability and accessibility | NFR-USA-001 – NFR-USA-004; spec §6.2 |
| Access and administration | US-01 – US-05, AC-03.1 – AC-03.3 (presentation) |
| Curriculum | US-06 – US-10 |
| Sections | US-11 |
| Evidence and mapping | US-12 – US-20 |
| Results | US-21 – US-26 (presentation) |
| Workflow | US-27, US-28 |
| Reports, findings, export | US-29 – US-33 |
| Governance | US-34; architecture §9.1 (correction status) |

## 19. Assumptions

| ID | Assumption | To be confirmed |
|---|---|---|
| UA-01 | Instructors import from a desktop or laptop; tablets are used mainly for review | Usability test (§17) |
| UA-02 | An instructor may submit evidence only for sections assigned to them; rows of other sections in a combined-shell file are discarded in the browser without being counted on screen | Consistent with architecture §7 (S) |
| UA-03 | Total mode is the right default for a new instrument | Owner review of this draft; it is a UI default, not a methodology rule, and the mode is always shown |
| UA-04 | English only | — |

## 20. Risks

| Risk | Level | Mitigation |
|---|---|---|
| Instructors misunderstand Total versus Items weighting | Medium | Inline explanation, confirmation on mode change, disclosure in contribution analysis (R-01) |
| Mapping grids are hard to use for courses with many CLOs and questions | Medium | Sticky headers, per-instrument grids, copy from another section; checked in the usability test |
| A browser crash or timeout during import loses the chosen file's work | Low | The file is still on disk; re-choosing it is one step; drafts already saved are unaffected |
| Small-section wording is misread as an error | Low | Neutral wording and an explanation link |
| In-house charts take more effort than a library | Low | Four bar-based charts only; shared table component |

## 21. Open Questions

| ID | Question | Recommendation |
|---|---|---|
| Q-80 | **Terminology and name.** (a) Should the interface say "PLO" (the specification's term) or "SLO" (DSU's usual term, glossary)? (b) What application name should the header show? The domain is `pemacs.app`. | **Answered (D-108).** (a) "PLO", with the help text "also called SLO at DSU". (b) Header: **Argos**; browser title: **Argos Program Assessment**. |
| Q-81 | **Absolute session timeout and WCAG 2.2.1.** The approved 12-hour absolute timeout (D-093) cannot be extended by the user, which WCAG 2.2.1 permits only for limits of 20 hours or more or where the limit is essential. Keep 12 hours with a 15-minute warning and server-side drafts (a documented conformance exception), or raise the absolute limit to 20 hours? | **Answered (D-109): kept.** 12 hours, with the 15-minute warning and server-side drafts, documented as a conformance exception (§15.3). |

## 22. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-01 | First draft, for independent review |
| 0.2 | 2026-12-01 | Q-80 answered (D-108): "PLO" with an SLO note; application name Argos, browser title Argos Program Assessment. Q-81 answered (D-109): 12-hour absolute timeout kept as a documented WCAG 2.2.1 exception. No questions open. |
| 0.3 | 2026-12-01 | REV-023 (UI-001 – UI-003), all accepted: trace depth by viewer class, with no section or instrument nodes for restricted viewers (§11.4); correction status by server state and backup mode (§7.5); Director entry point for instructor accounts from Sections (§10.1, S-19a). Conformance statement with the D-109 exception (§15, UI-11). |
| 0.4 | 2026-12-01 | REV-024 (UI-004) accepted: contribution analysis, indicators, charts, API responses and exports show instrument detail only for courses where the viewer is full-detail; restricted courses appear as one course line (§11.2, §11.5, §13, S-10). |
| 1.0 | 2026-12-01 | Approved by the owner (D-110); content unchanged from v0.4. Approved without a further follow-up review of the REV-024 correction. |
| 1.1 | 2026-12-07 | Amended by owner decision D-131 (I-8): an Administrator in the BR-R15 fallback may return an assessment for revision (§6.2 state diagram; §8.3 actions). |
