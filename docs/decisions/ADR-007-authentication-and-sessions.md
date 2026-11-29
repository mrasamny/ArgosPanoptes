# ADR-007: Authentication and sessions

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

R-05 (D-065) requires local accounts and OIDC on one user record, Argon2id, TOTP for local Administrators, per-user and per-method disablement, and termination of sessions. D-078 and D-079 require an application-side check, with no fallback, of the MFA claim for Administrators signing in through OIDC.

## Decision

**Sessions:**
- server-side, in the database, with an opaque cookie (`Secure`, `HttpOnly`, `SameSite=Lax`);
- each session records its authentication method;
- CSRF header token;
- timeouts: idle 30 minutes, absolute 12 hours (D-093).

**Local accounts:**
- Argon2id hashing;
- an offline breached and common password list;
- throttling and lockout;
- TOTP secrets encrypted with an application key.

**OIDC** (Authlib):
- authorization code with PKCE, `state` and `nonce`.

**Administrator MFA check:**
- accept only if `amr` contains `mfa`, or `acr` is on an explicit allow-list;
- the application refuses to start if the allow-list contains Authentik's default `acr`, which is emitted for every login.

## Alternatives Considered

- **JWT sessions:** cannot be revoked per method or on deactivation without a server-side list anyway.
- **An online breached-password API:** an external dependency, and data leaves the server.

## Consequences

- Per-method session termination works (AC-02.9, AC-02.10).
- Authentik's source shows `amr = ["pwd","mfa"]` after password plus a second factor. This is confirmed by the deployment demonstration (AC-02.12).

## References

R-05; D-042, D-065, D-078, D-079; AC-01.4, AC-02.1 – AC-02.12; NFR-SEC-007
