# Independent review — architecture v0.5 and ADR-001–ADR-012

## 1. Review metadata

Review ID: ARCH-001 · Date: 2026-11-29 · Phase: Phase 4, system architecture
Reviewed revision: phase/architecture at 761e3b56f3d63ecd85215d86601052d1d43ea5a4, including uncommitted documents. main is the approved baseline at the same commit.

I reviewed ARCHITECTURE.md, all twelve records in docs/decisions, the approved SRS v1.5 and methodology M-1.0, integration feasibility v1.0, project specification and status, decisions through D-097, and relevant prior reviews.

## 2. Executive summary

The modular design, browser-side sanitization approved by D-093, distinct-evidence resolution, and provisional Canvas adapters are broadly consistent with the approved direction. Two design conflicts need resolution before Phase 4 approval: Authentik’s live identity database is left unencrypted at rest, and the versioning rule permits in-place corrections to values needed to reproduce finalized results.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 2 | 3 | 1 | 0 |

## 4. Detailed findings

### ARCH-001-01 — Authentik’s live database lacks encryption at rest

High · Security · NFR-SEC-002

Architecture §17.3 and ADR-012 encrypt MySQL and backups, but explicitly leave Authentik’s live PostgreSQL data protected only by host access controls. Authentik stores identity and MFA data in PostgreSQL, so encrypted backups do not encrypt that live database. The SRS acceptance check requires databases, backups, and secrets encrypted at rest. Authentik’s storage documentation (https://docs.goauthentik.io/install-config/configuration/) confirms PostgreSQL holds application data and sessions; PostgreSQL documents filesystem or block encryption (https://www.postgresql.org/docs/18/encryption-options.html) as an available at-rest approach.

Impact: A copy of the Authentik volume exposes identity and MFA data. Correction: Specify encryption for that volume, or obtain an explicit owner-approved exception to NFR-SEC-002. Verification: Inspect the live-volume and backup configurations and demonstrate that a detached copy of the Authentik volume is unreadable without its key.

### ARCH-001-02 — In-place corrections can defeat snapshot reproduction

High · Historical integrity · D-032, MR-40, AC-28.2

§14 and ADR-006 permit corrections “edited in place” across outcomes, mappings, component definitions, targets and settings, while §10.4 requires exact reproduction from version identifiers. D-032’s in-place exception concerns minor outcome corrections such as wording and formatting; MR-40 says configured-value changes never alter finalized results.

For example, changing a target from 3.50 to 3.60 within a version referenced by a finalized manifest changes the reproduced comparison without changing the version identifier.

Impact: AC-28.2 can fail even though the manifest appears complete. Correction: Limit in-place edits to fields that cannot change a finalized result or its recorded presentation; version any result-affecting correction. Verification: Recompute an older snapshot after correcting a target, setting, mapping, or maximum and obtain the original result exactly, except for the approved BR-R08 purge.

### ARCH-001-03 — Duplicate fingerprint fields are ambiguous

Medium · Evidence integrity · BR-R01, BR-R07, AC-16.1–AC-16.2

§9 calls the fingerprint a serialization of the anonymous payload, but its stated field list names component keys, maxima, frequencies, and exclusions—without minima or the stored eligible count. The subsequent rule treats an equal fingerprint as “no change.” If the list is exhaustive, a rubric minimum changed from 0 to 1 with raw score 2 and maximum 5 would leave the fingerprint unchanged while changing normalization from 2.00 to 1.25. A corrected eligible count with unchanged scores could likewise be lost.

Impact: A substantive correction may be classified as a duplicate. Correction: Define the canonical fingerprint fields explicitly, including every result- or retention-affecting field, or compare those fields before duplicate classification. Verification: Synthetic changes to a rubric minimum and an eligible count trigger the appropriate revision while an identical resubmission remains a duplicate.

### ARCH-001-04 — Shared origin weakens the stated isolation controls

Medium · Security risk · D-096, NFR-SEC-001

The application and Authentik are served on one browser origin under / and /auth/ (§17.2). The document acknowledges that a script flaw in either can act on the other, but lists a distinct __Host- cookie name and the application’s CSP as mitigations. Those controls do not create an origin boundary for a script running on an Authentik page. OWASP advises separate origins (https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html) for separate applications.

Impact: A browser-side compromise of the identity service could make authenticated requests to the assessment application. D-096 approves the shared hostname, so this is a residual risk, not an unauthorized design change. Correction: Either use the separate-origin option already described in §17.2 or record explicit acceptance of this cross-application risk with a deployment test of the intended controls. Verification: The approved deployment decision and security test agree on the actual browser trust boundary.

### ARCH-001-05 — Purge durability needs a failure protocol

Medium · Privacy and recovery risk · BR-R08, AC-16.5–AC-16.7, D-097

ADR-009 requires a local and OneDrive ledger entry before the database purge commits. The architecture also permits a scheduled manual-copy fallback when rclone is blocked (§17.4). It does not define how a manual copy satisfies the before-commit rule, or what replay does after a crash between ledger mirroring and database commit.

Impact: An unmirrored purge could be reversed by a restore, or an uncommitted correction could later be applied from the ledger. Correction: Define the ledger’s authoritative state, idempotent replay, remote-copy verification, and the exact per-purge procedure when rclone is unavailable. Verification: Simulate crashes at each write step and a restore from a pre-purge backup, including the manual fallback; no accepted purge is lost or incorrectly replayed.

### ARCH-001-06 — Architecture baseline metadata is stale

Low · Traceability

The header names SRS v1.4 and decisions through D-091, while this v0.5 design applies SRS v1.5 and D-093–D-097. Correction and verification: Update the reviewed baseline in the header to match the design’s governing approvals.

## 5. Validation performed

I traced the ADRs to the architecture and approved decisions, checked SRS privacy, encryption, reproduction, import, and restore criteria, and independently calculated the rubric-minimum example. I checked the relevant MySQL encryption capability (https://dev.mysql.com/doc/refman/8.4/en/innodb-data-encryption.html) and Authentik subpath configuration (https://docs.goauthentik.io/install-config/configuration/) against official documentation. No application code, database schema, representative Canvas files, or deployed system was available; no tests were executed. No repository files were changed.

## 6. Outstanding questions

- Will Authentik’s live volume be encrypted, or will the owner approve a documented exception to NFR-SEC-002?
- Does the fingerprint include the full anonymous payload, or only the fields listed in §9?
- Under the manual OneDrive fallback, who confirms each purge-ledger copy before a correction commits?

## 7. Overall recommendation

Recommend revision and follow-up review. Resolve the two High findings and specify the fingerprint and purge failure behavior before approving Phase 4. The project owner retains final approval authority.