# Independent review — Phase 3 feasibility v0.2 and SRS v1.2

## 1. Review metadata

Review ID: INT-001
Date: 2026-11-28
Reviewed revision: phase/integration at 4f2fe91afe729d0cd7b44948ebdb4e2541431ac9, including uncommitted changes. main is at the same commit and is the approved project baseline.
Scope: Feasibility report v0.2, the SRS v1.2 amendment, and their consistency with the project specification, status, decision log, glossary, approved requirements catalogue, traceability matrix, methodology M-1.0, open questions, and prior independent reviews and responses. I also checked the cited Canvas capabilities against official Instructure documentation.

## 2. Executive summary

D-086 is incorporated correctly in the central retention rules. BR-R07, PRV-013, and AC-13.13 require an audited, same-submission eligible-student declaration for quiz and rubric imports; they do not infer that count from performance-file rows.

The report supports file import as the preferred MVP direction, but it overstates how firmly two quiz workflows have been established. The proposed New Quizzes maxima file can omit items, and the proposed multiple-attempt selection can produce different question-level evidence for the same overall score. These need resolution before the report treats those workflows as supported. The absence of representative files is an accepted limitation under D-087; it is not, by itself, a finding.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 2 | 3 | 1 | 0 |

## 4. Detailed findings

### INT-001-01 — New Quizzes definition pairing is not established

High · Assessment correctness · IMP-005, AC-13.9, MR-01

The report’s pairing rule treats the Quiz and Item Analysis CSV as the source of PossiblePoints for Student Analysis items and says items match by ID. Instructure states that the Item Analysis report excludes questions not graded for at least half of submissions and reduces the reported quiz maximum accordingly. Its documented CSV has ItemID, while the Student Analysis guide (https://community.instructure.com/en/instructure/kb/articles/661090-how-do-i-view-reports-for-a-quiz-in-new-quizzes) does not document an ItemID column. The report identifies neither exclusion nor the unverified join key. Instructure’s Item Analysis rules (https://community.instructure.com/en/instructure/kb/articles/580197-new-quizzes-quiz-and-item-analysis).

Impact: An item with student performance data may lack a trustworthy maximum or match, preventing valid normalization; silently omitting it would alter attainment. Correction and verification: Mark the pair conditional. With synthetic exports, demonstrate a stable item key and complete maxima for supported cases; reject or clearly exclude unmatched items without calculating them. Specify a verified fallback for omitted items.

### INT-001-02 — The graded quiz attempt cannot always be selected as described

High · Assessment validity · MR-08, IMP-004

The attempt rule proposes comparing attempt totals with the Gradebook score, or using attempt number, for “keep highest” and “keep latest.” Equal totals do not identify the kept attempt: attempts scoring (5, 0) and (0, 5) on two questions both total 5 but yield different question distributions. Attempt number works only if the grading policy and row meaning are known. The report itself leaves file-based identification of the policy for later verification. Instructure confirms Student Analysis can include individual attempts; its Gradebook export guide (https://community.instructure.com/en/instructure/kb/articles/660866-come-posso-esportare-i-voti-nel-registro-delle-valutazioni) describes the CSV as accounting for the most recent submission, which does not establish the report’s proposed highest-attempt match.

Impact: A valid overall quiz score can be paired with the wrong question scores. Correction and verification: Define an attempt-selection rule for each supported Canvas grading policy, including ties, or decline question-level import when selection is ambiguous. Verify with synthetic multiple-attempt files before claiming MR-08 support.

### INT-001-03 — Rubric export availability is conditional

Medium · Integration feasibility · IMP-004

The capability matrix says Bulk Download Rubrics needs no institutional configuration and says Enhanced Rubrics was enforced on 2026-01-29. Instructure’s rubric download guide (https://community.instructure.com/en/instructure/kb/articles/661110-how-do-i-download-rubric-assessments-using-enhanced-rubrics) explicitly conditions the workflow on Enhanced Rubrics being enabled. Its enforcement schedule (https://community.instructure.com/en/en/kb/articles/664261) lists enforcement for 2026-12-19, after this review date.

Impact: The stated rubric CSV workflow may be unavailable in a DSU course now. Correction and verification: Mark the capability conditional and confirm DSU’s feature state with a synthetic test course. State the standardized-import fallback if the option is unavailable.

### INT-001-04 — Section selection can misattribute a mixed-section export

Medium · Data integrity and privacy · D-021, AC-13.5, BR-R07

Where an export lacks a usable section column, the report permits the instructor to select one section at upload. It does not require evidence that the file contains only that section. A mixed-section file assigned to one section could combine observations and apply the wrong eligible count; it could also retain evidence originating in a section below k.

Correction and verification: Permit single-section attribution only when the export is demonstrably restricted to that section. Otherwise require a declared same-course section group or reject the import. Test mixed-section synthetic files with and without section columns.

### INT-001-05 — Phase 3 completion language exceeds the evidence standard

Medium · Requirements consistency · AC-13.8, AC-13.9, D-087

The report says no representative exports were available and layouts remain unobserved, with verification deferred until before Phase 7 (§2, §8). Yet AC-13.8 and AC-13.9 say file details are confirmed and supported file pairs fixed in Phase 3.

Impact: Phase 3 could be approved as satisfying acceptance criteria that remain conditional. Correction and verification: Record which formats and pairs Phase 3 has documented, which are provisional, and which require D-087 verification. Align the criteria or explicitly carry their completion gate forward.

### INT-001-06 — SRS interface summary omits the newly specified inputs

Low · Documentation consistency · D-086, AC-13.13

The SRS “Files in” row lists the Gradebook CSV but omits Classic and New Quizzes Student Analysis and Bulk Download Rubrics CSV, despite AC-13.13. A reader using the interface summary could miss their intended MVP scope. Correction and verification: List the supported or conditional Canvas input types there consistently with the Phase 3 determination.

## 5. Validation performed

I compared the uncommitted SRS amendment with main; checked D-086–D-088 against BR-R07, PRV-013, AC-13.13, and traceability; independently constructed the equal-total, different-question-score attempt example; and checked the relevant Canvas guides. I did not receive representative exports, execute a parser, or run application tests. No repository files were changed.

## 6. Outstanding questions

1. Which synthetic export fields reliably link New Quizzes Student Analysis items to their maxima, including items omitted from Item Analysis?
2. Which supported file fields establish the kept attempt under each quiz grading policy, including tied totals?
3. Is Enhanced Rubrics enabled in the DSU test course, and can exports without section columns be limited to one section?

## 7. Overall recommendation

Recommend revision and follow-up review. The D-086 amendment is sound in its core rules, but the two High findings should be resolved or explicitly scoped as unsupported cases before Phase 3 claims those question-level workflows are feasible. Phase approval remains the project owner’s decision.