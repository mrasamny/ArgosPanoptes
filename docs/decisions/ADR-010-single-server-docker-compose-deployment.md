# ADR-010: Single-server Docker Compose deployment

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 (revised for D-094) |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

**Hosting.** The application runs on an existing server in DSU's cloud tenancy and is operated by the owner alone, with RPO 4 months and RTO 1 week (D-043, D-062).

**Environment** (D-094):

- the server runs Red Hat Enterprise Linux;
- every component must run in Docker containers;
- the owner's domain and TLS certificate are used behind an nginx reverse proxy;
- a separate deployment (staging) server is wanted;
- the tenancy has no disk encryption;
- Authentik runs on the same physical server for now.

## Decision

**Docker.** Docker Engine is installed from Docker's official RHEL repository. Three Compose projects share an external `edge` network:

| Project | Contents |
|---|---|
| `edge` | nginx: TLS with the owner's certificate, HSTS, CSP, body limits, no body logging; routes `https://pemacs.app/` to the application and `https://pemacs.app/auth/` to Authentik, on one hostname (D-096, D-098). The shared browser origin is an explicitly accepted risk, tested on staging (`ARCHITECTURE.md` §17.2). |
| `assessment` | `app` (gunicorn and Flask), `mysql` (8.4), `backup` (a scheduled container: nightly encrypted dumps to a local backup volume, from which the staging server pulls them, D-100) and `migrate` (one-shot Alembic) |
| `authentik` | Authentik's server and worker, with its own PostgreSQL. PostgreSQL is used only by Authentik. Its data volume sits on a host LUKS volume (D-098; ADR-012). |

**Host and network:**

- SELinux stays enforcing, with `:Z` volume labels;
- firewalld opens only 443, plus SSH for the operator;
- databases are never published outside their project network.

**OIDC routing.** The application reaches Authentik at its public issuer URL. That name resolves to nginx on the shared network through an alias, so TLS is verified and the issuer matches. TLS verification is never disabled.

**Environments (D-095):**

- **Development** on the owner's laptop: the same Compose projects with a development override, served on `http://localhost` without TLS, a local Authentik, and synthetic data only. Plain HTTP is refused by the staging and production configurations.
- **Staging** on an internal DSU server, reachable only from the DSU network, with synthetic data only in its application. It also stores production's encrypted backups and purge ledger, pulled over SSH and never decrypted there (D-100).
- **Production** as above.

Images are built for both ARM and x86-64.

**Staging certificate (D-097).** The owner's wildcard certificate (`*.<domain>`) on `staging.<domain>`, with an internal DNS entry. DSU IT will not issue a test certificate. If the current certificate is not a wildcard, a wildcard certificate is obtained before staging is set up. A bare self-signed certificate is not used.

**Services.** There is no job queue, cache or mail service in the MVP.

**Upgrades.** Each release is a new image tag; `migrate` runs before `app`; rollback is the pre-upgrade backup plus the previous tag. Authentik is upgraded independently, followed by the MFA-claim demonstration (AC-02.12).

**Hardening:**

- containers run as non-root;
- read-only root file systems where possible;
- core dumps disabled;
- no-new-privileges set;
- the audit table is `INSERT` and `SELECT` only for the application account.

## Alternatives Considered

- **Podman,** RHEL's default: compatible with Compose files, but the owner asked for Docker.
- **A bare installation on the host:** upgrades and restores are less reproducible, and it is against the owner's all-container requirement.
- **Kubernetes or managed services:** unnecessary for one server, and some are proprietary.
- **A background worker** (Celery or Redis): no MVP workload needs it.
- **Authentik inside the application's Compose project:** this couples their upgrades, backups and restores.

## Consequences

- One-command deployment, restore and rollback for a single operator.
- **Shared fate with Authentik.** A host outage or compromise affects both systems. Local and break-glass login survive an Authentik outage. Authentik can move to its own server later with only a routing change.
- **Recommended sizing:** at least 4 vCPUs, 8 GB of memory and 100 GB of disk.
- **Shared origin (accepted risk, D-098).** The application and Authentik share `pemacs.app`, so the browser does not separate them, and a script flaw in either can act on the other.
  - The cookie, CSP and patching measures lower the likelihood but are not a boundary.
  - A staging test records the actual trust boundary before go-live and after Authentik upgrades.
  - Moving Authentik to `auth.pemacs.app` remains available later.
- **Backups are pulled by the staging server** (D-100): the ledger about every 15 minutes, encrypted dumps nightly, with signed receipts. This meets NFR-ARC-005 and keeps the copies out of reach of a compromised production server. Production needs SSH reachable from staging's address only. Staging has standing read-only and receipt-only keys; a restore after production loss uses a temporary, expiring, write-only key to an inbox (`ARCHITECTURE.md` §9.1). Backups do not block deployment (D-099): if the pull is not working at go-live, local dumps only, under the owner's exception to NFR-ARC-005 (SRS v1.6). OneDrive (D-096, D-097) is superseded. Under ADR-009, no database backup goes off-server before the purge ledger does, and nothing is copied by hand.
- **Staging and production are both inside DSU.** A DSU-wide incident could affect both; accepted for the MVP.

## References

D-043, D-062, D-093, D-094, D-095, D-096, D-097, D-098, D-099, D-100; NFR-ARC-005, NFR-OPS-001, NFR-SEC-002; AC-02.12, AC-34.2, AC-35.1 – AC-35.4; ADR-009, ADR-012
