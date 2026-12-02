# Development Response to REV-026 — Implementation Plan Follow-Up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-026-IMPLEMENTATION.md` (2026-12-01). The report's own heading reads "REV-027"; this response uses the file name, REV-026. |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/implementation-plan` at `d7de3b5`, plus the uncommitted `IMPLEMENTATION_PLAN.md` v0.3 |
| Revised documents | `IMPLEMENTATION_PLAN.md` v0.4; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found PLAN-001 and PLAN-002 resolved and reported one new Medium finding. **It is accepted.** No owner decision is needed: the correction changes only where approved criteria are verified.

The finding is the third of the same kind: a gate assigned a criterion that needs work from a later increment. The development agent's REV-025 check compared gates with dependencies, but not with the full text of each criterion. So this time every criterion assigned to I-0 – I-9 was read in full against what its increment and the earlier ones deliver. **That sweep found 31 more criteria with the same problem.** All are corrected in v0.4.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| PLAN-003 I-5 is assigned a PLO report criterion delivered in I-7 (Medium) | Accepted | AC-15.4 completed at I-7, with its withheld-record and retention part at I-5. The same problem was fixed across every gate (§10.2 rule, new §10.2b) | No |

## 2. Finding-by-Finding Response

### PLAN-003 — I-5 is assigned a PLO report criterion delivered in I-7 (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. AC-15.4 requires a PLO result across four courses and a report coverage message. Cross-course resolution and the program report model are in I-7, so I-5 cannot pass it in full.

**Correction (§10.2, §10.2b).**

- **I-5** accepts the part it can test: CSC 499 is withheld with its record, and the evidence of the other three sections is retained.
- **I-7** completes AC-15.4. As the reviewer specifies, its test uses the AC-15.4 scenario and confirms PLO 2 = 206/56, displayed as 3.68, and the message "1 section withheld (fewer than 5 students)".

### The same problem elsewhere

**A rule** now opens §10.2:

- a criterion is assigned to the increment that delivers everything it needs;
- an earlier increment may list a *part* of it, and the new §10.2b states what each part covers;
- the criterion counts as passed only at the increment that completes it.

**What the sweep found and changed:**

| Needed from a later increment | Criteria | Now completed at |
|---|---|---|
| Report presentation (I-7) | AC-24.1, AC-24.3, AC-26.3 – AC-26.5 (engine part at I-1); AC-09.3, AC-10.3, AC-10.4 (part at I-3); AC-06.3; AC-18.4, AC-18.5 (moved from I-6) | I-7 |
| PLO report (I-7) | AC-05.2, also listed in I-2's range | I-7 only |
| Settings and audit (I-2) | AC-25.5 (engine part at I-1); AC-02.6, AC-02.7 (moved from I-0) | I-2 |
| Workflow and finalization (I-8) | AC-04.2, AC-06.5, AC-07.1, AC-08.4, AC-11.5, AC-16.4, AC-18.2, AC-22.3, AC-24.4, AC-29.1 (parts at I-1 – I-7) | I-8 |
| Purge and reissue (I-10) | AC-27.4, AC-28.4 (part at I-8); AC-34.1 (purges and reissues) | I-10 |
| Sections (I-4) | AC-01.2, also listed in I-2's range | I-4 only |
| Evidence endpoints (I-5) | AC-03.1 (decision function at I-0) | I-5 |
| QTI archives (I-11) | AC-13.6's path-traversal case (other cases at I-5) | I-11 |

**Two further corrections:**

- **Audit (AC-34.1).** The criterion covers actions from every increment. Definition of done item 8 now requires each increment to test the audit records of the actions it adds; I-10 completes the criterion with purges and snapshot reissues.
- **Backup searches.** §10.2a required I-5 to search "a backup", but the backup container arrives in I-10. I-5 searches a logical dump taken by the test harness. I-10 repeats the AC-13.12 and AC-15.1 searches against a backup made by the container.

## 3. Changes Requiring Owner Approval

None. No criterion, design or scope changed; only the increment at which each criterion is verified.

## 4. Validation Performed

**Gate sweep.** Every criterion assigned to I-0 – I-9 was read in full and compared with what its increment and the earlier ones deliver (§3). I-10 – I-12 come after every increment they depend on.

**Script checks over §10.2 and §10.2b:**

- every SRS acceptance criterion is assigned;
- every part has a completing increment;
- §10.2b lists exactly the criteria shown as parts.

The only criteria accepted at more than one gate are the intended ones:

- AC-22.1, verified at engine level in I-1 and in reports in I-7;
- AC-13.10 – AC-13.12 and AC-15.1, split by input type in §10.2a, with the backup searches repeated at I-10.

**Tests.** No application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

`IMPLEMENTATION_PLAN.md` v0.4 is ready for follow-up review. No owner questions are open.
