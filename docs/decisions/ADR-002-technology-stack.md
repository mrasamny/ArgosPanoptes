# ADR-002: Technology stack

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

D-044: no stack constraint, but the owner knows Python/Flask, React and MySQL and must approve any other stack. The calculation rules need exact arithmetic (D-057), and data must be retained for 10 years (D-050).

## Decision

**Backend:**
- Python 3.13 and Flask 3;
- SQLAlchemy 2 and Alembic;
- MySQL 8.4 LTS;
- flask-smorest (OpenAPI 3.1);
- Authlib, argon2-cffi, pyotp.

**Frontend:**
- React with TypeScript, built with Vite;
- Papa Parse and fflate for import adapters.

**Tests:** pytest with Hypothesis; Vitest; Playwright with axe-core.

**Runtime:** gunicorn and Docker Compose.

Exact versions are pinned in Phase 7.

## Alternatives Considered

- **PostgreSQL:** richer SQL, but nothing required depends on it, and D-044 favours MySQL.
- **Django:** more batteries, less explicit modularity, unfamiliar to the owner.
- **Plain JavaScript:** loses type checking on privacy-critical adapter code.
- **Server-rendered templates:** conflict with browser-side sanitization (ADR-003).

## Consequences

- The stack the owner can oversee.
- Exact arithmetic from the Python standard library.
- MySQL LTS support aligns with long retention.
- TypeScript and Docker Compose were accepted as stack details (D-093).

## References

D-044, D-057, D-050; NFR-ARC-006; spec §6.3
