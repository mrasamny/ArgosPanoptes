# Follow-up review — database design v0.4

## 1. Review metadata

Review ID: DB-002 · Date: 2026-12-01 · Phase: Phase 5
Reviewed revision: phase/database at commit a35d81e7270a669dabddf9bfe2dfb9031c7a6a1a, including uncommitted database design v0.4 and ADR-013. main is at the same commit.

I compared v0.4 with DB-001, the development response, D-104, and the applicable SRS, methodology, and approved architecture.

## 2. Executive summary

The composite foreign keys close the reported cross-unit evidence gap, and external instruments now require an identity key. Unit-linked reasons are cleared during purge. Two issues remain: D-104’s retained findings can still hold a purged statistic, contrary to the unchanged AC-16.5, and the specified component-replacement transaction cannot satisfy its own unique and foreign-key constraints.

DB-001 status: 01 resolved; 02 partially resolved; 03 partially resolved; 04 resolved.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 1 | 1 | 0 | 0 |

## 4. Detailed findings

### DB-002-01 — Flagging retained findings does not remove purged statistics

High · Privacy · BR-R08, AC-16.5; D-103, D-104

D-104 approves keeping course, CLO, and preliminary program findings that cover a purged unit, with needs_review = TRUE. The purge SQL sets that flag but leaves finding.body unchanged. A finding on a single-section course can quote that section’s mean or N. The value remains stored and potentially readable until its author edits it. AC-16.5 still says no table holds the purged section’s mean or N.

This is a conflict between the owner-approved retention choice and the unchanged privacy criterion, rather than an unapproved choice by the development agent. The planned free-text test, which expects no seeded statistic in any table after purge, would also fail if it seeds one of these retained findings.

Recommended action: Resolve the policy conflict explicitly. Options include redacting or deleting quoted unit statistics while retaining the finding, or approving a specific exception to AC-16.5 with restricted access and a review deadline. Align the test with the chosen rule. Acceptance: Purge a unit whose retained course finding quotes its distinctive N and mean; storage and visibility match the explicitly approved privacy rule.

### DB-002-02 — A replacement component cannot be inserted in the specified order

Medium · Schema correctness · AC-18.1; DB-11

The component schema permits only one current component per (instrument_id, component_key) and makes replaced_by_component_id a foreign key to the new component. The replacement procedure first inserts a new component with the same key, then marks the old one replaced. The insert violates the unique key while the old component is current. Reversing the steps also fails, because the old row cannot reference a new component that has not yet been inserted.

Recommended action: Redesign the current-key and replacement-link mechanism so the transition can be completed within one transaction while preserving the old component for finalized results. Acceptance: Execute a classification replacement against the actual proposed constraints; the transaction succeeds, exactly one component is current, and an earlier finalized section still resolves through the old component.

## 5. Validation performed

I traced the revised composite-key chain, purge SQL, free-text classes, external-instrument identity, and component replacement against their stated constraints. The previously checked attainment and deduplication examples are unchanged in v0.4. No migration or application implementation exists for these paths, and no tests were run. No repository files were changed.

## 6. Outstanding question

Does D-104 authorize retaining a purged unit’s quoted statistics in flagged findings, or should those values be removed while the finding itself is kept?

## 7. Overall recommendation

Recommend revision and follow-up review before Phase 5 approval. This recommendation is advisory; only the project owner may approve the phase.