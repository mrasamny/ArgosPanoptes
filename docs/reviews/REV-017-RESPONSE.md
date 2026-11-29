# Development Response to REV-017 — Purge Design Follow-Up Review (ARCH-003)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-017-ARCHITECTURE.md` (review ID ARCH-003, 2026-11-29) |
| Response date | 2026-11-29 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/architecture` at `761e3b5`, plus the uncommitted architecture v0.8 and ADR-009 |
| Revised documents | `ARCHITECTURE.md` v0.9 (§9.1, §17.4, §20, §21, header, change history); ADR-009; `OPEN_QUESTIONS.md` v0.22; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that v0.8's automatic path closes ARCH-002's main durability gap, and reported one High and two Medium findings. **All three are accepted.** Two come from the development agent's manual fallback, which could not prove that a file was off-server.

**The correction:**

- a correction is **acknowledged** only after its purge `intent` is verified off-server by the server itself;
- the unverifiable manual path is **withdrawn** for the ledger;
- a hash-chained ledger and a **fail-closed restore gate** are added.

**One owner decision follows (Q-74):** making working rclone a go-live prerequisite, and choosing a verifiable alternative if DSU blocks it.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| ARCH-003-01 Lost pending correction can re-expose evidence (High) | Accepted | Acknowledged only after off-server verification; restore gate (§9.1) | No |
| ARCH-003-02 Manual hash check does not prove the file is on OneDrive (Medium) | Accepted | Manual path withdrawn; only server-verifiable locations | **Yes** (Q-74) |
| ARCH-003-03 Restore undefined when rclone is blocked (Medium) | Accepted | `--ledger-dir` restore with the same completeness check; users blocked until it passes (§9.1) | No |

## 2. Finding-by-Finding Response

### ARCH-003-01 — A lost pending correction can re-expose small-population evidence (High)

**Classification: Accepted.**

**Rationale.** The reviewer is right that relabelling a confirmed, held correction as "pending" did not change the privacy outcome. The system had stored the knowledge, acted on it with a hold, and could then lose it with the host. A runbook that depends on Directors remembering cannot prove completeness.

**Correction (§9.1).** The reviewer's second option is adopted: **nothing is acknowledged until it is durable off-server.**

**Step 1, when the user confirms:**

- the `intent` is written locally, and the unit is placed on a provisional hold;
- the user is shown "Not yet recorded", with an explanation;
- the correction appears on the submitter's and Administrators' task lists, and Administrators are alerted after one hour.

**Step 2, the off-server copy.** The server uploads the `intent` and the ledger `head`, then **reads them back** and compares them byte for byte.

**Step 3, acknowledgment.** Only after step 2 is the correction acknowledged as recorded, and the purge runs.

**The restore gate fails closed:**

- the ledger is hash-chained (sequence number and previous-record hash), with a `head` file;
- after a restore, **no user is admitted** until:
  - the complete off-server ledger has been read;
  - the chain is contiguous and matches `head`;
  - every unapplied `intent` has been completed.

So no acknowledged correction can be lost, and no restore can serve its evidence.

**Residual risk.** If the host is lost before step 2, a correction that was never acknowledged is lost. The system had explicitly told the user it was not yet recorded. No design can keep information the host never managed to store elsewhere. The window is seconds when the off-server location is reachable, and an outage is visible at once through the hold, the task lists and the alert.

**Verification (reviewer's sequence).**

- **Host lost after step 1 but before step 2:** the correction was never acknowledged. The restored system behaves exactly as before the correction was entered, and the user was told it was not recorded.
- **Host lost after step 2:** the restore gate requires the complete off-server ledger. Replay removes the evidence before any user is admitted.

### ARCH-003-02 — The manual hash check does not prove the file is on OneDrive (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. A browser digest proves which bytes were selected, not where they came from. Selecting the original local download would have passed the check.

**Correction.**

- **Manual path withdrawn.** The manual "download back and select" verification is withdrawn for the ledger.
- **Rule 2 (§9.1).** The off-server ledger location must be one the **server itself** can read back and verify through an authenticated channel.
- **When the location is unreachable,** corrections wait, held and unacknowledged. No manual path substitutes for verification.
- **Backups are unaffected.** The D-097 manual-copy fallback still applies to backups, whose purpose is recovery, not proof.

**Why owner approval is needed (Q-74).** D-097 anticipated that DSU's tenant might block rclone, with manual copying as the fallback. For the ledger, that fallback is no longer acceptable. Q-74 asks the owner to:

- **(a)** make working rclone access a go-live prerequisite, tested on staging;
- **(b)** choose a verifiable alternative if rclone is blocked. The recommendation is an SFTP folder on another DSU server, such as the staging server, reached with an SSH key, which the server can verify directly without Microsoft approval.

**Verification.** A locally correct `intent` with no off-server copy leaves the correction awaiting confirmation, and it is never acknowledged.

### ARCH-003-03 — Restore is undefined when the approved rclone fallback is in use (Medium)

**Classification: Accepted.**

**Correction (§9.1).** When rclone cannot reach the location at restore time, recovery proceeds in three steps:

1. **Download.** The operator downloads the whole ledger folder, including `head`, from OneDrive in a browser.
2. **Copy to the server.** They copy it to the server with their administrator shell access. This is host access, not an application upload endpoint, so ADR-003 holds.
3. **Restore.** They run the restore script with `--ledger-dir`.

The same completeness check applies: contiguous sequence numbers, a valid hash chain, and the highest record matching `head`. **Users stay blocked until it passes and replay finishes.** On any gap, the system stays closed and the script names the missing records.

**Verification (reviewer's case).**

- **Setup:** a pre-purge backup is restored with rclone unavailable, and the purge `intent` exists only on OneDrive.
- **With the folder supplied through `--ledger-dir`:** users stay blocked until replay has removed the evidence.
- **With a record missing, or a stale `head`:** the system does not open.

## 3. Changes Requiring Owner Approval

**Q-74**, recommended for acceptance:

- **(a)** working rclone access to the OneDrive backup folder is a go-live prerequisite;
- **(b)** if DSU blocks rclone, the purge ledger uses an SFTP folder on another DSU server.

## 4. Validation Performed

**Walk-through.** The revised §9.1 was walked through for:

- crashes at each step;
- host loss before and after step 2;
- restore with and without rclone;
- a missing ledger record;
- a stale `head`.

In every case, either the correction was never acknowledged, or the restored system admits no users until the evidence is removed.

**Cross-references.** All identifiers in the changed documents resolve.

**Tests.** No application code, schema or deployed system exists; no tests were run.

## 5. Readiness for Follow-Up Review

Architecture v0.9 §9.1 and ADR-009 are ready for follow-up review. Q-74 awaits the owner.
