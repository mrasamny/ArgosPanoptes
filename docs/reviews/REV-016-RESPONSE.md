# Development Response to REV-016 — Architecture Follow-Up Review (ARCH-002)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-016-ARCHITECTURE.md` (review ID ARCH-002, 2026-11-29) |
| Response date | 2026-11-29 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/architecture` at `761e3b5`, plus the uncommitted architecture v0.7 and ADRs |
| Revised documents | `ARCHITECTURE.md` v0.8 (§9.1, §20, header, change history); ADR-009; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that five ARCH-001 findings are resolved, and that ARCH-001-05 (purge durability) is partially resolved. They reported one High and one Medium finding. **Both are accepted.** Each exposes a gap in the development agent's purge protocol, and neither needs a new owner decision.

| Finding | Classification | Correction |
|---|---|---|
| ARCH-002-01 Accepted correction lost before off-server mirroring (High) | Accepted | A correction is accepted only after its `intent` is verified off-server; until then it is pending and the unit is on hold (§9.1) |
| ARCH-002-02 Remote verification does not prove matching content (Medium) | Accepted | Byte-for-byte comparison with `rclone check --download`; the manual fallback checks the SHA-256 of the copy downloaded back from OneDrive; per-record ledger files (§9.1) |

## 2. Finding-by-Finding Response

### ARCH-002-01 — An accepted correction can be lost before off-server mirroring (High)

**Classification: Accepted.**

**Rationale.** The reviewer's sequence is correct:

1. In v0.7, step 2 committed the correction, with quarantine, before step 3 made the off-server copy.
2. Losing the host, with its local ledger, between those steps left no surviving record of an accepted correction.
3. A restore from a pre-correction backup would then serve evidence that the system had already established came from fewer than 5 eligible students.

Quarantine protected only the running database.

**Correction (§9.1, ADR-009).** The order is reversed, and "accepted" is redefined:

1. **Pending and hold.** The user confirms the correction. It is recorded as **pending**, and the unit is placed on **hold** at once: excluded from every result and readable by no one. The `intent` record is written locally.
2. **Off-server copy, content-verified** (see ARCH-002-02).
3. **Only then is the correction accepted,** and the purge runs.

So **every accepted correction has a verified off-server `intent`**, and replay always finds it, even if the host and its local ledger are lost.

**Answer to the reviewer's question** ("Which independent durable location will hold a purge intent when OneDrive is unavailable?"):

- OneDrive remains the independent location.
- When rclone cannot reach it, an Administrator copies the file manually, and the copy is content-verified.
- No correction is accepted until one of those two paths succeeds.

**Residual risk.** If the host is lost while a correction is still pending (before step 2 completes), the correction is lost, like any change within the backup window. The restored system then holds the evidence as of the backup date. The user had been told the correction was pending, not accepted. Mitigations:

- **The window is short.** It is seconds when OneDrive is reachable. Otherwise it lasts until the manual fallback is completed.
- **Pending corrections are visible.** They appear on the task lists of the submitter, the course's Directors and the Administrators.
- **The restore runbook covers them.** The operator lists the newest off-server ledger record, asks Directors to confirm any correction that was pending at the time of loss, and has those corrections re-entered before normal use.

This residual risk is recorded in §20 for the owner's awareness at Phase 4 approval.

**Verification (reviewer's sequence).**

- **Host lost after step 2:** a restore from a pre-correction backup purges the unit during replay, before any user is admitted, so no purged evidence is served.
- **Host lost before step 2:** the correction is reported as never accepted, and is re-entered under the runbook.

### ARCH-002-02 — Remote-ledger verification does not yet prove matching content (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct on both counts:

- v0.7 relied on "the hash OneDrive reports", which is only meaningful if the remote and local files share a hash type. rclone falls back to downloading when they do not.
- The manual fallback compared only the displayed file size, which cannot distinguish a current ledger from a stale file of the same size.

**Correction (§9.1, ADR-009).**

- **Automatic path:** `rclone check --download` always downloads the remote file and compares it byte for byte with the local file. It does not depend on OneDrive's QuickXorHash. Ledger files are small, so the download costs little.
- **Manual path:** the Administrator downloads the file back from OneDrive and selects it on the confirmation page.
  - The browser computes its SHA-256 with the Web Crypto API and sends only the hash, which keeps ADR-003's no-upload rule.
  - The server compares that hash with its local file's hash.
  - Any mismatch is rejected, even at the same size, and the correction stays pending.
- **Per-record ledger files.** Each record is its own file, named `<sequence>-<purge-id>-<type>.enc`, so no ledger file is ever overwritten, and a stale copy cannot stand in for a newer one.

**Verification.** A stale remote file of the same size is rejected by both the automatic and the manual checks, and the purge remains pending.

## 3. Changes Requiring Owner Approval

None. The corrections tighten the approved purge design (D-070, D-074), and the backup arrangements of D-096 and D-097.

The residual risk of a host loss while a correction is pending is stated for the owner's awareness when approving Phase 4.

## 4. Validation Performed

**Host-loss and restore walk-through.** Each step of the revised §9.1 was walked through for:

- a crash;
- host loss;
- a restore from a pre-correction backup, with and without the local ledger;
- the manual path.

Every case either leaves the correction pending (not accepted) or ends with the purge completed before users are admitted.

**Cross-references.** All identifiers in the changed documents resolve.

**Tests.** No application code, schema or deployed system exists; no tests were run.

## 5. Readiness for Follow-Up Review

Architecture v0.8 §9.1 and ADR-009 are ready for follow-up review of the purge-recovery design.
