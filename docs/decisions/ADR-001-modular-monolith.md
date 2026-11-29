# ADR-001: Modular monolith

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

The specification requires separated UI, business logic, data access, calculation and integrations (spec §6.3, NFR-ARC-001), and discourages microservices where a modular monolith suffices. The system serves about 20 users and is operated by one person (D-062).

## Decision

Build **one deployable backend** organized as internal modules (`ARCHITECTURE.md` §5.1).

Dependency rules are checked in CI with an import-linter contract:
- `engine` imports nothing from the application;
- only `api` touches HTTP;
- modules call each other through service functions, never through another module's ORM models.

## Alternatives Considered

- **Microservices.** Operational burden for one operator; distributed transactions around evidence, audit and purge.
- **A layered monolith without module boundaries.** Calculation and authorization logic would leak into views and reports, against CAL-016.

## Consequences

- One process tree, one database, one deployment.
- Module boundaries are enforced mechanically rather than by convention.
- A module could be extracted later if ever needed, through its service interface.

## References

NFR-ARC-001; spec §4.6, §6.3; `CLAUDE.md` architectural principles
