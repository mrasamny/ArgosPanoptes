# Follow-up review — architecture v0.7 and changed ADRs

## 1. Review metadata

Review ID: ARCH-002 · Date: 2026-11-29 · Phase: Phase 4
Reviewed revision: phase/architecture at 761e3b56f3d63ecd85215d86601052d1d43ea5a4, including uncommitted documents. main is the approved baseline at the same commit.

I reviewed architecture v0.7, changed ADR-006, ADR-009, ADR-010, and ADR-012, together with ARCH-001, its development response, D-098, and applicable approved requirements.

## 2. Executive summary

Five ARCH-001 findings are resolved at the design level. D-098 approves an encrypted Authentik volume and explicitly accepts the shared-origin risk; versioning and fingerprint rules are now specific enough to preserve results. The purge protocol is improved but leaves a recovery window while an accepted correction exists only in the local ledger. Its remote-copy checks also need a content-level guarantee.

## 3. Summary of findings

0 Critical · 1 High · 1 Medium · 0 Low · 0 Advisory

| Earlier finding | Status |
|---|---|
| ARCH-001-01 — Authentik encryption | Resolved by the D-098 LUKS design |
| ARCH-001-02 — In-place result changes | Resolved |
| ARCH-001-03 — Fingerprint fields | Resolved |
| ARCH-001-04 — Shared origin | Resolved as an explicitly accepted residual risk under D-098 |
| ARCH-001-05 — Purge durability | Partially resolved |
| ARCH-001-06 — Baseline metadata | Resolved |

## 4. Detailed findings

### ARCH-002-01 — An accepted correction can be lost before off-server mirroring

High · Privacy and recovery · BR-R07, BR-R08, AC-16.7, AC-35.2

The purge sequence writes a local intent and commits the correction with quarantine at step 2; the off-server copy follows at step 3. The restore rule acknowledges that replay works only if a ledger copy survives.

Concrete failure sequence: Restore from a database backup taken before the correction; after step 2, OneDrive is unavailable and the host is lost with its local ledger. The off-server ledger has no new intent. Replay cannot identify the correction, so the restored backup can expose evidence now known to come from fewer than five eligible students. Quarantine protects the running database; it does not protect this restore.

Correction: Make an independent durable copy of the intent a prerequisite to treating the correction as accepted, or define another recovery mechanism that prevents a pre-correction backup from serving users when the newest intent was lost. Verification: Repeat the above sequence, including permanent loss of the local ledger before step 3; the restored service must not expose the purged evidence.

### ARCH-002-02 — Remote-ledger verification does not yet prove matching content

Medium · Recovery integrity · ADR-009, AC-16.7

Step 3 describes rclone check as comparing a hash reported by OneDrive. That behavior must be established for the configured encrypted-file path: rclone documents (https://rclone.org/commands/rclone_check/) content download as the check when compatible hashes are unavailable, and OneDrive’s usual backend hash is QuickXorHash (https://rclone.org/onedrive/). The manual fallback confirms only the displayed file size, which cannot distinguish a current ledger from a different same-size copy.

Impact: Step 4 could delete the live evidence while the off-server ledger lacks its intent, allowing a later restore to resurrect it. Correction: Specify and test a comparison of the remote file’s content against the intended encrypted ledger, including the manual path; do not treat equal size alone as verification. Verification: A stale, same-size remote ledger is rejected and the purge remains pending.

## 5. Validation performed

I checked each ARCH-001 finding against the revised architecture and ADRs, independently walked the purge sequence through host-loss and restore cases, and confirmed D-098’s chosen address and accepted risk in the decision log. I checked rclone’s official verification documentation. No deployed system, schema, or application tests were available; none were run. No repository files were changed.

## 6. Outstanding questions

Which independent durable location will hold a purge intent when OneDrive is unavailable, and what exact content check will authorize deletion in the manual fallback?

## 7. Overall recommendation

Recommend revision and follow-up review of the purge-recovery design. The other reviewed corrections are adequate as architecture decisions. Only the project owner may approve Phase 4.