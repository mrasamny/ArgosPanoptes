# ADR-012: Encryption at rest without tenancy disk encryption

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0); amended by D-103 (binary log off) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

NFR-SEC-002 requires encryption at rest for the database, backups and secrets.

**The constraint.** The tenancy provides no disk encryption. The owner allows a containerized mechanism (D-094).

**What is at rest.** Under ADR-003, the data includes no student identifiers. It does include:

- anonymous evidence;
- accounts and password hashes;
- TOTP secrets;
- the audit trail.

Authentik, on the same server, stores identities and MFA enrolment in PostgreSQL.

## Decision

**Application database.** MySQL 8.4 InnoDB data-at-rest encryption:

- `default_table_encryption=ON`;
- redo and undo log encryption on; the binary log is **off** (D-103), so no copy of purged evidence survives in it;
- the keyring component file on a separate root-only `keyring` volume, which is excluded from database volume snapshots.

**Secrets:**

- TOTP secrets and the OIDC client secret are also encrypted by the application, with a key from the environment file;
- the environment files are root-only.

**Backups.** Every database dump (the application's and Authentik's) is encrypted to a public key whose private key the owner keeps offline.

**Purge ledger** (corrected for REV-019). Each record's payload is encrypted with a symmetric **ledger key** (AES-256-GCM, with the record's plaintext envelope as associated data). Production must read its own ledger at every restart, so the ledger key is kept on the host with the other application keys and in the owner's offline recovery kit. The envelope holds only the sequence number, type, purge ID and previous-record hash (`ARCHITECTURE.md` §9.1).

**Key placement.** **Option A**, a key file on the host, chosen by the owner because unattended restarts are required (D-096). Option B, a key supplied by the operator at each start, was declined.

**Authentik's PostgreSQL** (approved, D-098; revised for REV-015 ARCH-001-01):

- **Volume:** a file-backed **LUKS2 volume** on the host holds Authentik's PostgreSQL data.
- **Unlocking:** a systemd unit unlocks it at boot with a root-only key file kept outside the image, before Docker starts, so restarts stay unattended (option A).
- **Why:** standard PostgreSQL has no built-in table encryption, and Authentik's live database holds identities, sessions and MFA enrolment, which NFR-SEC-002 requires encrypted at rest.
- **Scope:** only the encryption layer runs on the host. PostgreSQL and Authentik remain in Docker.

## Alternatives Considered

- **LUKS for everything,** replacing InnoDB encryption. This would be one mechanism, but it is not needed for MySQL, which encrypts itself inside Docker as the owner preferred.
- **Percona PostgreSQL with `pg_tde`.** Authentik is not documented against it, which adds an upgrade risk.
- **An approved exception to NFR-SEC-002 for Authentik's data.** This is available to the owner, but not recommended.
- **An encrypted file system inside a container** (gocryptfs, FUSE). It needs privileged containers, which weakens isolation.
- **No encryption at rest.** This would not meet NFR-SEC-002.

## Consequences

**Protects against:**

- copies of the database volume or of tenancy snapshots that do not include the keyring volume;
- stolen backups.

**Does not protect against:** a compromise of the running host. Under option A (chosen), it does not protect against a copy of the whole disk either; this is accepted for unattended restarts.

**Authentik's PostgreSQL**, under the proposed LUKS volume: a detached copy of the image file is unreadable without the key file. Verification: open a copy without the key, and confirm unattended startup after reboot. Under option A, a copy of the whole disk includes the key file; this is the same accepted residual risk as for MySQL.

**Key loss.** Losing the keyring makes the live database files unreadable. Backups are logical dumps, decrypted with the owner's offline key, so they do not depend on the keyring. A lost keyring is recovered by restoring the latest dump into a database with a new keyring, and the restore drill covers this path.

## References

NFR-SEC-002; D-094; ADR-003, ADR-009, ADR-010; `ARCHITECTURE.md` §17.3
