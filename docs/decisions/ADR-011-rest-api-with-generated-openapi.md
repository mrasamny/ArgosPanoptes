# ADR-011: REST API with generated OpenAPI

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

NFR-ARC-003 requires a documented backend API used by the UI; external consumers are not in the MVP.

## Decision

**Conventions:**
- REST and JSON under `/api/v1`;
- OpenAPI 3.1 generated from marshmallow schemas, with the client generated for the frontend;
- served same-origin with the single-page app;
- RFC 9457 errors;
- `If-Match` optimistic concurrency on editable resources;
- workflow transitions as explicit actions;
- pagination everywhere.

## Alternatives Considered

- **GraphQL:** a harder authorization surface and caching model, with no need for it.
- **A separate API origin:** adds CORS and cookie complexity.

## Consequences

- One contract shared by backend and frontend.
- A documented API ready for future consumers.

## References

NFR-ARC-003; spec §6.3; AC-03.1
