# Independent review — database design v0.2

## 1. Review metadata

Review ID: DB-001 · Date: 2026-11-29 · Phase: Phase 5
Reviewed revision: phase/database at commit a35d81e7270a669dabddf9bfe2dfb9031c7a6a1a, including the uncommitted database design and ADR-013. main is at the same commit.

I reviewed the design against the approved SRS v1.6, methodology M-1.0, architecture and ADRs, D-103, project specification, status, glossary, and relevant earlier reviews.

## 2. Executive summary

The design separates evidence identity from score values, uses distinct evidence-version IDs for aggregation, and gives finalized sections a commit-ordered revision bound. Those are sound foundations. Four gaps need correction before approval: cross-unit evidence links are not constrained, purgeable statistics can survive in free text, component definitions are not protected historically, and external instruments can lack an identity key.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 2 | 2 | 0 | 0 |

## 4. Detailed findings

### DB-001-01 — Evidence and eligibility links do not enforce a common reporting unit

High · Data integrity and privacy · BR-R07, BR-R08, AC-16.5

The evidence schema gives evidence_version separate dataset_id, reporting_unit_id, and submission_id columns without a stated composite foreign key requiring them to refer to the same unit. evidence_submission likewise links an eligibility_declaration_id without a stated same-unit constraint.

A mismatched version could be reached through a purged unit’s dataset while carrying another unit’s reporting_unit_id. The purge transaction deletes versions by reporting_unit_id, so that version could survive. A submission could also point to an eligibility declaration from a different unit, defeating the small-population check.

Correction: Add composite keys and foreign keys, or equivalent enforced constraints, across dataset, version, submission, declaration, and reporting-unit identities. Acceptance: Cross-unit links are rejected by the database; after purging a unit, no version reachable through any of its datasets remains.

### DB-001-02 — Purge leaves fields that can retain quoted statistics

High · Privacy · BR-R08, AC-16.5; D-103

D-103’s purge deletes unit findings and clears assessment_event.comment. But the schema also retains free-text unit_assessment.status_reason and reopen_reason; audit events retain a free-text reason. A user could enter “N=5, mean=3.50” as a reopening or audit reason. The purge transaction does not remove it, while AC-16.5 requires that no table retain the purged unit’s N or mean. The stated form warning concerns student information; it does not prevent this example.

Correction: Define which reason fields may be used for evidence-related actions and prevent them from containing evidence values. For mutable unit-linked text, specify purge treatment; for immutable audit records, use controlled reason codes or value-free text. Acceptance: Seed each free-text path with a distinctive unit statistic, purge the unit, and verify that no retained table exposes it.

### DB-001-03 — Component classification lacks a historical version boundary

Medium · Historical correctness · AC-11.6, AC-18.1; ADR-006

component.level distinguishes total from item components, but it resides on the unversioned component row. The design supplies neither an immutability rule for that row nor a component-version table. Changing level or component_type under the same component identity can invalidate selection-mode mappings and change how a finalized result is interpreted. The architecture requires result-affecting definition changes to create versions.

Correction: Make these identity attributes immutable and use a documented replacement path when they change, or version the result-affecting component definition. Acceptance: A definition change cannot alter the component classification seen by an earlier finalized section, and a total component cannot become an item in place.

### DB-001-04 — An external instrument can have no usable identity key

Medium · Deduplication · AC-16.1, AC-16.2

The instrument constraint requires a key for Canvas instruments, but does not require user_key for source='external'. With both source keys null, generated identity_key is null; a unique index permits multiple such rows for one reporting unit. Repeated imports could therefore create distinct instruments for the same source.

Correction: Require exactly one source-appropriate key and a non-null generated identity. Acceptance: An external instrument without user_key, or with both key types populated, is rejected; repeated imports with the same unit and key resolve to one instrument identity.

## 5. Validation performed

I traced representative finalized and preliminary resolution, same-unit links, duplicate identity, purge deletion, free-text retention, and version selection. I independently checked the cited examples: 177.5/45 = 3.9444… (3.94), 160/40 = 4.00, and deduplicated (80 + 60)/40 = 3.50; the SQL’s DISTINCT ev.id supports the last result. I inspected the proposed verification plan. No schema migration or application code exists to execute, and no tests were run. No repository files were changed.

## 6. Outstanding questions

Should component classification changes create a replacement component or a component version? Which evidence-related actions may accept free-text reasons that persist after a purge?

## 7. Overall recommendation

Recommend revision and follow-up review. The data model is promising, but the integrity and purge gaps should be closed before Phase 5 approval. Only the project owner may approve the phase.