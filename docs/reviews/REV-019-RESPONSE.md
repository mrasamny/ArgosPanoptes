# Development Response to REV-019 — Purge and Backup Design Follow-Up Review (ARCH-005)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-019-ARCHITECTURE.md` (review ID ARCH-005, 2026-11-29) |
| Response date | 2026-11-29 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/architecture` at `761e3b5`, plus the uncommitted architecture v0.12, ADR-009, ADR-010 and SRS v1.6 |
| Revised documents | `ARCHITECTURE.md` v0.13 (§9.1, §17.3, §17.4, §20, header, change history); ADR-009; ADR-010; ADR-012; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that the ARCH-004 findings are resolved, and reported one High and one Medium finding. **Both are accepted.** No owner decision is needed: both corrections specify how D-100 works without changing what it decided.

While fixing ARCH-005-01, the development agent found a **related inconsistency of its own**. ADR-012 said the ledger was encrypted to the owner's *offline* key, yet production must read its own ledger at every restart. It is corrected here.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| ARCH-005-01 Staging cannot check the chain on ciphertext (High) | Accepted | Plaintext envelope with the chain fields around an authenticated-encrypted payload; the receipt claims only what staging can check | No |
| ARCH-005-02 No write path for the production-loss restore (Medium) | Accepted | A temporary, per-restore, write-only, expiring restore key to one inbox | No |

## 2. Finding-by-Finding Response

### ARCH-005-01 — Staging cannot perform the specified ledger-chain verification on ciphertext alone (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. v0.12 placed the sequence number and previous-record hash inside the encrypted record, while staging holds no key. The receipt therefore claimed a check staging could not make.

**Correction.** The reviewer's first option is adopted: a verifiable outer format.

**Record format (§9.1):**

- **Envelope (plaintext):** format version, sequence number, record type, purge ID (a random identifier), and `prev_hash`, the SHA-256 of the **entire previous record file**;
- **Payload (encrypted):** the record fields, encrypted with the ledger key by AES-256-GCM, with the envelope as associated data;
- **`head`:** the latest sequence number and the SHA-256 of that record file.

**Why the envelope is safe.** It exposes nothing new: every field was already in the file name, and none identifies a course, section, program or person.

**What staging checks on every pull, without any key:**

1. the sequence numbers are contiguous from 1;
2. each file's `prev_hash` equals the SHA-256 of the previous file;
3. `head` names the highest sequence number and that file's hash;
4. every record staging already holds is byte-identical on production. Staging keeps records append-only and refuses a changed or removed record.

Any failure means no receipt, no backups pulled that night, and an Administrator alert.

**How the checks are authenticated:**

- the transfer runs over SSH, with staging pinning production's host key;
- because the hash covers the whole file, altering any ciphertext byte breaks the next record's `prev_hash`, or the `head` for the last record;
- because the envelope is associated data, an altered envelope fails decryption at the key holder.

**Receipt claim narrowed.** A receipt now states only what staging checked: a complete, unaltered chain of files up to a sequence number. Payload authentication is checked where the key is: by production at every startup, and by the rebuilt server at restore. A failure there keeps users out.

**Residual limit.** An attacker controlling production could append a record with a valid envelope and a garbage payload. Staging would accept it, and the key holder would reject it at the next startup or restore. The system fails closed; evidence is not served.

**Related correction (ADR-012, §17.3).** The ledger key is now a symmetric host key kept with the other application keys and in the owner's offline recovery kit. It is no longer the offline backup key, which production could not use to read its own ledger at restart.

**Verification (Phase 8).** As the reviewer specifies, staging rejects each of the following **without decrypting any record**:

- a missing record;
- altered ciphertext;
- a mismatched `prev_hash`;
- a mismatched `head`;
- a changed copy of a record it already holds.

In addition, a valid envelope with an unauthenticated payload keeps users out.

### ARCH-005-02 — The production-loss restore lacks a specified write-capable SSH path (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. Staging's standing keys can only read and deliver receipts, yet the restore required staging to push files. Improvising a broad grant during a recovery is exactly the risk the reviewer names.

**Correction (§9.1).** A **temporary restore key**, under the operator's control:

| Property | Setting |
|---|---|
| Creation | Generated on staging by the restore script for each restore; only the public key leaves staging |
| Installation | The operator adds the public key to a dedicated `restore` account on the rebuilt server, using their own administrator shell |
| Permission | Forced command `rrsync -wo /srv/restore-inbox`: write-only, one empty inbox, no shell, forwarding or reads |
| Source | Staging's address only (`from=` and firewalld) |
| Lifetime | `expiry-time` of 7 days, covering the RTO |
| Removal | The production restore script deletes the key and empties the inbox on completion; the expiry ends it otherwise; staging deletes its private key |

**Revised steps:**

1. The operator rebuilds production with the offline recovery kit: the backup key, the ledger key, the keyring and staging's receipt public key.
2. The operator runs the restore script on staging, which creates the restore key; the operator installs it on production.
3. Staging pushes the dumps, the ledger and a freshly signed `head` into the inbox.
4. The operator runs the restore script on production, which checks, decrypts, restores and replays, and admits users only when the gate passes.
5. Staging's normal keys are reinstalled, and the temporary key is removed.

**Verification (Phase 9 drill).** The production-loss drill is completed using only the documented credentials. The drill also confirms that the restore key cannot read anything, cannot write outside the inbox, and has been removed or has expired.

## 3. Changes Requiring Owner Approval

None. Both corrections, and the ADR-012 correction, specify the mechanism of approved decisions D-096, D-098 and D-100 without changing them.

## 4. Validation Performed

**Walk-through.** The revised §9.1 was traced for:

- a normal pull and receipt;
- a pull meeting each tampering case: missing, altered, reordered, a stale `head`, and a rewritten record already held;
- a garbage payload under a valid envelope;
- the production-loss restore from rebuild to admission.

**Cross-references.** All D-, Q- and AC- identifiers in the changed documents resolve.

**Tests.** No application code, schema or deployed system exists; no tests were run.

## 5. Readiness for Follow-Up Review

Architecture v0.13 §9.1, §17.3 and §17.4, with ADR-009, ADR-010 and ADR-012, are ready for follow-up review. No owner questions are open.
