# Development Response to REV-041 — I-8 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-041-I-8.md` (2026-12-07; the report's own ID is I8-REV-001) |
| Response date | 2026-12-07 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-8-workflow` at `198f712` |
| Revised work | `backend/src/argos/workflow/snapshots.py`; `backend/src/argos/api/reports.py`; `backend/tests/api/test_workflow.py`; `frontend/src/reports/Finalized.tsx`; the OpenAPI document and types; `I-8-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.9; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**All three findings are accepted and corrected.** D-129 already governs I8-002, so no owner decision is needed.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I8-001 (High): reproduction uses the period's current membership | Accepted | Reproduction rebuilds its scope from the terms the manifest recorded | No |
| I8-002 (High): a snapshot and live reports can undo each other's suppression | Accepted | Per-viewer suppression includes every readable snapshot of the term, for live and snapshot requests alike | No (D-129) |
| I8-003 (Medium): replacement outcomes may not be labelled | Accepted | The manifest records every outcome version by outcome. Comparison covers the complete PLO set, CLO versions and replacement links; a report combining CLO versions has its own label. | No |

Each new test fails against `198f712` and passes after the correction.

## 2. Finding-by-Finding Response

### I8-001 — Reproduction uses the period's current membership (High)

**Classification: Accepted.**

**Rationale.** The manifest records the period's terms, but the reproduction route called `period_scope()`, which reads `period_term` as it is now. The `period` table is editable by Administrators and is not versioned. So an edit made after finalization could make a valid snapshot fail its check: it could drop a session, or make the period span two terms, which is refused outright.

**Correction** (`snapshots.py`). `recorded_scope()` builds the scope from the manifest's recorded terms (the base term and its sessions), and `reproduction()` uses it. The current period is no longer read for reproduction. Finalization still validates the period as it is at that moment.

**Verification.** `test_i8_001_reproduction_uses_the_recorded_scope_after_the_period_changes`:
- a Fall section (4.00, N 10) and a Fall session section (2.00, N 6) are finalized, and the period over both is finalized: 52/16 = 13/4;
- the period is edited through its API, first to Fall alone, then to Fall and Spring;
- after each edit, `reproduces: true` with no differences.

Against `198f712`, the first edit already made reproduction fail (attainment, pinned units and distribution all differed).

### I8-002 — A snapshot and live reports can undo each other's suppression (High)

**Classification: Accepted.**

**Rationale.** The review's arithmetic is right. A snapshot read considered live reports, but a live course or program read did not consider snapshots. Snapshots are immutable while live reports move on, so a complement chosen in an older snapshot could be shown today. CSC 310's N 12, mean 3.00, together with CSC 201's visible result and the older snapshot's 206/56, recovers the old CSC 320 result exactly. D-129 requires consistency across every report the viewer may read, and a snapshot is one.

**Correction** (`api/reports.py` `_hidden_courses`, `snapshots.for_term`). Per-viewer suppression is now computed over every readable live program report for the scope, plus **every snapshot of the same term that the viewer may read**. A snapshot is readable when its program report is (`report.program.view`). This applies to live program and course requests and to snapshot requests alike.

The snapshots are matched on the base term, whatever their sessions setting, and for official and preliminary requests alike. This is deliberately conservative: a session or a preliminary figure can equally be combined with a snapshot. Its cost is that a few more courses may be hidden from restricted viewers. Full-detail viewers and Administrators are unaffected.

**Verification.** `test_i8_002_an_older_snapshot_and_todays_course_report_hide_the_same_courses` follows the review's example:
- the Fall snapshot is taken with CSC 320 at N 4;
- CSC 320 is reopened, corrected to N 6 and refinalized;
- as the restricted read-only Director:
  - the old snapshot hides CSC 320 and CSC 310, and shows CSC 201 (N 40);
  - the CSC 310 course report shows "Suppressed to protect a small group", for both official and preliminary results;
  - the live program report hides CSC 310 too.

Against `198f712`, the official CSC 310 course report showed attainment 3.

**Cost.** A restricted viewer's request now also loads that term's readable snapshots (stored JSON; no recalculation). It is added to the I-12 load-test note.

### I8-003 — Replacement outcomes may not be labelled as different definitions (Medium)

**Classification: Accepted.**

**Rationale.** The comparison looked only at outcome keys present in both snapshots, so a PLO replaced by a new identity was ignored. It also kept one version per outcome, which can hide a report combining versions. Separately, the manifest's PLO versions came only from mapping paths: a PLO with no mapped evidence had no recorded version.

**Correction** (`snapshots.py`).

- **The manifest** records `outcome_versions`:
  - the version, in effect at the report revision, of every PLO the report shows;
  - every version each CLO's pooled evidence read, by CLO.
- **The comparison** (`_differ`) marks reports as differing when:
  - the methodology differs;
  - the **complete set of PLOs** and their versions differs, which covers a replacement, since it is a new identity;
  - a CLO both reports show has a different set of versions;
  - a CLO in one report **replaces**, or is replaced by, a CLO in the other (`clo.replaces_clo_id`).
- **A new label**, `mixed_definitions`, marks a report that combines several versions of one CLO. The finalized-report list shows it.

The review asks for a comparison of the complete sets of outcomes. We apply that fully to PLOs. For CLOs, we compare every CLO both reports show, and add replacement links. A CLO that appears in only one report, with no replacement link, is a difference of coverage (its course was not assessed that term), not of definition. Labelling it would mark most reports from different terms as "different definitions" and dilute the label. We consider this within AC-28.3; if the owner prefers the stricter reading, it is a one-line change.

**Verification.** `test_i8_003_a_replaced_plo_and_combined_clo_versions_are_labelled`:
- the Fall snapshot uses PLO 1;
- PLO 1 is replaced from Spring, and the Spring snapshot uses the replacement;
- the list labels the Fall snapshot as differing, and not the Spring one, which is the newest. Against `198f712`, neither was labelled.
- A manifest whose CLO read two versions is labelled `mixed_definitions`.
  - The API cannot produce such a report within one term, because a revision takes effect from a later term. The manifest is therefore written directly in the test.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **419 passed** (3 new) |
| Backend: ruff, mypy, import-linter | Clean |
| Frontend: Vitest, ESLint, `tsc` | **70 passed**; clean |
| CI | **Passed:** run 47837892875 at `292b271` (backend, frontend, end-to-end on Chromium and Firefox) |

## 4. Changes Requiring Owner Approval

None. The corrections apply AC-28.1 – AC-28.3, BR-R09 and D-129 as approved.

The report's open clarification is unchanged: whether an Administrator acting as the BR-R15 fallback may also return an assessment. The review notes it does not affect these findings.
