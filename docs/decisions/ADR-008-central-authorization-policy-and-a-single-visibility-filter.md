# ADR-008: Central authorization policy and a single visibility filter

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

Authorization is by role, scope and access, evaluated at access time (D-034, AC-03.5), with workflow authority through the responsible program (D-076) and small-population display classes (BR-R09).

## Decision

**Policy:**
- one `authorize(user, action, resource)` function in `access`, applied by a decorator to every API operation;
- operations without a declared action fail CI;
- list queries use the same policy as a predicate.

**Visibility:**
- viewer classes (full-detail or restricted) are computed in `access`;
- one visibility filter in `reporting` is applied to every report model before any serializer runs, for the UI, the API and exports alike.

## Alternatives Considered

- **Per-endpoint checks:** inconsistent, and hard to test exhaustively.
- **Suppression in each report or serializer:** an export or new report could bypass it.

## Consequences

- The role and permission matrix (`ARCHITECTURE.md` §7) maps directly to generated tests (NFR-TST-003).
- Suppression cannot be bypassed by a new output format.

## References

D-034, D-035, D-076; BR-R09, BR-R15; AC-03.1 – AC-03.5, AC-31.1 – AC-31.4
