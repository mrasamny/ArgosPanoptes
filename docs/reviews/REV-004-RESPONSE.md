# Development Response to REV-004 — Follow-Up Requirements Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-004-REQUIREMENTS.md` (REV-004, 2026-11-27) |
| Response date | 2026-11-27 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/requirements` at `e2bd1b7`, plus the uncommitted v0.8 documentation |
| Revised documents | `REQUIREMENTS_REVIEW.md` v0.9, `REQUIREMENTS_PRIORITIZATION.md` v0.9, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found REV-003-01 resolved, and REV-002-02 and REV-002-03 resolved. REV-002-01 remains partially resolved, solely pending the Office of Assessment's acceptance of the backup lag. One Medium finding was raised, and **it is accepted and corrected**.

The correction applies decisions the owner has already approved (D-070, D-071). It changes no decision, so it did not need new owner approval.

## 2. Finding-by-Finding Response

### REV-004-01 — Superseded privacy wording remains in active requirements (Medium)

**Classification: Accepted. Corrected.**

**Rationale.** The finding is correct. When D-070 was approved, §13.3.1 received a note saying items 1, 2 and 4 were superseded, but the old wording stayed in place:

- the PRV-011 requirement text still said a correction "withdraws" evidence;
- §13.3.1 acceptance criterion (e) still said the earlier version "remains in history".

An SRS or test author reading those lines could preserve evidence that D-070 requires purging.

The development agent checked for the same pattern elsewhere and found two further stale items from D-071, which the reviewer did not cite:

- §13.3.1 item 2, which lets the Administrator raise *k*;
- §13.3.1 criterion (f), "cannot set *k* below 5", which implies such a setting exists.

Item 1's statement that only a flag is stored was also stale. All of these are corrected the same way.

**Corrective action taken.**

| Location | Change |
|---|---|
| `REQUIREMENTS_PRIORITIZATION.md`, PRV-011 | The correction sentence is replaced with the D-070 rule: purge all evidence versions and derived statistics, add a withheld record, reissue affected finalized snapshots without the section, and replay the purge ledger after restores. The D-071 stored count is added. |
| `REQUIREMENTS_REVIEW.md` §13.3.1, item 4 | The old text is struck through, and the D-070 purge rule is stated inline. |
| §13.3.1, criterion (e) | Struck through and replaced with the purge criterion, cross-referenced to §13.3.2 part A, criteria (a) – (c). |
| §13.3.1, item 1 (count storage) and item 2 (threshold) | Struck through and replaced with the D-071 rule: count stored; *k* fixed at 5, with no setting. |
| §13.3.1, criterion (f) | Struck through and replaced: no Administrator setting for *k* exists. |
| §13.3.1, item 1 ("students") | A pointer added: anonymous imports use the declaration of eligible students (D-072, D-073). |

The superseded wording is struck through, not deleted, so that the record of what was approved and when remains traceable. This follows the practice used since v0.2.

**Acceptance criterion check.** The catalogue (PRV-011), the decision log (D-070; D-069(e) is marked superseded) and the active acceptance criteria (§13.3.1 (e) and §13.3.2 part A) now all say that a qualifying correction purges earlier evidence versions and reissues affected snapshots.

**Owner approval required:** no. This is a consistency correction implementing D-070 and D-071.

## 3. Outstanding Items

| Item | Disposition |
|---|---|
| REV-002-01: Office of Assessment acceptance of the backup lag (D-070) | An institutional action for the owner; tracked in `PROJECT_STATUS.md` |
| OIE ratification and the other institutional actions | Unchanged; tracked in `PROJECT_STATUS.md` |
| Pending owner authorizations | Applying the approved spec amendments (SA-02 to §4.1; the R-01 amendment to §5.10) to `PROJECT_SPECIFICATION.md`; SRS drafting; commit |

## 4. Validation Performed

- The requirements documents were searched for superseded correction or threshold wording ("withdraws its evidence", "remains in history", Administrator-adjustable *k*). The only remaining unstruck occurrence is the verbatim text of question Q-52, which is a historical record of what was asked and is intentionally unchanged.
- All Q, D and PD identifiers resolve across `docs/`.
- No application code or tests exist; none were run.

## 5. Readiness for Follow-Up Review

REV-004-01 is corrected and ready for verification. The reviewer recommends Phase 1 approval subject to this correction. The remaining condition is the Office of Assessment's backup determination.

## 6. Update After the Response (2026-11-27)

The Office of Assessment confirmed, via the owner, that backups may hold deleted small-section data until they expire. It is recorded as **D-074**, and D-070's status is updated. This removes the last condition on REV-002-01, so all findings from REV-001 to REV-004 are now addressed by approved decisions or corrections, pending the reviewer's verification.
