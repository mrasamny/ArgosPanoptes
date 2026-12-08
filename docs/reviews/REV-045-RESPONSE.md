# Development Response to REV-045 — I-10 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-045-I-10.md` (2026-12-08) |
| Response date | 2026-12-08 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-10-purge-ops` at `cfce718` |
| Revised work | `backend/src/argos/audit/service.py` (`unit_created_at`); `backend/src/argos/evidence/purge.py` (`identity`, `matching_units`); `backend/src/argos/ops/purge.py`; `backend/tests/api/test_purge.py`; `DECISION_LOG.md` (D-137); `I-10-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.11; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**Both findings are accepted.**
- **I10-001** is corrected.
- **I10-002** was decided by the owner (D-137, 2026-12-08): Authentik's PostgreSQL backup is deferred to I-12, with completion criteria.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I10-001 (Critical): an old purge intent can purge a different section after a restore | Accepted | The intent records when the unit was created (its audited creation event, to the microsecond). Replay acts only on a unit whose IDs **and** creation time match. An intent without a creation time never acts. | No |
| I10-002 (Medium): the Authentik backup is absent from the approved scope | Accepted | Deferred to I-12, with completion criteria | **Yes (D-137)** |

No schema change was needed.

## 2. Finding-by-Finding Response

### I10-001 — An old purge intent can purge a different section after restore (Critical)

**Classification: Accepted.**

**Rationale.** The review is right.
- The reviewed commit identified a unit by database IDs only: the reporting unit, course, term, and section or group.
- A backup from before the unit existed restores the earlier auto-increment counters. A section created after the restore can therefore take every one of those IDs.
- Replay had skipped the intent while the unit was absent, without resolving it. So once the new section existed, the old intent matched it and purged it.

I reproduced this against `cfce718`: an intent naming the new section's IDs purged its evidence at the next replay.

**Correction: an identity that cannot be reused.**
- **The creation time.** Every reporting unit is created by one of two paths, `section_created` or `section_group_created`. Each writes an audit event in the same transaction, naming the unit and stamped to the microsecond. The audit trail is append-only (AC-34.2). The intent now records that creation time with the IDs (`evidence.purge.identity`; `audit.unit_created_at`).
- **Matching at replay.** Replay acts only on a unit whose IDs **and** creation time all agree (`matching_units`). A section created after a restore is necessarily created after the intent, so its creation time differs, and it is never touched: not at replay, not after new evidence, not at a later restart.
- **A restored database still matches.** It holds the original unit's creation event, so a pre-correction backup is still purged on replay (AC-16.7).
- **Fail safe.** An intent that records no creation time, including the IDs-only form of the reviewed commit, never acts.

**Why not "durably resolve" the intent instead.** Resolution would need a place outside `purges_applied`, whose foreign key requires the unit to exist. That means a new table, a database design change. A resolution kept in the database would also be lost by another restore from the same old backup. The creation time travels with every backup that holds the unit, and no later unit can have it.

**Verification.** `test_i10_001_an_old_intent_never_purges_a_new_section_with_the_same_ids` follows the review's steps:
- an intent names exactly the section's reporting-unit, section, course and term IDs, with the original unit's earlier creation time;
- replay at startup, more synthetic evidence for the new section, the `ops` loop, and another restart;
- the new section's evidence (both versions), its official results and its correction state are unchanged, and it is never held;
- an intent with no creation time, or in the reviewed commit's IDs-only form, does not act either.

Against `cfce718`, the IDs-only intent purged the section.

`test_the_intent_records_the_units_creation_time_and_a_restore_still_finds_it` checks the positive case: the intent carries the audited creation time, and the correction is applied. The restore tests (`test_ac_16_7_…`) and the operations drill still purge a section restored from a pre-correction backup.

### I10-002 — Authentik backup is absent from the approved backup scope (Medium)

**Classification: Accepted.**

**Rationale.** Architecture §17.4 has the nightly encrypted backup cover Authentik's PostgreSQL as well as MySQL. I-10 delivered MySQL only, and proposed I-12 without an owner decision. A deferral of approved scope is the owner's to decide.

**Decision (D-137, owner, 2026-12-08).** Authentik's PostgreSQL backup is deferred to I-12, delivered with the Authentik Compose project, whose `pg_dump` must match its PostgreSQL release. Completion criteria:
- encrypted to the owner's offline key;
- written to the local backup volume;
- pulled by staging only after a successful ledger pull, like the MySQL dumps;
- an encrypted dump restored on staging alongside the application restore, before go-live.

I-10's backup scope is the application database and the purge ledger.

## 3. Test Results

| Suite | Result |
|---|---|
| Backend, against MySQL 8.4 | **474 passed** (the identity test replaced by two; the crash test records a full identity) |
| Backend: ruff, mypy, import-linter | Clean |
| Operations drill | **Passed** (local) |
| CI | **Passed:** run 48186725208 at `3664c26` (backend, frontend, end-to-end on Chromium and Firefox, operations drill) |

## 4. Changes Requiring Owner Approval

- **D-137:** decided by the owner before this response.
- **Still open:** the owner's confirmation of I-10 report §5 items 1, 2 and 8, the DSU staging server (IA-03), and the monthly retention count. These are the review's outstanding questions.
