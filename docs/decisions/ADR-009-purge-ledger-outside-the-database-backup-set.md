# ADR-009: Purge ledger outside the database backup set

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

BR-R08 purges evidence when a correction shows fewer than 5 eligible students. A restored backup taken before the purge would resurrect the data, so the purge ledger must be replayed after restore (AC-16.7, AC-35.2). A ledger stored only inside the database would be rolled back by the same restore.

## Decision

**Where the ledger lives:**
- append-only record files on a separate volume, outside the database backup set;
- each record holds only non-identifying identifiers: unit, dataset and version identifiers, and the time;
- **the ledger is at least as durable as every backup** (D-099): every record is stored, and verified, in each location that holds a database backup, including the host's local backup volume, which keeps a live **ledger mirror** outside the dump files (REV-018 ARCH-004-04). Until an off-server location is decided, backups and the ledger both stay on the host. Afterwards, every record is copied there, encrypted, and verified by reading it back, and no database backup leaves the host before the ledger does.

**Protocol** (revised for REV-015 – REV-017; full detail in `ARCHITECTURE.md` §9.1):

**The ledger:**

- each record (`intent`, `committed`) is its own file: a **plaintext envelope** (format version, global sequence number, type, purge ID, and the SHA-256 of the entire previous record file) around a payload encrypted with the ledger key by authenticated encryption, with the envelope as associated data (REV-019);
- a `head` file holds the latest sequence number and the hash of that record file;
- the envelope reveals nothing beyond the file name, so the chain can be checked without a key; the key holder also detects any altered envelope at decryption.

**Off-server location: the staging server, by pull** (D-100). Staging is reachable only inside DSU, so it connects out to production over SSH. It pulls ledger records about every 15 minutes, checks the chain from the envelopes without decrypting (contiguous sequence numbers, each `prev_hash`, `head`, and that records it already holds are unchanged), and writes back a **receipt signed with its own key** (highest sequence number and file hash held). The receipt claims only that chain; payload authentication is checked by production at startup and restore. It pulls the nightly encrypted dumps only after a successful ledger pull. Staging never holds the decryption keys.

**Local-only mode** applies only while the pull is not yet working (D-100 (d)): a correction is acknowledged once its `intent` and `head` are fsynced to both the ledger volume and the backup-volume mirror, and the mirror copy is verified; step 2 is skipped.

**Steps:**

1. The user confirms. The `intent` is written locally, and the unit is placed on a **provisional hold**. The correction is **not yet acknowledged**.
2. Staging's next pull collects the `intent` and `head` and returns a **signed receipt**; the server checks the signature and that the receipt's sequence number and hash match its chain.
3. **Only now is the correction acknowledged as recorded.** The purge runs in the same transaction.
4. The `committed` record and `head` are written locally; staging collects them on its next pull.

**When staging cannot pull,** corrections wait, held and unacknowledged, and Administrators are alerted after one hour. No manual path substitutes for step 2, and no backup is copied off the host by hand.

**Replay and the restore gate** (fail closed):

- **after a restore** (a restore marker), users are not admitted until:
  - in pull mode, staging has delivered its complete ledger with a `head` **signed after the restore began**, so an older copy cannot be replayed; in local-only mode, the ledger volume or, if it is lost, the mirror is used;
  - the sequence numbers are contiguous and the hash chain matches `head`;
  - every unapplied `intent` has been completed;
- **after a normal restart,** the local chain check suffices;
- **no manually supplied ledger can open the system** (REV-018 ARCH-004-02): a downloaded folder carries its own `head`, so a complete but stale copy could not be recognized. The v0.9 `--ledger-dir` restore is withdrawn. If staging is unavailable at restore, the system stays closed.
- **after production is lost,** the operator installs a **temporary restore key** on the rebuilt server: generated on staging per restore, write-only (`rrsync -wo`) to one inbox, limited to staging's address, expiring after 7 days and removed when the restore completes. The restore script on staging pushes the dump, the ledger and the freshly signed `head` into the inbox, and the production restore script completes the restore.

Replay is idempotent, and rolls forward, never back.

## Alternatives Considered

- **Ledger in the database:** defeated by the restore it is meant to correct.
- **Ledger only on the server:** lost with the server.
- **Push to OneDrive through rclone (D-096, D-097):** superseded by D-100. It needed tenant approval and a token reaching the owner's whole OneDrive, and a compromised production server could delete the copies.
- **A manually supplied ledger at restore (`--ledger-dir`, v0.9):** its freshness cannot be established independently of the folder itself (REV-018).
- **Ledger and backups on separate local volumes without a mirror (v0.10):** losing only the ledger volume would make intact backups unsafe to restore (REV-018).

## Consequences

- The restore procedure is automatic and safe (AC-35.2).
- Purges are rare, so synchronous mirroring costs little.
- **The running system hides the unit at once** (provisional hold), even when the off-server copy is delayed.
- **An acknowledged correction always has its `intent` on staging, confirmed by a signed receipt**, and a restore cannot admit users without staging's complete, freshly signed ledger. Its evidence is therefore never served after a restore.
- **Residual risk.** A host lost before step 2 loses a correction that was never acknowledged, and the user had been shown that. It must be re-entered.
- **Backups do not block deployment** (D-099, D-100). In local-only mode, a host loss destroys backups and ledger together, so no backup can resurrect purged evidence; a loss of the ledger volume alone is recovered from the mirror. Local-only mode does not meet NFR-ARC-005 for host loss and runs under the owner's exception (SRS v1.6 AC-35.1). A later off-server backup location must also hold the verified ledger. Hand-copied database backups are not permitted, because the server cannot verify that the ledger went with them.
- **Verification (Phase 8):**
  - crashes after each step;
  - loss of the host before and after step 2, with a restore from a pre-correction backup;
  - a missing record, or an older but internally consistent ledger placed on the host after a later purge (users stay blocked);
  - staging unavailable at restore, or a `head` signed before the restore began (users stay blocked);
  - a forged or mismatched receipt (rejected; the correction stays unacknowledged);
  - on staging, without decryption: a missing record, altered ciphertext, a mismatched `prev_hash` or `head`, or a changed record already held (rejected; no receipt, no backups pulled);
  - a payload that fails authentication (users stay blocked);
  - the production-loss restore using only the temporary restore key;
  - a failed ledger pull (no backups pulled that night);
  - loss of the ledger volume with the backup volume intact (the mirror is replayed);
  - a locally correct `intent` with no receipt, which is never acknowledged.

## References

D-070, D-074, D-099, D-100; BR-R08; AC-16.5 – AC-16.7, AC-35.2
