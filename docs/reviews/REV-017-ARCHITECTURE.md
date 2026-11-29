# Follow-up review — purge design (§9.1 and ADR-009)

## 1. Review metadata

Review ID: ARCH-003
Date: 2026-11-29
Phase: Phase 4, system architecture
Reviewed revision: phase/architecture at commit 761e3b56f3d63ecd85215d86601052d1d43ea5a4, including uncommitted architecture v0.8 and ADR-009. main is the approved baseline at that commit.

Scope: Architecture §9.1, ADR-009, ARCH-002, and the development response, checked against the SRS, approved decisions, project specification, status, and glossary.

## 2. Executive summary

The automatic path now closes ARCH-002’s main durability gap: an accepted correction has a verified off-server intent before deletion, and rclone check --download provides a content comparison. Rclone documents that --download reads and compares both files’ data. (https://rclone.org/commands/rclone_check/)

Two recovery gaps remain. A host loss can undo a confirmed but pending correction and restore evidence already identified as belonging to fewer than five students. The manual check compares file contents but cannot establish that the selected file came from OneDrive. The design also needs a restore procedure for installations where rclone is blocked.

Earlier findings: ARCH-002-01 partially resolved; ARCH-002-02 partially resolved (automatic path resolved, manual path unresolved).

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 1 | 2 | 0 | 0 |

## 4. Detailed findings

### ARCH-003-01 — A lost pending correction can re-expose small-population evidence

High · Privacy and recovery · BR-R07, BR-R08, AC-16.7, AC-35.2; D-070

§9.1 explicitly says that, if the host is lost before off-server verification, restoring a pre-correction backup restores the evidence with the correction undone. At step 1, however, the user has already confirmed the correction, the database has recorded it, and the unit has been put on hold because its evidence must no longer be readable. The proposed runbook relies on Directors recalling pending corrections and re-entering them before normal use; it cannot establish that the list is complete.

Impact: A restore could serve evidence known before the loss to be from fewer than five eligible students. Calling the correction “pending” limits what the system promises to accept, but does not remove this privacy outcome. D-074 accepts retention in expiring backups; it does not approve serving such evidence after a restore.

Correction: Define a fail-closed recovery gate that can establish whether any pending holds were lost, or make the confirmed hold and intent durable off-server before acknowledging that the correction was recorded. Verification: Lose the host after step 1, restore a backup from before the correction, and demonstrate that affected evidence cannot become readable without a complete reconciliation.

### ARCH-003-02 — The manual hash check does not prove the file is on OneDrive

Medium · Recovery integrity · ADR-009, AC-16.7

The manual fallback asks an Administrator to select a purported OneDrive download. The browser sends only that file’s SHA-256; the server compares it with the local intent. Selecting the original local download instead produces the same hash and passes, even if the OneDrive upload failed or went to the wrong location. A browser digest (https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/digest) establishes the selected bytes, not their origin.

Impact: The purge can be accepted without a recoverable off-server intent, recreating ARCH-002-01’s host-loss sequence through the manual path.

Correction: Require a verification step that obtains the named record from OneDrive through an independent authenticated channel, or an equivalent procedure that demonstrably checks remote existence and content before acceptance. Verification: A locally correct file with no corresponding OneDrive record must leave the correction pending.

### ARCH-003-03 — Restore is undefined when the approved rclone fallback is in use

Medium · Recovery availability · AC-35.2; D-097

D-097 permits manual copying if DSU blocks rclone. Yet §9.1 replay requires the restore script to download every OneDrive ledger file; §17.4 likewise describes only a scripted restore. The manual fallback specifies upload verification, but no way to supply the complete remote ledger to replay when rclone cannot access OneDrive.

Impact: Recovery may be blocked, or an operator may proceed with an incomplete ledger.

Correction: Specify a manual retrieval and completeness check that feeds the same replay gate and fails closed if records cannot be accounted for. Verification: Rehearse a pre-purge backup restore with rclone unavailable and a purge intent held only on OneDrive; users must remain blocked until replay has removed the evidence.

## 5. Validation performed

I compared both ARCH-002 findings with v0.8, traced crashes and host loss before and after off-server verification, and examined automatic and manual recovery paths against BR-R07/R08 and AC-16.5–16.7. I checked rclone’s documented --download behavior. This is a design review: no application or schema exists for these paths, and no tests were run. No repository files were changed.

## 6. Outstanding questions

What authoritative record or recovery gate will prevent a lost pending correction from being overlooked, and how will an operator retrieve and verify the complete ledger when rclone is unavailable?

## 7. Overall recommendation

Recommend revision and follow-up review of the purge recovery paths before Phase 4 approval. This recommendation is advisory; approval remains with the project owner.