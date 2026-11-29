# Development Response to REV-012 — Integration Feasibility Review (INT-001)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-012-INTEGRATION.md` (review ID INT-001, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/integration` at `4f2fe91`, plus the uncommitted feasibility report v0.2 and SRS v1.2 |
| Revised documents | `INTEGRATION_FEASIBILITY.md` v0.3; `SRS.md` v1.3 (proposed); `TRACEABILITY_MATRIX.md` v1.3; `OPEN_QUESTIONS.md` v0.15; `DECISION_LOG.md`; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that D-086 is incorporated correctly in BR-R07, PRV-013 and AC-13.13. Two High, three Medium and one Low findings were reported. Each was evaluated on its merits, and **all six are accepted.** Two of them correct errors made by the development agent: the attempt-matching rule (INT-001-02) and the Enhanced Rubrics date (INT-001-03).

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| INT-001-01 New Quizzes pairing not established (High) | Accepted | Feasibility §5.5, §5.6; AC-13.9 | AC-13.9 wording (PD-045) |
| INT-001-02 Graded attempt not identifiable (High) | Accepted | Feasibility §5.3: attempt-selection rule | **Yes** (PD-045 (a), Q-67) |
| INT-001-03 Rubric export conditional (Medium) | Accepted | Feasibility §1, §4, §5.1, §8 | No |
| INT-001-04 Mixed-section misattribution (Medium) | Accepted | Feasibility §3.3; AC-13.5 | AC-13.5 wording (PD-045) |
| INT-001-05 Completion language exceeds evidence (Medium) | Accepted | Feasibility §5.6; AC-13.8, AC-13.9, AS-01, AS-02 | AC wording (PD-045) |
| INT-001-06 "Files in" row incomplete (Low) | Accepted | SRS §6 interface row | Yes (PD-045, as part of SRS v1.3) |

**Verification of the cited documentation.** Instructure Community pages return no readable article text when fetched automatically. Two claims were checked through search-engine excerpts instead:

- **Item Analysis exclusions (INT-001-01).** The official Quiz and Item Analysis guide excludes questions still ungraded for at least half of submissions. The excerpt does not give the full rule. Labelled S.
- **Enhanced Rubrics (INT-001-03).**
  - Enhanced Rubrics was opt-in until 2026-03-21, has since been on by default with an administrator opt-out, and is enforced on 2026-12-19.
  - Sources: an Instructure Community discussion and university help pages. Labelled S.
  - The v0.1 date of 2026-01-29 was wrong.

## 2. Finding-by-Finding Response

### INT-001-01 — New Quizzes definition pairing is not established (High)

**Classification: Accepted.**

**Rationale.** The report presented the pairing as settled when its two premises were unverified:

- **The Item Analysis CSV omits items.** It drops items still ungraded for at least half of submissions and reduces the reported maximum (S). An essay item graded late could therefore have performance data but no maximum.
- **No join key is documented.** Item Analysis has `ItemID` (D), but the Student Analysis documents no item key (U).

Silent omission would change attainment, and any inferred maximum would make normalization invalid (MR-01).

**Correction (§5.5).**

- **All three pairs are provisional:** New Quizzes with Item Analysis, New Quizzes with QTI, and Classic Quizzes with QTI. Each becomes supported only when test files (D-087) show a stable item key.
- **Matching uses that key only,** never question text or position.
- **An item without a matched maximum is excluded from calculation and listed in the preview.** It is never normalized against an inferred maximum, and the quiz total is never used to derive item maxima.
- **Fallback for omitted items:** the New Quizzes QTI export, uploaded in the same submission. If no file supplies a matched maximum, the item stays excluded and listed, and its evidence can be entered through the standardized CSV (US-14).
- **A v0.2 fallback is removed.** v0.2 allowed Classic Quiz maxima from "the Gradebook total plus declared maxima". That is also inference from a total, so it is dropped.

**Verification.** §8 item 3 checks for a key that matches the Item Analysis `ItemID` and the QTI export. Item 7 checks an essay item ungraded on more than half of submissions: it should be omitted from Item Analysis and recovered from QTI. AC-13.9 (proposed v1.3) states key-only matching and exclusion.

### INT-001-02 — The graded quiz attempt cannot always be selected as described (High)

**Classification: Accepted.**

**Rationale.** The finding is correct, and the error was the development agent's.

- **Equal totals do not identify an attempt.** Attempts scoring (5, 0) and (0, 5) both total 5 but give different question distributions.
- **Attempt numbers need the policy.** They identify the kept attempt only when the grading policy is known, and §8 had left that unverified.
- **The Gradebook comparison no longer fits.** It also depended on a Gradebook upload that D-086 no longer requires.

**Correction (§5.3; PD-045 (a), Q-67).** The instructor states the quiz's Canvas scoring policy at upload, as group grading is declared today (D-063). Selection is deterministic, or question-level import is declined:

- **One attempt per student:** that attempt.
- **"Keep latest":** the highest-numbered attempt. Declined if the file has no attempt number.
- **"Keep highest":** the highest-total attempt. Declined if any student's tied highest attempts have different question scores; tied attempts with identical scores are not ambiguous.
- **"Average", or an unstated policy with multiple attempts:** declined.

A decline applies to **the whole quiz** in that upload, not to individual students. Excluding only the ambiguous students would leave a selected subset of the class. The overall score remains usable.

**Why owner approval.** The rule adds an instructor statement to the upload, and it can withhold question-level evidence in the MVP. Both affect workflow and scope, so it is proposed (PD-045, Q-67), not adopted.

**Verification (reviewer's case).**

- A student with attempts (5, 0) and (0, 5) under "keep highest": both total 5 with different question scores, so the quiz's question-level import is declined, and its overall score is still imported.
- The same attempts under "keep latest" with attempt numbers 1 and 2: attempt 2, (0, 5), is selected.

§8 items 2, 3 and 5 check attempt numbers, per-attempt rows and whether the policy appears in any file.

### INT-001-03 — Rubric export availability is conditional (Medium)

**Classification: Accepted.**

**Rationale.** The v0.1 statement "Enhanced Rubrics enforced 2026-01-29" was wrong. Search excerpts give enforcement on **2026-12-19**, with an administrator opt-out until then (S). Until enforcement, the rubric CSV workflow depends on DSU's setting.

**Correction.**

- **§4 rubric row:** institutional configuration is now "Enhanced Rubrics enabled (on by default; opt-out possible until 2026-12-19)".
- **Fallback:** without Enhanced Rubrics, rubric evidence uses the standardized CSV or manual entry (US-14).
- **Other sections:** §1 and §5.1 mark the rubric path conditional. §8 item 4 checks the feature state in the test course.
- **Sources:** the excerpts are listed in Appendix A.

### INT-001-04 — Section selection can misattribute a mixed-section export (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. Free selection of one section for a file that may contain several could merge sections and apply the wrong eligible count. It could also retain evidence from a section below 5 (BR-R07).

**Correction (§3.3; AC-13.5, proposed).** Attribution follows the file's provenance, not a free choice:

- **One section** only when the instructor attests that the file came from a Canvas course shell containing only that section.
- **Otherwise,** a declared same-course section group of all the shell's sections, with one declared eligible count for the group (D-021, AC-14.2), or rejection.
- **A shell combining different courses** is rejected.

**Limitation stated.** The reviewer asked for files to be *demonstrably* restricted to one section. The application cannot confirm a shell's composition, because its section records are not linked to Canvas shells. The audited attestation is the strongest available control, and it is the same kind of control as D-086. §8 item 6 checks whether Canvas exports can be filtered to one section and what mixed-section files look like. If they can, Phase 4 may strengthen the rule.

### INT-001-05 — Phase 3 completion language exceeds the evidence standard (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. AC-13.8 and AC-13.9 say formats are "confirmed" and pairs "fixed" in Phase 3, but under D-087 confirmation waits for test files before Phase 7.

**Correction.**

- **New §5.6** gives each format and pair its Phase 3 status and its completion gate. A format or pair not confirmed before Phase 7 is not supported in the MVP; its evidence uses US-14.
- **Proposed SRS v1.3:**
  - AC-13.8 and AC-13.9: formats and pairs are identified in Phase 3 and confirmed before Phase 7;
  - AS-01 and AS-02: their verification column is updated to match;
  - Appendix A: the IMP-004 note is updated to match.
- **Phase 3 approval** therefore covers identification, not confirmation.

### INT-001-06 — SRS interface summary omits the newly specified inputs (Low)

**Classification: Accepted.**

**Correction.** The "Files in" row (SRS §6) now lists:

- the Classic and New Quizzes Student Analysis CSVs;
- the Bulk Download Rubrics CSVs;
- their definition files (quiz and item analysis, QTI).

They are listed as subject to confirmation before Phase 7.

## 3. Changes Requiring Owner Approval

**PD-045 (Q-67)**, recommended for acceptance:

- **(a)** the quiz attempt-selection rule (INT-001-02);
- **(b)** the SRS v1.3 alignment: AC-13.5, AC-13.8, AC-13.9, AS-01, AS-02, Appendix A IMP-004, and the "Files in" row (INT-001-04 – -06).

**SRS status.** The SRS changes are applied as v1.3 and marked pending in its header, change history and each criterion. If the owner rejects PD-045, they will be reverted to v1.2.

## 4. Validation Performed

- **Reviewer's attempt example.** Re-derived: (5, 0) and (0, 5) both total 5; under the proposed rule, "keep highest" declines and "keep latest" selects attempt 2.
- **Traceability.** The matrix was regenerated (v1.3): 185 acceptance criteria, no coverage gaps. AC numbering is unchanged.
- **Cross-references.** All D- and AC- identifiers cited in the changed documents resolve.
- **Canvas claims.** INT-001-01 and -03 were checked through search excerpts; direct page fetches returned no article text.
- **Tests.** No application code exists. No parser was run, because no test files exist yet (D-087).

## 5. Readiness for Follow-Up Review

Feasibility report v0.3 and the proposed SRS v1.3 are ready for follow-up review of §3.3, §4, §5.3, §5.5, §5.6, §8 and AC-13.5, AC-13.8, AC-13.9.
