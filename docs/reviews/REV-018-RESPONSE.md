# Development Response to REV-018 — Revised Purge and Backup Design Follow-Up Review (ARCH-004)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-018-ARCHITECTURE.md` (review ID ARCH-004, 2026-11-29) |
| Response date | 2026-11-29 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/architecture` at `761e3b5`, plus the uncommitted architecture v0.10, ADR-009 and ADR-010 |
| Revised documents | `ARCHITECTURE.md` v0.11 (§9.1, §17.4, §20, §21, header, change history); ADR-009; ADR-010; `DECISION_LOG.md` (history note on D-099); `OPEN_QUESTIONS.md` v0.23; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer reported two High and two Medium findings. **All four are accepted.** Two are errors in v0.10 introduced by the development agent: the recovery-objective claim and the leftover manual-copy sentence. One reverses the agent's own REV-017 correction (`--ledger-dir`).

**One owner decision follows (Q-75):** whether the approved recovery requirement gets a temporary, documented exception while backups are local only.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| ARCH-004-01 Local-only backups do not meet the recovery objective (High) | Accepted | Compliance claim withdrawn; the gap stated as a High risk; Q-75 | **Yes** (Q-75) |
| ARCH-004-02 A complete but stale manual ledger passes the gate (High) | Accepted | `--ledger-dir` restore withdrawn; the gate requires the server to read the off-server `head` itself | No |
| ARCH-004-03 §9.1 still permits manual backup copies (Medium) | Accepted | Sentence replaced; backups stay on the host | No (applies D-099) |
| ARCH-004-04 Losing only the ledger volume blocks recovery (Medium) | Accepted | Ledger mirror on the local backup volume, written and verified before acknowledgment | No |

## 2. Finding-by-Finding Response

### ARCH-004-01 — Local-only backups do not meet the approved recovery objective (High)

**Classification: Accepted.**

**Rationale.** The reviewer is right, and the v0.10 sentence was a logical error. The RPO limits how much data may be lost; it is not a grace period before the first off-server copy. A host lost on day 30 after go-live leaves no recovery point, so neither the 4-month RPO nor the 1-week RTO can be met, whenever a destination is later added.

**Correction:**

- §17.4, §20 and ADR-010 now state that **NFR-ARC-005 is not met for host loss in local-only mode**;
- `DECISION_LOG.md` gets a history note: the consequence recorded with D-099 was wrong. The owner's decision itself is unchanged;
- **Q-75** asks the owner to choose:
  - **(a)** a temporary, documented exception, under which NFR-ARC-005 applies from the day an off-server backup exists and total loss on host failure is accepted until then;
  - **(b)** if (a), an end date for the exception (recommended: 4 months after go-live);
  - **(c)** otherwise, NFR-ARC-005 from go-live, which makes off-server backups a deployment prerequisite and reverses D-099 (a).

The recommendation is (a) with (b), consistent with D-099. On acceptance, SRS v1.6 records the exception in NFR-ARC-005 and AC-35.1.

**Why owner approval is needed.** The correction either amends an approved requirement or reverses an approved decision. Neither is the development agent's to make.

**Verification.** As the reviewer proposes: in Phase 9, a restore after a simulated host loss on an arbitrary day after go-live, against whichever requirement is approved. Under (a), the test applies from the day the off-server destination exists.

### ARCH-004-02 — A complete but stale manual ledger can pass the restore gate (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. A folder downloaded by hand carries its own `head`, so an older folder with records 1 – 10 is internally consistent even when the off-server location holds record 11. The v0.9 verification plan named a "stale `head`" without saying what it would be compared against. The reviewer's question has a plain answer: **no value independent of the folder exists.** After a host loss, the only authoritative current `head` is the one at the off-server location.

**Correction (§9.1, ADR-009).** The reviewer's second option is adopted:

- the `--ledger-dir` restore is **withdrawn**;
- in off-server mode, the restore gate admits users only after the **server itself** reads the current `head` from the off-server location through its authenticated channel;
- if the channel is unavailable at restore time, **the system stays closed**. Privacy takes precedence over restore time.

This replaces the REV-017 ARCH-003-03 correction. Its concern, restore when the channel is down, is now answered by failing closed rather than by a manual path.

**New risk (§20, Medium).** After a host loss, an unavailable channel can keep the system closed beyond the 1-week RTO. It is mitigated because the same channel is exercised on every purge and backup, and in the staging restore drill.

**Verification (Phase 8).** An older, internally consistent ledger and `head` placed on the host after a later purge: users are not admitted. The off-server channel unavailable at restore: users are not admitted.

### ARCH-004-03 — §9.1 still permits the manual backup copy that its rules forbid (Medium)

**Classification: Accepted.**

**Rationale.** The sentence "backups may still be copied to OneDrive by hand under D-097" survived the v0.10 edit and contradicts Rule 2 and D-099.

**Correction.** The sentence is replaced: database backups stay on the host, are not copied off-server by hand, and the D-097 manual-copy fallback no longer applies. The §20 rclone-blocked risk row, which also named the manual copy as its fallback, is corrected. Every described backup path now either delivers and verifies the ledger first or keeps the backup on the host.

**Verification.** A search of the architecture and ADRs finds no remaining instruction that copies a database backup off the host without the ledger.

### ARCH-004-04 — Loss of only the local ledger blocks recovery from surviving local backups (Medium)

**Classification: Accepted.**

**Rationale.** In v0.10, the ledger and the backups were on separate volumes, and only whole-host loss was analysed. Losing the ledger volume alone would leave intact backups that the gate correctly refuses to restore.

**Correction (§9.1, ADR-009).** Rule 1 already requires the ledger in every location that holds a database backup. The local backup volume is such a location, so it now holds a **ledger mirror**:

- a live copy of every record and `head`, outside the dump files;
- written, fsynced and read back **before** a correction is acknowledged; if the mirror write fails, the correction waits, held and unacknowledged;
- at restore, the gate reads the ledger volume or, if it is lost, the mirror; records are combined across locations, and conflicting records at the same sequence number stop the system.

**Outcome by failure:**

| Lost | Result |
|---|---|
| The ledger volume only | Restore from a local backup replays the mirror, which holds every acknowledged correction |
| The backup volume only | The backups are gone; the live database and ledger are unaffected |
| The whole host | Everything is lost together, so nothing can resurrect purged evidence (the recovery gap is ARCH-004-01) |

**Verification (Phase 8).** Remove the ledger volume, keep the backup volume, restore a pre-correction backup: the mirror is replayed and the evidence is removed before users are admitted, within the RTO.

## 3. Changes Requiring Owner Approval

**Q-75**, recommended answer: (a) accept a temporary exception to NFR-ARC-005 while backups are local only; (b) the exception ends 4 months after go-live.

## 4. Validation Performed

**Walk-through.** The revised §9.1 was traced for:

- local-only operation and the mirror write failing;
- normal and restored startup;
- loss of the ledger volume, the backup volume and the whole host;
- an older, complete ledger placed on the host after a later purge;
- the off-server channel unavailable at restore.

In every case, either the correction was never acknowledged, or the restored system admits no users until the evidence is removed.

**Cross-references.** All D-, Q- and AC- identifiers in the changed documents resolve. No remaining `--ledger-dir` or manual backup-copy instruction exists outside the change history and earlier review responses.

**Tests.** No application code, schema or deployed system exists; no tests were run.

## 5. Readiness for Follow-Up Review

Architecture v0.11 §9.1, §17.4, ADR-009 and ADR-010 are ready for follow-up review. Q-75 awaits the owner, and Phase 4 cannot be approved as compliant with NFR-ARC-005 until it is answered.

## 6. Addendum — Owner Decision D-100 (architecture v0.12)

After this response, the owner proposed that the staging server pull backups, and approved it (Q-76, D-100). Q-75 is superseded. Effect on the findings:

- **ARCH-004-01:** resolved by an off-server copy rather than a standing exception. Staging pulls encrypted dumps nightly, so NFR-ARC-005 is met once the pull works. The exception (SRS v1.6, AC-35.1) applies only if the pull is not working at go-live, until it is.
- **ARCH-004-02:** the authoritative current `head` after a restore is one **signed by staging after the restore began**. A `head` signed earlier, or a folder placed by hand, cannot open the system.
- **ARCH-004-03:** unchanged; staging pulls backups only after a successful ledger pull, and nothing is copied by hand.
- **ARCH-004-04:** unchanged; the ledger mirror on the local backup volume is kept in both modes.

Rule 2 now accepts a receipt signed by the backup location with its own key, checked by the server, in place of the server reading the record back. Staging cannot be reached from production, so production cannot read it back directly.
