# ADR-005: One aggregation primitive; calculate on demand; persist only snapshots

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

SIMP-03 proposes one primitive, evidence set → (N, T, distribution). The specification asks whether results are calculated dynamically, persisted or cached. Pilot volume is about 12,000 frequency rows per term.

## Decision

**The primitive.** `attain(E)` is a pure function in `engine`. Every level differs only in the evidence set E supplied by `resolution`.

**How results are produced:**
- preliminary results and previews are calculated on demand;
- finalized program reports are persisted as immutable snapshots with a version manifest (D-055);
- there are no materialized results and no cache in the MVP.

## Alternatives Considered

- **Materialized or incremental results:** invalidated by any mapping, version or setting change; error-prone.
- **A cache:** the same invalidation problem; deferred until a load test shows a need, and then keyed on the version manifest.

## Consequences

- No stale results.
- One small engine with property tests.
- Snapshot reproduction is a standing test (AC-28.2).
- Performance depends on indexed resolution queries (Phase 5) and is load-tested against `ARCHITECTURE.md` §15.

## References

SIMP-03; D-055; CAL-016; AC-28.2; NFR-PRF-001, NFR-PRF-002
