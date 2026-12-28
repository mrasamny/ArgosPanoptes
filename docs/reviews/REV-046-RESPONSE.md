# Development Response to REV-046 — I-10 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-046-I-10.md` (2026-12-28) |
| Response date | 2026-12-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-10-purge-ops` at `ce686b5` |
| Revised work | `backend/src/argos/evidence/purge.py` (`matching_units` replaced by `matching_intents`); `backend/src/argos/ops/purge.py` (`reconcile`); `backend/tests/api/test_purge.py`; `I-10-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.11; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**The one finding is accepted and corrected.** No owner decision was needed. There is no schema change and no new dependency.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I10-001 (High): identity matching leaks across intents | Accepted | The match is keyed by purge intent. Reconciliation checks the identity of the intent it is processing, not whether some intent matched the same unit ID. | No |

REV-046 records I10-002 (the Authentik backup) as resolved for I-10 by D-137. Nothing further is needed for it.

## 2. Finding-by-Finding Response

### I10-001 — Identity matching leaks across intents (High)

**Classification: Accepted.**

**Rationale.** The review is right.
- `matching_units` checked each intent's recorded identity, but returned only unit IDs.
- `reconcile` then let every intent naming one of those IDs act.
- Suppose the new section that took the old unit's IDs gets a legitimate correction of its own. Its intent matches, and its ID enters the set. The old intent, earlier in the ledger, then passes too.
  - In pull mode, the old intent tried to place a hold on the section. That conflicted with the new intent's hold. Every `ops` tick repeated the conflict, and startup replay would close the user gate.
  - In local-only mode the old intent also passed the identity check, so whether it was refused depended on the purge transaction's own hold checks, not on its identity.

The REV-045 test only covered the old intent on its own.

**Reproduced** at `ce686b5`. In the new test, reconciliation after the new correction failed with "A correction removing this section's evidence is being recorded".

**Correction.**
- `evidence.purge.matching_intents` takes the intents keyed by purge ID. It returns the **purge IDs** of the intents whose recorded identity (IDs and creation time) matches the unit in the database.
- `reconcile` acts only on an intent whose own purge ID is in that set. An intent that doesn't match is skipped and logged, as before, however many other intents name the same unit ID.
- Each unit's identity is still read once per pass.
- Nothing else changed:
  - an intent with no creation time never acts;
  - a database restored from before the correction still matches the original intent (AC-16.7).

**Verification.** `test_rev_046_an_old_intent_stays_inert_when_the_new_section_is_corrected` follows the review's verification in pull mode:
1. An old intent names exactly the new section's IDs, with the original unit's earlier creation time. Staging's receipt covers it. A tick and a restart apply nothing, and the gate is open.
2. The new section is reopened and its own correction is requested. The state is `awaiting_receipt`.
   - A tick applies nothing and raises nothing.
   - At a restart, the gate is open, with only the new intent waiting.
   - The hold on the section is the new intent's. Its evidence is not yet purged.
3. Staging's receipt for the new intent arrives. The next tick applies **only** the new intent: the evidence is purged, the hold is released, and only the new purge is in `purges_applied`. Only the new intent gets a `committed` record.
4. A final restart admits users, and the section's correction state is `recorded`.

Against `ce686b5` this test fails at step 2. With the correction it passes, and the REV-045 tests, the restore tests and the other purge tests still pass.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **475 passed** (one new test) |
| Backend: ruff, `mypy src`, import-linter | Clean |
| CI | **Passed:** run 52402346028 at `b205004` (backend, frontend, end-to-end on Chromium and Firefox, operations drill) |

The first CI run, at `8355f81`, failed one end-to-end test, also on a rerun: the I-9 findings journey on Firefox. The trace shows Home's tasks and program-report sections arriving 40 – 130 ms after the click on "All findings". They render above the link and moved it, so the click missed. This is unrelated to the purge correction. `b205004` makes the test wait for those sections before clicking. No application code changed.

## 4. Changes Requiring Owner Approval

- None for this correction.
- **Still open:** the owner's confirmation of I-10 report §5 items 1, 2 and 8, the DSU staging server (IA-03), and the monthly retention count.
