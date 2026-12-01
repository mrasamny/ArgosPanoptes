# Development Response to REV-022 — Database Design Follow-Up Review (DB-003)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-022-DATABASE.md` (review ID DB-003, 2026-12-01) |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/database` at `a35d81e`, plus the uncommitted `DATABASE_DESIGN.md` v0.6 |
| Revised documents | `DATABASE_DESIGN.md` v0.7; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found both DB-002 findings resolved, and reported one new Medium finding. **It is accepted.** No owner decision is needed: the correction changes how the purge's delete guard is implemented, not what the purge does.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| DB-003-01 A failed purge can leave its delete guard enabled on a reused connection (Medium) | Accepted | The guard becomes a row inserted inside the purge transaction, so a rollback removes it; a dedicated connection, closed after use | No |

## 2. Finding-by-Finding Response

### DB-003-01 — A failed purge can leave its delete guard enabled on a reused connection (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. `@purge_id` is a user variable. It belongs to the session and is not undone by `ROLLBACK`. If any purge statement failed, the `SET @purge_id = NULL` at the end never ran. A pooled connection would then carry a guard that lets the triggers allow evidence and snapshot deletes.

**Correction (§6.2, §7.2, new table `purge_guard` in §5.6).** The reviewer asks for unconditional cleanup. The correction goes one step further: it removes the need for cleanup, by making the guard part of the transaction.

- **A transaction-scoped guard row.** The new table `purge_guard` has `connection_id`, the primary key, and `purge_id`.
  - The purge's first statement inserts `(CONNECTION_ID(), :purge_id)`, and its last statement before `COMMIT` deletes that row, which must affect exactly one row.
  - The triggers allow a protected delete only if `EXISTS (SELECT 1 FROM purge_guard WHERE connection_id = CONNECTION_ID())`.
  - A rollback, whether explicit or caused by a lost connection, removes the row with everything else. The row is never committed, so other sessions never see it, and it is keyed to the purging connection in any case.
- **Application failure handling, as the reviewer specifies.** The purge runs on a dedicated connection inside `try`/`finally`. On any error, it rolls back, and the connection is then **closed rather than returned to the pool**. The pool also rolls back every connection when it is returned.
- **Startup and monitoring.** Before users are admitted, `DELETE FROM purge_guard` removes any row a defect might have committed. Connection IDs restart with the server, so this also prevents a stale row from matching a new connection. The health check alerts if the table is non-empty outside a purge.

**Unchanged limit.** As before, the guard protects against application errors, not against a compromised application account, which could insert the row itself (§6.2).

**Verification (§15).** The reviewer's acceptance test is adopted:

- force an error midway through the purge and roll back;
- on the same connection, a protected delete of evidence or a snapshot is refused, and `purge_guard` is empty;
- a guard row held by another connection does not enable deletes on this one;
- after a successful purge, `purge_guard` is empty.

## 3. Changes Requiring Owner Approval

None. The correction implements DB-08 and the approved purge protocol (architecture §9.1, ADR-009) more safely, without changing either.

## 4. Validation Performed

**Walk-throughs of the purge:**

- success;
- a failure at each statement, followed by rollback and reuse of the connection;
- a lost connection mid-transaction;
- a server restart with a stray committed row.

In every failure case, the guard is absent afterwards.

**References.** No other document referred to `@purge_id`, and none remains in the design except the explanation of why it was replaced.

**Tests.** No schema migration or application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

`DATABASE_DESIGN.md` v0.7 is ready for follow-up review. No owner questions are open.
