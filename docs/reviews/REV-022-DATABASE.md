# Follow-up review — database design v0.6

## 1. Review metadata

Review ID: DB-003 · Date: 2026-12-01 · Phase: Phase 5
Reviewed revision: phase/database at commit a35d81e7270a669dabddf9bfe2dfb9031c7a6a1a, including uncommitted database design v0.6. main is at the same commit.

I compared v0.6 with DB-002, its development response, D-105, and the approved privacy, integrity, and architecture rules.

## 2. Executive summary

Both DB-002 findings are resolved at the design level. The purge now replaces the text of retained findings under D-105, and component replacement retires the old row before inserting the new one with a backward link. I found one new failure-path issue in the purge routine’s session-scoped delete guard.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 0 | 1 | 0 | 0 |

## 4. Detailed finding

### DB-003-01 — A failed purge can leave its delete guard enabled on a reused connection

Medium · Data integrity · BR-R08, AC-16.5; DB-08

The purge transaction sets @purge_id near its start and clears it only after all purge statements succeed. If an intervening statement fails, rolling back the transaction does not itself clear a user variable: MySQL user variables belong to the session and persist until changed or the session ends (https://dev.mysql.com/doc/refman/8.4/en/user-variables.html). The immutability design uses that variable to permit otherwise forbidden deletes. A pooled connection returned after an error could therefore carry the purge guard into another operation.

Potential impact: An application mistake on the reused connection could delete evidence or a snapshot outside a successful purge. The document already states that this guard is defense in depth, not protection against a compromised application account; this finding concerns ordinary error handling.

Recommended correction: Specify unconditional guard cleanup on success and failure, and discard the connection if cleanup cannot be confirmed. Acceptance: Force an error midway through the purge, roll back, reuse the connection, and verify that protected deletes are refused.

## 5. Validation performed

I traced the revised finding-text purge and the component replacement step by step against their stated constraints. I checked the purge failure sequence against MySQL’s documented user-variable lifetime. The prior numerical examples and distinct-evidence SQL are unchanged. No schema or application tests were available or run; no repository files were changed.

## 6. Outstanding questions

None requiring an owner policy decision. The purge guard’s failure handling is an implementation design correction.

## 7. Overall recommendation

Recommend revision and follow-up review of the purge guard’s failure path before Phase 5 approval. This is advisory; only the project owner may approve the phase.