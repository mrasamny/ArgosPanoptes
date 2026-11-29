# Development Response to REV-015 — Architecture Review (ARCH-001)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-015-ARCHITECTURE.md` (review ID ARCH-001, 2026-11-29) |
| Response date | 2026-11-29 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/architecture` at `761e3b5`, plus the uncommitted architecture v0.5 and ADR-001 – ADR-012 |
| Revised documents | `ARCHITECTURE.md` v0.6; ADR-006, ADR-009, ADR-010, ADR-012; `OPEN_QUESTIONS.md`; `DECISION_LOG.md`; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

Two High, three Medium and one Low findings were reported. Each was evaluated on its merits, and **all six are accepted**.

- **Errors by the development agent.** Four findings correct statements or gaps in its own drafts:
  - leaving Authentik's live database unencrypted;
  - an over-broad in-place correction rule;
  - an under-specified fingerprint;
  - an undefined purge failure path.
- **Owner decisions.** Two corrections touch the owner's earlier choices, so they are proposed for decision (Q-73):
  - encrypting Authentik's database needs a small piece of host setup outside Docker;
  - the shared hostname of D-096 (c).

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| ARCH-001-01 Authentik's live database unencrypted (High) | Accepted | LUKS volume proposed (§17.3, ADR-012) | **Yes** (Q-73 (a)) |
| ARCH-001-02 In-place corrections defeat reproduction (High) | Accepted | Only descriptive fields are edited in place; result-affecting fields are always versioned; values are copied into manifests (§10.4, §14, ADR-006) | No |
| ARCH-001-03 Fingerprint fields ambiguous (Medium) | Accepted | The entire payload is fingerprinted; classification by field group (§9) | No |
| ARCH-001-04 Shared origin weakens isolation (Medium) | Accepted | Risk restated correctly; separate subdomain proposed (§17.2) | **Yes** (Q-73 (b)) |
| ARCH-001-05 Purge needs a failure protocol (Medium) | Accepted | Purge protocol (§9.1, ADR-009) | No |
| ARCH-001-06 Stale baseline (Low) | Accepted | Header updated | No |

## 2. Finding-by-Finding Response

### ARCH-001-01 — Authentik's live database lacks encryption at rest (High)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- **The gap.** v0.5 encrypted MySQL and all backups, but left Authentik's live PostgreSQL data, which holds identities, sessions and MFA enrolment, protected only by host access controls. That does not meet the NFR-SEC-002 acceptance check.
- **No built-in option.** Standard PostgreSQL has no built-in equivalent of InnoDB's tablespace encryption.

**Correction (proposed, Q-73 (a); §17.3, ADR-012).**

- **The volume:** a file-backed LUKS2 volume on the host holds Authentik's PostgreSQL data.
- **Unlocking:** a systemd unit opens it at boot with a root-only key file stored outside the image, before Docker starts. Restarts stay unattended, consistent with key option A (D-096).
- **What runs where:** only the encryption layer is on the host; PostgreSQL and Authentik remain in Docker.
- **Alternatives rejected:**
  - a FUSE file system in a privileged container weakens isolation;
  - Percona's `pg_tde` is not documented with Authentik.

**Why owner approval is needed.** The owner asked for everything in containers and allowed a "Docker container" with encryption capability (D-094). LUKS is kernel-level host setup, so it departs slightly from that preference. The other path, an approved exception to NFR-SEC-002, is also the owner's decision.

**Verification.**

- A copy of the image file, opened without the key file, shows no readable PostgreSQL data.
- A reboot brings Authentik up unattended.

### ARCH-001-02 — In-place corrections can defeat snapshot reproduction (High)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- **The error.** v0.5 extended "edited in place" to every correction of targets, settings, mappings and component definitions. That is broader than D-032, which concerns wording and formatting.
- **The consequence.** It conflicts with MR-40 and AC-28.2: editing a target inside a version referenced by a manifest would change a reproduced comparison without changing the version identifier.

**Correction (§14, §10.4, ADR-006).** No owner approval is needed: this restores D-032's intended scope and implements MR-40.

- **In place, with an audit record:** only descriptive fields that cannot change a result, namely titles, descriptions, and wording or formatting.
- **Always a new version:** every change to a result-affecting field, even when the user classifies it as a correction. Result-affecting fields are:
  - targets, thresholds and category boundaries;
  - mapping existence and confirmation;
  - effective terms and status;
  - selection mode;
  - component maxima and minima.

  The data layer makes these columns immutable once a version exists.
- **Snapshot manifests** now copy every result-affecting value as well as its version identifier, so reproduction never reads a mutable row.

**Verification (reviewer's case).** A target is corrected from 3.50 to 3.60 after finalization. This creates a new version, and the finalized snapshot still reproduces with 3.50.

### ARCH-001-03 — Duplicate fingerprint fields are ambiguous (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- **What was missing.** v0.5's field list omitted rubric minima and the eligibility basis and count.
- **The reviewer's example holds.** With minimum 0, raw 2 normalizes to 2/5 × 5 = 2.00. With minimum 1, it normalizes to (2 − 1)/(5 − 1) × 5 = 1.25. So a minimum change is substantive, yet v0.5 would have classified it as a duplicate.

**Correction (§9).**

- **What is fingerprinted.** The fingerprint covers the **entire** canonical payload; only transport metadata (client timestamp, request ID) is excluded.
- **Field marking.** The payload schema marks every field as included or excluded, and a schema test fails on an unmarked field.
- **Classification compares named field groups:**
  - score revision;
  - definition revision (including minima);
  - eligibility correction (a new declaration version; below 5 triggers the purge).
- **Duplicates.** Only an identical fingerprint is a duplicate.

**Verification.**

- A rubric minimum change gives a definition revision.
- An eligible-count change with unchanged scores gives an eligibility correction.
- An identical resubmission gives a duplicate.

### ARCH-001-04 — Shared origin weakens the stated isolation controls (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- **What v0.5 claimed.** v0.5 listed a distinct cookie name and the application's CSP as mitigations of the shared origin.
- **Why that was wrong.** These reduce the likelihood of a flaw but create no browser boundary. A script on an Authentik page can call the application's API as the signed-in user, and read its CSRF token.

**Correction (§17.2; proposed, Q-73 (b)).**

- **The risk, restated correctly.** The text now says no browser boundary exists between the two applications.
- **Proposed fix.** Move Authentik to its own subdomain, `auth.<domain>`.
  - D-096 chose a single hostname while the certificate's coverage was unknown.
  - Under D-097, the deployment uses a wildcard certificate, which also covers `auth.<domain>`. The fix therefore costs only a DNS entry.
  - It also removes the need to run Authentik under a subpath.
- **If the owner keeps the single hostname:**
  - the risk is recorded as explicitly accepted;
  - a staging test documents the actual trust boundary, rather than claiming isolation.

**Why owner approval is needed.** This would amend D-096 (c).

### ARCH-001-05 — Purge durability needs a failure protocol (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. v0.5 stated a "durable in both locations" rule, but did not define:

- the ledger's authoritative state;
- crash behaviour between steps;
- replay semantics;
- how the manual fallback of D-097 satisfies the rule.

**Correction (§9.1, ADR-009).**

- **Authoritative state.** The local ledger file is authoritative. The database records applied purge IDs.
- **Five steps:**
  1. an `intent` record is written and fsynced, only after the user accepts the correction;
  2. the unit is **quarantined** in the same transaction as the correction: excluded from every result and readable by no one;
  3. the ledger is mirrored to OneDrive and **verified by hash**;
  4. deletion, the withheld record, snapshot reissue and the applied purge ID are written in one transaction;
  5. a `committed` record is appended.
- **Crash outcomes.** Each step's failure has a defined result (§9.1 table).
- **Replay** runs at startup and after restore, before users are accepted. It merges the OneDrive copy and completes every unapplied `intent`, idempotently.
- **Roll forward, not back.** Replay never reverses a purge: an `intent` exists only for an accepted correction, and keeping the evidence would breach BR-R07. This answers the reviewer's concern that an uncommitted correction might be applied: the correction is committed in step 2, together with the quarantine.
- **Manual fallback** (the reviewer's question: who confirms each copy). An **Administrator** confirms it:
  - they download the encrypted ledger file, whose hash and size the application shows;
  - they upload it to OneDrive;
  - they confirm by entering the size OneDrive displays, with an audited attestation.

  The unit stays quarantined until then, so the privacy effect never waits.

**Verification (Phase 8):**

- crashes after each step;
- a restore from a pre-purge backup, with and without the local ledger;
- the manual path.

### ARCH-001-06 — Architecture baseline metadata is stale (Low)

**Classification: Accepted.** The header now reads: SRS v1.5; methodology M-1.0; integration feasibility v1.0; decisions D-001 – D-097.

## 3. Changes Requiring Owner Approval

**Q-73**, recommended for acceptance:

- **(a)** a LUKS-encrypted host volume for Authentik's PostgreSQL data, unlocked at boot with a key file;
- **(b)** Authentik on its own subdomain, `auth.<domain>`, amending D-096 (c).

## 4. Validation Performed

- **Arithmetic.** The rubric-minimum example was recomputed: 2/5 × 5 = 2.00 and (2 − 1)/(5 − 1) × 5 = 5/4 = 1.25.
- **Purge protocol.** Each crash point in §9.1 was walked through: every point either leaves no change or ends in a completed purge after replay.
- **Cross-references.** All decision and acceptance-criterion identifiers in the changed documents resolve.
- **Tests.** No application code, schema or deployed system exists; no tests were run.

## 5. Readiness for Follow-Up Review

Architecture v0.6 and ADR-006, ADR-009, ADR-010 and ADR-012 are ready for follow-up review of §9, §9.1, §10.4, §14, §17.2 and §17.3. The two items under Q-73 await the owner.
