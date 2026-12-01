# Development Response to REV-024 — UI Design Follow-Up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-024-UI.md` (2026-12-01) |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/ui-workflow` at `11c703e`, plus the uncommitted `UI_WORKFLOW_DESIGN.md` v0.3 |
| Revised documents | `UI_WORKFLOW_DESIGN.md` v0.4; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found REV-023's three findings resolved, and reported one new Medium finding. **It is accepted.** No owner decision is needed: the correction applies the approved BR-R09 rule, already used for the trace, to contribution analysis.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| UI-004 Contribution view bypasses the restricted trace depth (Medium) | Accepted | Per-course visibility table for contribution analysis; restricted courses shown as one course line; same filtered model for cards, tables, charts, API and exports | No |

## 2. Finding-by-Finding Response

### UI-004 — Contribution view bypasses the restricted trace depth (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. An instrument belongs to one section or section group (DB-04). Its name, mode, item count, observations and share are therefore detail below course × term, the smallest unit a restricted viewer may see (BR-R09). v0.3 hid instruments in the trace but still showed them in the contribution view and in the PLO card's indicator. The development agent should have applied the rule to every output when it fixed UI-001.

**Correction (§11.5, §11.2, §13, S-10).** A visibility table defines each contribution element for a course where the viewer is full-detail and for one where they are restricted.

| Element | Restricted course |
|---|---|
| Instrument rows (name, mode, item count, observations, share) | **Absent**; replaced by one course line with the course's observations |
| Course share and course warning | Shown, subject to suppression below 5 observations |
| Instrument-share warning | **Unattributed:** "An instrument contributes ≥ 50% of observations", with no name, course or share value |
| Group-graded flag | "Includes group-graded evidence" on the course line, without naming the instrument |
| Contributing CLOs; dichotomous share | Shown: they are course-level and outcome-level aggregates |
| Instrument chart and table | The restricted course appears as its single line |

**What remains visible to restricted viewers, as the reviewer asks to define:**

- course shares;
- the course warning;
- an unattributed instrument warning;
- contributing CLOs;
- the outcome-level dichotomous share.

The unattributed warning keeps the AC-25.2 signal ("one instrument dominates this outcome") without disclosing which instrument, which course, or its exact observations.

**One rule, every output.** The visibility filter (architecture §11) applies the table to the report model before serialization. The cards, tables, charts, API responses and exports (the R-06 contribution CSV and Markdown) therefore all receive the same filtered model. §13 now states that restricted courses appear in exports only at course level.

**Mixed scope.** Full-detail courses keep the complete analysis required by AC-25.1 and AC-18.5; restricted courses in the same report show only their course line. Shares still sum to 100% across instrument and course-line rows, so the chart stays exclusive (MR-42).

**Verification.** The reviewer's acceptance criterion is adopted for Phase 8, in the visibility-filter tests and the role × scope tests (NFR-TST-003). For a mixed-scope program report, a restricted course's instrument names, identifiers, item counts and instrument-level shares must appear in none of: the cards, tables, chart data, API response or export files. Full-detail courses must keep the AC-25.1 analysis.

## 3. Changes Requiring Owner Approval

None.

## 4. Validation Performed

**Walk-through.** A program report was traced, with one full-detail course and one restricted course, through the result card, the contribution view, the chart table and both export files.

**Other paths checked for the same leak:**

- the PLO card and its indicators;
- the course report, which shows no section or instrument breakdown to restricted viewers (§11.3);
- findings, which show only the viewer's permitted results.

No further path was found.

**Tests.** No application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

`UI_WORKFLOW_DESIGN.md` v0.4 is ready for follow-up review. ADR-014 is unchanged. No owner questions are open.
