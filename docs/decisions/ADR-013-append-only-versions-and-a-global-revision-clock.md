# ADR-013: Append-only versions and a global revision clock

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 5 approval (D-106; `docs/database/DATABASE_DESIGN.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

Architecture v1.0 (ADR-006, §14) requires:

- immutable versions effective from a term sequence;
- every change to a result-affecting field creates a new version;
- each finalized section stays bound to the outcome, mapping and evidence versions in effect at its finalization (AC-11.6, MR-17).

Corrections usually keep the same effective term as the version they correct. So "the version effective at the term" alone is not enough: a correction made after a section was finalized would otherwise change that section's official result.

## Decision

**Append-only versions.**

- Each versioned concept has an identity row and version rows.
- A version row has no "effective to" column, so ending or superseding a version never edits it.
- The version in effect at term sequence *s* is the one with the greatest (`effective_from_seq`, `version_no`) at or before *s*.
- Result-affecting columns are protected by triggers.

**A global revision clock.**

- Every transaction that creates versions, evidence or declarations, or finalizes a unit, first locks a single `revision_clock` row, takes the next revision number, and stamps its rows. The lock is held to commit, so revision numbers are committed in order.
- A finalized unit records its `finalized_revision_no`. Its results use only versions with `revision_no` at or below it.
- Preliminary results use the current revision.

## Alternatives Considered

- **Per-section binding tables** that list every version a finalized section used. They are explicit, but there are many rows per section, and every new kind of version needs a new table.
- **Creation timestamps or auto-increment values as the bound.** These are assigned before commit, so a change committed after a finalization can carry an earlier value and leak into it.
- **Full bitemporal modelling** (valid time and transaction time on every row). It is more general than needed, and ADR-006 rejected it (SIMP-04).

## Consequences

- Finalized section and course results are reproducible on demand, and findings can link to "this scope as of revision *r*" (AC-32.2).
- Program report snapshots still copy explicit version identifiers and values (architecture §10.4). They do not depend on the clock.
- Versioning writes are serialized. This is negligible at pilot scale and is revisited before any university-wide rollout.
- Clock transactions run at `READ COMMITTED` and take the lock first.

## References

ADR-006; architecture §10.4, §14; AC-07.1, AC-08.4, AC-11.6, AC-27.4, AC-28.2, AC-32.2; MR-17, MR-36
