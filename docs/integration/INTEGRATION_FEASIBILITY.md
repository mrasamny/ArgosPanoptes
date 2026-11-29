# External Integration Feasibility — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/integration/INTEGRATION_FEASIBILITY.md` |
| Version | 1.0 (approved, D-091) |
| Date | 2026-11-28 |
| Phase | Phase 3 — External Integration Feasibility |
| Author | Claude Code (development agent) |
| Baseline | SRS v1.4 (D-090); methodology M-1.0 (D-085); decisions D-001 – D-091 |
| Status | **Approved by the owner (D-091), 2026-11-28.** Phase 3 is complete. Desk research only: no LTI registration, sandbox or representative export files were available; formats and file pairs are confirmed with test-only files before Phase 7 (D-087). Owner decisions D-086 – D-090; reviews REV-012 – REV-014. |

## 1. Summary

**Recommendation: file-based import is the MVP integration path, and the only one that delivers the evidence the methodology needs.** This confirms D-045 on stronger grounds.

| Mechanism | Feasible at DSU now? | Delivers assignment scores? | Question-level? | Rubric criteria? |
|---|---|---|---|---|
| Canvas REST API (OAuth 2.0, API developer key) | **No.** DSU permits no REST key (D-045). | Yes | Yes (Classic); reports (New) | Yes |
| LTI 1.3 / LTI Advantage | **Not yet** (registration unavailable) | **Only for assignments the tool itself created** | No | No |
| Canvas file exports, uploaded by instructors | **Yes** for the Gradebook CSV; rubric export needs Enhanced Rubrics (§4) | Yes (Gradebook CSV) | **Provisional** (Student Analysis CSVs; attempt selection and item maxima conditional, §5.3, §5.5) | **Provisional** (Bulk Download Rubrics CSV, if Enhanced Rubrics is on) |

**Key findings:**

1. **LTI 1.3 cannot read Canvas-native evidence.** Canvas restricts Assignment and Grade Services to line items the tool owns. Even when DSU approves an LTI registration, it adds sign-on from Canvas and an opaque roster without sections. It cannot fetch scores of instructors' existing assignments, quizzes or rubrics. Automated retrieval of that evidence requires a REST API developer key, which DSU does not permit.
2. **Canvas exports are documented for every evidence type the MVP needs,** but only the overall-score path is unconditional. §5.6 states each format's status:
   - the Gradebook CSV provides overall scores;
   - the Classic and New Quizzes Student Analysis CSVs provide per-question points, **provisionally**: question-level import is limited to quizzes whose graded attempt can be identified unambiguously (§5.3), and New Quizzes item maxima depend on a join key not yet observed (§5.5);
   - the Bulk Download Rubrics CSV provides per-criterion points **where Enhanced Rubrics is enabled** (§4).

   Formats and pairs not confirmed with test files before Phase 7 (D-087) are not supported in the MVP; their evidence falls back to the standardized CSV or manual entry (US-14).
3. **Every performance export contains student identifiers.** They are sanitized in memory under the approved rules (MR-11, AC-13.11).
4. **Two approved assumptions needed adjustment:**
   - quiz and rubric files may not list every eligible student, so they cannot establish the small-population count. **Decided (D-086):** for these imports the instructor declares each section's eligible-student count; PRV-013 and BR-R07 are amended (SRS v1.2, AC-13.13);
   - quiz files may contain several attempts per student (§5.3).
5. **Watermark is set aside for now (D-088).** The desk findings are kept in §6 as background only; no Watermark-specific export or decision is pursued, and the general export (R-06) is unchanged.

## 2. Method and Evidence Standard

Spec §7 Phase 3 forbids treating undocumented capabilities as established. Every claim is labelled:

| Label | Meaning |
|---|---|
| **D** | Documented in current official Instructure or Watermark documentation, or verified in Canvas's open-source code |
| **S** | Secondary: an institutional help page or community forum post |
| **U** | Unverified: inference, conflicting sources, or not found |

**Limitations of this phase:**

- **No representative data.** There was no LTI registration and no DSU sandbox (AS-08), and no export files were supplied. File layouts are therefore documented, not observed. §8 lists what a sandbox must confirm before Phase 7 finalizes the MVP.
- **Watermark sources.** Watermark's support site refused automated access. Watermark claims marked D rest on search-engine excerpts of official pages and would need confirming in a browser if Watermark is taken up again (D-088).
- **Research date.** Research was performed on 2026-11-28. Instructure guide dates are the pages' recorded modification dates. Sources are listed in Appendix A.
- **Privacy.** Searches used only generic product terms. No DSU, personal or student data was sent anywhere.

## 3. Canvas Integration Mechanisms

### 3.1 REST API with OAuth 2.0

| Aspect | Finding | Label |
|---|---|---|
| Authorization | An admin-created **API developer key**; per-user OAuth 2.0 authorization-code flow; access tokens expire after 1 hour and are refreshed; revocable through `DELETE /login/oauth2/token` | D |
| Scopes | Enforced when enabled on the key; out-of-scope requests return 401; `include[]` parameters need "Allow Include Parameters" | D |
| Rate limits | A cost-based quota per access token; `X-Request-Cost` and `X-Rate-Limit-Remaining` headers; 429 when exhausted | D |
| Instructor-level access | Tokens act with the authorizing instructor's permissions, so no unrestricted administrative access is needed. Creating the key needs a root-account admin. | D |
| Data | Submissions with `include[]=rubric_assessment` (criterion scores) and `submission_history`. For Classic Quizzes, `submission_data` holds per-question points (S). Classic quiz reports API; New Quizzes reports API (`student_analysis`, CSV or JSON), whose contents are U | D / S / U |
| **DSU feasibility** | **Not permitted** (D-045). Personal access tokens are also prohibited. | — |

### 3.2 LTI 1.3 / LTI Advantage

| Aspect | Finding | Label |
|---|---|---|
| Installation | An LTI developer key created by a root-account admin, deployed to an account, sub-account or course. A course-level install by client ID still needs the admin-created key. | D (prerequisites U) |
| Tokens | OAuth 2.0 client credentials, using a JWT signed with the tool's key. Tokens belong to the tool installation, not to a user. | D |
| Assignment and Grade Services | A tool "can only access line items that are associated with their tool". The list is filtered by the tool's client ID, and other columns return 412. A result holds only `resultScore`, `resultMaximum`, `userId` and `comment`, with **no question or rubric data**. | D (and source code) |
| Names and Role Provisioning | Opaque LTI user IDs, roles, status, and privacy-dependent names and emails. **No section membership.** Whether the Test Student appears is U. | D / U |
| REST access through an LTI key | **None.** The scopes issuable to an LTI key cover LTI services only, not `/api/v1` submissions, quizzes, rubrics or outcomes. | D (source code) |
| Placements | Course navigation, assignment selection, and link selection | D |

**Conclusion.** An LTI-only integration can provide:

- launch and sign-on from inside Canvas;
- a roster without sections;
- scores of assessments **delivered through the tool itself**.

It cannot retrieve the evidence instructors already have in Canvas. When DSU makes LTI 1.3 available, its value to this application is convenience (launching from Canvas), not data. **Recommendation:** no LTI in the MVP (IMP-006 stays post-MVP). Record a REST API developer key as the institutional prerequisite for any future automated retrieval.

### 3.3 Cross-Listing and Sections

- **Gradebook CSV:** has a Section column (D). How a student in several or cross-listed sections appears is U.
- **Classic Student Analysis:** includes `section`, `section_id` and `section_sis_id` (S).
- **New Quizzes Student Analysis:** includes `SectionSISID` with SIS permission, and section information (D).
- **Rubric CSV:** section columns are U.

The approved rules apply unchanged: split by section during transient processing; otherwise use a declared same-course section group; reject cross-listings of different courses that cannot be split (D-021).

**Files without a usable section column** (REV-012 INT-001-04). Choosing one section for a file that might contain several would merge observations and apply the wrong eligible count, and could retain evidence from a section below 5. Attribution therefore follows the file's provenance, not a free choice:

- **One section** only when the instructor attests that the file was exported from a Canvas course shell containing only that section.
- **Otherwise** the file is attributed to a declared same-course section group made of all sections in the shell (D-021, AC-13.5), with one declared eligible count for the group (AC-14.2), or the import is rejected. A shell combining different courses is rejected.

The attestation is audited with the declaration. The application cannot independently confirm a shell's composition, because its section records are not linked to Canvas shells; the attestation is the same kind of control as the eligible-count declaration (D-086). §8 item 6 checks whether Canvas can restrict these exports to one section.

## 4. Capability Matrix

Columns follow spec §7 Phase 3.

| Artifact | API endpoints (REST; not permitted at DSU) | Permissions | Metadata available | Overall scores | Question-level scores | Rubric criterion scores | Export formats (instructor) | Institutional configuration | Identifiable data in source | Recommended import and sanitization | Known limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Assignment** | Assignments (`points_possible`); Submissions | Instructor (teacher role) | Name, points possible (row 3 of the CSV, S), assignment group | **Yes:** Gradebook CSV (D) | n/a | See Rubric | Gradebook CSV: Grades → Export (D) | None | Student name, Canvas ID, SIS User ID, SIS Login ID, Section, Integration ID (D) | Parse in memory; drop identifier columns; exclude Test Student and inactive or concluded rows (exported only if shown, D); "EX" → excused; count eligible students per section; build per-column distributions; discard file | Points only; latest submission only; **no missing or late flags** (U); post-penalty scores only; total and assignment-group columns are not mappable (MR-09) |
| **Classic Quiz** | Quiz reports (`student_analysis`, `item_analysis`); Submissions `submission_history` | Instructor | Question ID and text in column headers (S); points per question not documented in this file (U) | Yes (Gradebook CSV; Student Analysis "score") | **Yes:** Student Analysis CSV, a points-earned column per question (D, layout S) | n/a | Student Analysis CSV, Item Analysis CSV (aggregates; MC and T/F only; first attempt) (D); QTI 1.2 ZIP of definitions (D) | None | name, id, sis_id (with SIS permission), section (S) | As above, per question, but the eligible count comes from the instructor's declaration (D-086); select the graded attempt or decline question-level import (§5.3, D-089); take question maxima only from a matched definition source, the QTI 1.2 export (provisional, §5.5). Unmatched questions are excluded and listed (AC-13.9); the Gradebook total is never used to infer question maxima. | Several attempts may be listed (S/U); on-screen statistics capped at 100 questions or 1,000 attempts, but the CSV is unaffected (D); edits after submission distort statistics (D) |
| **New Quiz** | New Quizzes reports API (`student_analysis`, CSV or JSON) (D; contents U); Items API (definitions, `points_possible`) | Instructor | Quiz and Item Analysis CSV gives `PossiblePoints` per item, but **omits** items still ungraded for at least half of submissions (S, §5.5); the Student Analysis item key is U | Yes (Gradebook CSV; Student Analysis overall score) | **Yes:** Student Analysis CSV, points earned per item per attempt, with Status (D) | Via rubric if attached | Student Analysis CSV; Quiz and Item Analysis CSV; Outcomes Analysis CSV (D); QTI export (D) | None | SISID and SectionSISID (with permission) (D); names and logins U | Parse in memory; eligible count from the instructor's declaration (D-086); map Status: *Graded* → valid; *Not Graded* → ungraded; *Not Attempted* → missing; *No Answer* → see §5.4; take maxima from the Item Analysis CSV or the QTI export (pairing, §5.5, provisional) | Some item types "Not supported" (D); Test Student attempts cannot be reset and affect reports (D); per-attempt rows (§5.3) |
| **Rubric-scored assignment** | Submissions `include[]=rubric_assessment`; Rubrics | Instructor | Criterion name, rating name, points (scored rubrics) (D) | Gradebook CSV | n/a | **Yes:** Bulk Download Rubrics CSV, per student per criterion (D), **conditional on Enhanced Rubrics** | CSV, one assignment at a time; options: all students, completed only, incomplete only (D) | **Enhanced Rubrics enabled.** On by default, but administrators may turn it off until it is enforced on 2026-12-19 (S). Without it: the standardized CSV or manual entry (US-14). | Student IDs, optional student name (D) | Eligible count from the instructor's declaration (D-086); criteria become item-level components; rubric minimum level recorded (MR-02); instructor declares group-graded (D-063) | Unscored rubrics have no Points column, so they are not usable as evidence without an approved conversion (MR-04); section columns U; group-graded flag not in the file (U) |
| **Graded survey** | Quiz or submission APIs | Instructor | — | Completion points | Responses may be anonymous | n/a | Gradebook CSV; survey Student Analysis | None | As quizzes | **Indirect evidence** only (D-028); not used in official attainment | Points measure completion, not achievement |
| **QTI / Common Cartridge / course export** | Content migrations | Instructor | **Definitions:** question text, points; course content including rubrics | **No** (D for course export; inferred for QTI) | No | No | QTI ZIP (Classic 1.2; New Quizzes); IMSCC (D) | None | None expected (U) | **Definition source only:** question maxima for Classic and New Quizzes pairing (IMP-005, AC-13.9; provisional, §5.5) | Exports expire after 30 days (D); courses over 20 GB cannot be exported (D) |
| **Canvas Outcomes / Learning Mastery Gradebook** | Outcome results and rollups | Instructor (feature option) | Outcome names | Calculated mastery per outcome, not raw scores (D/S) | No | Indirectly (aligned rubrics) | LMGB CSV (D); New Quizzes Outcomes Analysis (D) | Course feature option; outcomes not yet used at DSU (D-046) | Student name, ID, SIS ID (D) | **Not used as evidence:** values are computed by Canvas's own methods and conflict with MR-01 – MR-22. Future source only (IMP-013). | Section handling U |

## 5. Recommended File-Based Workflow

### 5.1 Files by Evidence Type

| Evidence | Performance file | Definition or maxima | Eligible-student count (MR-11) |
|---|---|---|---|
| Assignment overall scores | Gradebook CSV | Points Possible row (S) | Gradebook rows (all active students listed) |
| Classic Quiz questions (provisional) | Student Analysis CSV | QTI 1.2 export (pairing, IMP-005; §5.5) | Instructor's audited declaration (D-086): the file may list only students who attempted |
| New Quiz items (provisional) | Student Analysis CSV | Quiz and Item Analysis CSV (`PossiblePoints`), or the New Quizzes QTI export (§5.5) | Instructor's audited declaration (D-086) |
| Rubric criteria (provisional; Enhanced Rubrics) | Bulk Download Rubrics CSV | Rubric points in the file (scored rubrics) | Instructor's audited declaration (D-086): "completed only" omits students |
| Anything else | Standardized CSV or manual entry (US-14) | Declared in the template | Audited declaration (PRV-013) |

### 5.2 Sanitization Pipeline

This applies the approved rules; it adds none:

1. Receive the upload and process it in memory within one request (AC-13.11).
2. Detect the format from the column signature; reject unknown, malformed or macro-enabled files (AC-13.6).
3. Split rows by section or section group (D-021).
4. Exclude the Test Student and inactive or withdrawn rows; classify statuses by R-02 (MR-06).
5. Establish eligible students per section: count Gradebook CSV rows, or take the instructor's declaration made in the same submission for quiz, rubric and anonymous imports (D-086, AC-13.13, AC-14.2), checked against the largest component N. Withhold sections below 5 (MR-11).
6. Normalize valid scores (MR-01 – MR-03) and accumulate frequency tables per component. Identifiers are never copied into these structures, and row order is not preserved (PRV-004).
7. Discard the file and all intermediate data; show the preview (AC-13.4).

D-041 prefers client-side sanitization. Phase 4 decides where steps 2 – 6 run.

### 5.3 Multiple Attempts

- **Classic Quizzes:** the Student Analysis CSV "counts all student attempts" (D), and per-attempt row layout is S/U.
- **New Quizzes:** the Student Analysis includes "each student's individual attempt" (D).
- **Approved rule:** use "the attempt Canvas records as the grade" (MR-08). For per-question data this means the attempt whose score Canvas kept.

**v0.1 – v0.2 were wrong here** (REV-012 INT-001-02). Matching an attempt's total against the kept score does not identify the attempt: attempts scoring (5, 0) and (0, 5) on two questions both total 5 but give different question distributions. Attempt numbers help only when the grading policy is known, and the files may not state it.

**Attempt-selection rule (approved, D-089).** The instructor states the quiz's Canvas scoring policy at upload, as group grading is declared today (D-063). Selection is then deterministic, or question-level import is declined:

| Situation in the file | Question-level evidence |
|---|---|
| Every student has exactly one attempt | That attempt, whatever the policy |
| "Keep latest" | Each student's highest-numbered attempt. Declined if the file has no attempt number. |
| "Keep highest" | Each student's attempt with the highest total. **Declined** if any student has two or more attempts sharing that total with different question scores. Tied attempts with identical question scores are not ambiguous. |
| "Average of all attempts" | **Declined**: no single attempt is the graded one |
| Policy not stated, and any student has more than one attempt | **Declined** |

- **A decline applies to the whole quiz in that upload**, never to individual students. Dropping only the ambiguous students would leave a selected subset of the class.
- The quiz's overall score from the Gradebook CSV remains usable whenever question-level evidence is declined.
- The preview names the reason, for example "attempts tied at the kept score with different question scores".
- No Gradebook comparison is needed, so the rule fits D-086.

Under this rule, MR-08 is satisfied wherever question-level evidence is accepted, and never guessed. Whether attempt numbers and per-attempt rows are present is checked with test files (§8 items 2, 3 and 5).

### 5.4 Status Mapping to R-02

| Source value | R-02 classification |
|---|---|
| Gradebook "EX" | Excused (excluded) |
| Gradebook blank | No score (excluded): the export does not distinguish missing from ungraded (U) |
| Gradebook 0 | Valid 0. An auto-assigned missing zero cannot be distinguished, but R-02 treats both as valid. |
| Test Student row | Excluded |
| Inactive or concluded rows | Excluded if exported (D: only when shown) |
| New Quizzes *Graded* | Valid at points earned |
| New Quizzes *Not Graded* | Ungraded (excluded) |
| New Quizzes *Not Attempted* | Missing (excluded) |
| New Quizzes *No Answer* (item skipped within a submitted attempt) | Valid 0 **if** points earned is 0 (rule 4); **U until sandbox-verified** |
| New Quizzes *Not Supported* / *N.A.* | Item excluded and reported; the instructor is told the item type cannot be used |

**Limitation recorded.** The Gradebook export holds post-penalty scores only, so MR-08's "pre-late-penalty where the source provides them" does not apply to file imports.

### 5.5 Definition and Performance Pairing (IMP-005)

| Pairing | Purpose | Status |
|---|---|---|
| New Quizzes: Student Analysis + Quiz and Item Analysis | `PossiblePoints` per item | **Provisional.** Item Analysis omits items still ungraded for at least half of submissions and reduces the reported quiz maximum accordingly (S: official guide, read through search excerpts). Item Analysis has an ItemID column (D); the Student Analysis does not document one (U). |
| New Quizzes: Student Analysis + New Quizzes QTI export | Points per item, including items omitted from Item Analysis | **Provisional.** Join key U. |
| Classic Quizzes: Student Analysis + QTI 1.2 export | Question maxima, if the Student Analysis lacks them | **Provisional.** Question IDs in Student Analysis headers (S). |

**Rules (REV-012 INT-001-01):**

- **Matching is by a stable item key only,** never by question text or position. A pair is supported only after test files show such a key (§8 item 3). Until then, every pair above is provisional.
- **An item without a matched maximum is excluded from calculation and listed in the preview** (AC-13.9). It is never normalized against an inferred maximum. The quiz's total maximum is never used to infer item maxima, because Item Analysis may report a reduced total.
- **Fallback for items omitted from Item Analysis:** the QTI export, uploaded in the same submission. If neither file supplies a matched maximum, the item stays excluded and listed, so the instructor can fix the source or enter that item's evidence through the standardized CSV (US-14).
- The user uploads all files of a pair in one submission, as the in-memory rule requires.

### 5.6 Status of Formats and Pairs (REV-012 INT-001-05)

Phase 3 identifies formats and pairs from documentation. Confirmation needs test-only files (D-087). AC-13.8 and AC-13.9 are aligned with this (SRS v1.3, D-089).

| Format or pair | Phase 3 status | Completion gate |
|---|---|---|
| Gradebook CSV (overall scores) | Documented (D); some layout details S | Confirmed with test files before Phase 7 |
| Classic Quizzes Student Analysis | Documented (D); layout S | As above; attempt rule (§5.3) |
| New Quizzes Student Analysis | Documented (D); item key and identifier columns U | As above; attempt rule (§5.3) |
| Bulk Download Rubrics CSV | Documented (D); requires Enhanced Rubrics | As above, plus DSU's Enhanced Rubrics state |
| Pairs in §5.5 | Provisional | A stable item key observed |
| Standardized CSV, manual entry | No Canvas dependency | Template designed in Phases 5 – 6 |

**A format or pair not confirmed before Phase 7 is not supported in the MVP.** Its evidence uses the standardized CSV or manual entry. Both quiz engines remain supported at least at overall-score level through the Gradebook CSV (D-046).

## 6. Watermark (set aside, D-088)

The owner set Watermark aside for now (D-088). The desk findings below are kept as background for any later reconsideration. They lead to no recommendation, export change or open question in this phase.

| Topic | Finding | Label |
|---|---|---|
| Module holding program findings | **Planning & Self-Study (P&SS):** outcomes, measures, targets, results, findings and actions | D |
| Entering results | Manual counts per section; uploaded results files with a narrative summary; or collection from another system (Canvas, SL&L, Outcomes Assessment Projects) | D |
| Findings fields | Measure status (Met/Not Met), analysis narrative, outcome status, actions; labels configurable per institution | S |
| Bulk import | CSV imports exist for outcomes and measures (structure). **No documented import of results or findings.** | D (absence U) |
| API | System Admin Bulk Import API covers people, roles, enrollments and curriculum only. The Data Export Service is export-only and paid. **No documented API for writing findings.** | D / U |
| Attachments | PDF, TXT, DOC/DOCX, XLS/XLSX, PPT/PPTX, CSV, images; 100 MB per measure file (up to 5). **Markdown is not listed.** | D |
| Overlap | P&SS "Advanced Canvas" integration can align Canvas rubric results to measures; SL&L and Outcomes Assessment Projects collect rubric assessment through LTI | D |

**Points for any later reconsideration** (not pursued now):

- no documented import or API for findings was found, so any transfer would be manual;
- Markdown is not a listed attachment type;
- Watermark's own Canvas rubric collection could overlap with this application.

## 7. Effects on Approved Requirements and Assumptions

| Item | Effect | Action |
|---|---|---|
| AS-01 (Gradebook CSV statuses suffice for R-02) | Mostly holds. "EX" is documented; missing and late flags are absent (U), but R-02 does not need them; blanks are "no score". | Update the assumption's note; sandbox-confirm |
| AS-02 (question-level scores exportable) | **Holds provisionally:** the Student Analysis CSVs are documented; question-level use depends on attempt selection (§5.3) and item maxima (§5.5) | Confirm with test files (D-087) |
| AS-03 (LTI not required for the MVP) | **Strengthened:** LTI cannot supply the evidence | — |
| PRV-013 (student-row imports count eligible rows) | **Gap:** quiz and rubric files may omit enrolled students who did not attempt or were not assessed | **Amended (D-086):** instructor's declaration for quiz and rubric imports; SRS v1.2 BR-R07, AC-13.13 |
| MR-08 (graded attempt) | Cannot be satisfied at question level when the graded attempt is ambiguous (averaged quizzes, tied highest attempts, unknown policy) | §5.3; D-089 |
| IMP-005 (pairing) | Necessary: New Quizzes item maxima are in a separate file, which may omit items | §5.5; provisional until a key is observed |
| IMP-006 (LTI 1.3) | Low data value; post-MVP convenience only | No change |
| IMP-013 (Canvas Outcomes) | Not suitable as evidence under M-1.0 | No change (future) |
| EXP-009 / R-06 (general export) | Watermark set aside (D-088) | No change |
| AC-13.5, AC-13.8, AC-13.9 and the SRS "Files in" row | Phase 3 identifies, but cannot confirm, formats; files without a section column need provenance rules | SRS v1.3 alignment (D-089) |
| Classic Quizzes retirement | No end-of-life date set; both engines supported (D-046) | No change |

## 8. Proof of Concept and Sandbox Verification

Spec §5.11.1 asks for a proof of concept with authorized representative data. None could be built:

- there is no LTI registration;
- there is no sandbox (AS-08);
- no export files were supplied.

A file-parsing proof of concept on guessed layouts would prove nothing. **Accepted (Q-64, D-087):** the owner supplies export files from a sandbox or test course containing **only fabricated students or the Canvas Test Student**. A throwaway parser, not production code and kept outside the application, then verifies each item below before Phase 7 finalizes the MVP:

1. The Gradebook CSV: Points Possible row, Section column for multi-section and cross-listed students, Test Student naming, "EX", blanks.
2. The Classic Student Analysis: per-attempt rows, attempt numbers, per-question points columns, question IDs, presence of question maxima.
3. The New Quizzes Student Analysis: identifier columns (names or logins?), **a stable item key that matches Item Analysis `ItemID` and the QTI export**, Status values, "No Answer" points, attempt rows and numbers.
4. The Bulk Download Rubrics CSV: whether Enhanced Rubrics is on in the test course, section column, "all students" content for unassessed students, group assignments.
5. Whether a quiz's scoring policy ("keep highest", "keep latest", "average") appears in any file, and the tie case of §5.3, using fabricated multiple-attempt data.
6. Whether Canvas can restrict each export to one section (section filters), and what a mixed-section file looks like with and without section columns (§3.3).
7. That a New Quiz with an essay item left ungraded on more than half of submissions is omitted from Item Analysis, and is recovered from the QTI export.

## 9. Questions and Decisions

All Phase 3 questions (Q-63 – Q-68) are answered. None remain open.

| ID | Question | Owner answer | Decision |
|---|---|---|---|
| Q-63 | How should eligibility be established for quiz and rubric imports, whose rows may omit students? | Amend: the instructor indicates the per-section count instead of uploading a Gradebook CSV | D-086; SRS v1.2 BR-R07, AC-13.13; PRV-013 amended |
| Q-64 | Can test-only export files (fabricated students or the Test Student) or the DSU sandbox be supplied for §8? | Accept | D-087; before Phase 7 |
| Q-65 | Which Watermark modules does DSU license, and which system holds PLO results? | Set Watermark aside for now | D-088; withdrawn |
| Q-66 | Add Watermark-ready plain-text blocks and a .txt report to the general export? | Amend: see Q-65 | D-088; export unchanged |
| Q-67 | Approve PD-045: the attempt-selection rule (§5.3) and the SRS v1.3 alignment (AC-13.5 provenance, AC-13.8, AC-13.9, the "Files in" row)? | Accept | D-089; SRS v1.3 |
| Q-68 | Confirm SRS v1.4: AC-13.14, which makes the D-089 attempt rule testable, and the IMP-005 traceability note? | Confirmed | D-090 |

## 10. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-11-28 | First draft, for independent review |
| 0.2 | 2026-11-28 | Owner answers to Q-63 – Q-66 applied (D-086 – D-088): declared eligible count for quiz and rubric imports (§1, §4, §5.1, §5.2, §7); Watermark set aside (§1, §6, §7); §9 records the decisions |
| 0.3 | 2026-11-28 | Revised for REV-012 (INT-001): New Quizzes pairing made provisional, with matching and exclusion rules (§5.5); attempt-selection rule replacing total matching (§5.3); rubric export conditional on Enhanced Rubrics, with the enforcement date corrected to 2026-12-19 (§4); provenance rule for files without a section column (§3.3); new §5.6 status of formats and pairs; §1, §7, §8 and §9 updated; Q-67, accepted (D-089) |
| 0.4 | 2026-11-28 | Revised for REV-013 (INT-002): the Classic Quiz and QTI rows of §4 aligned with §5.5 (no Gradebook maxima fallback); SRS v1.4 adds AC-13.14 for attempt selection |
| 0.5 | 2026-11-28 | Revised for REV-014 (INT-003-01): baseline updated to SRS v1.4 and D-089; duplicate header removed from the §5.5 pairing table; Q-68 added to §9 |
| 1.0 | 2026-11-28 | Approved by the owner (D-091); Q-68 confirmed (D-090). Content unchanged from v0.5 apart from status and references. |

## Appendix A. Principal Sources (accessed 2026-11-28)

**Instructure guides** (community.instructure.com/en/kb/articles/…; modification dates from page metadata):

- Export grades /660866 (2026-08-14)
- Import grades /660862 (2026-08-14)
- Submission status /660848 (2026-10-07)
- Inactive and concluded enrollments /660835 (2026-08-14)
- Student View and Test Student /661143 (2026-09-08)
- Classic quiz statistics /661032 (2026-11-04)
- Classic Item Analysis /387082 (2026-02-12)
- New Quizzes reports /661090 (2026-09-04)
- New Quizzes Quiz and Item Analysis /580197 (2026-02-12)
- Bulk download rubric assessments /661110 and import /661111 (2026-09-15)
- QTI export /661027 (2026-11-04)
- New Quiz export /661098 (2026-09-08)
- Course export /660734 (2026-08-11)
- Learning Mastery Gradebook /660867 (2026-11-04)
- New Quizzes FAQ /664245 (2026-09-21)
- Enforcements, Deprecations and Breaking Changes /664261 (2026-11-25)
- Instructure Product Blog: New Quizzes Student Analysis, community.instructure.com/en/instructure/discussion/635801 (2025-03-04)

**Canvas API documentation** (canvas.instructure.com/doc/api, generated 2026-11-26; developerdocs.instructure.com):

- file.oauth.html
- file.developer_keys.html
- file.lti_dev_key_config.html
- line_items.html
- result.html
- names_and_role.html
- file.throttling.html
- submissions
- quiz_reports
- new_quiz_items
- new_quizzes_reports
- file.assignment_tools

**Canvas source code** (github.com/instructure/canvas-lms, master):

- `app/controllers/lti/ims/line_items_controller.rb`
- `lib/token_scopes.rb`

**Watermark** (support.watermarkinsights.com/hc/en-us/articles/…; read through search excerpts):

- Enter results, findings and actions /19347351169819
- Upload assessment results /24464969458971
- Collect results from another system /24465235107227
- Importing outcomes /4686320492827
- Importing measures /41090151625627
- Comprehensive CSV export /13639875023003
- File limits /6927642300443
- FAQ: cyclical assessment planning /5848667009051
- System Admin bulk import API /26571159046171
- Data Export Service /27246083876123
- Advanced Canvas rubric alignment /27322093090075

**Secondary:**

- University help pages on the Gradebook export (QUB, CU Boulder)
- P&SS user guides (Lehman, GCSU, CSN)
- Canvas community threads on Classic Student Analysis columns
- Search-engine excerpts (2026-11-28, for REV-012), because Instructure Community pages render without readable text when fetched automatically: the Quiz and Item Analysis guide /580197 (exclusion of items ungraded for at least half of submissions); the Enhanced Rubrics enforcement on 2026-12-19, reported by Instructure Community discussion /664713 and university help pages (Brown, Northwestern). These supersede the v0.1 date of 2026-01-29, which was wrong.
