# Follow-up review — purge and backup design

## 1. Review metadata

Review ID: ARCH-005 · Date: 2026-11-29 · Phase: Phase 4
Reviewed revision: phase/architecture at 761e3b56f3d63ecd85215d86601052d1d43ea5a4, including uncommitted architecture v0.12, ADR-009, ADR-010, and SRS v1.6. main is the approved baseline at that commit.

Scope: §9.1, §17.4, ADR-009, and ADR-010, evaluated against ARCH-004, its development response, D-100, and the approved privacy and recovery requirements.

## 2. Executive summary

The staging-pull design addresses the four ARCH-004 findings in principle. D-100 and SRS v1.6 explicitly authorize the temporary local-only recovery exception; manual backup copies and manually supplied restore ledgers are withdrawn; and a local ledger mirror addresses single-volume loss.

Two details still prevent the described workflow from being verified: staging is required to check a hash chain inside files it cannot decrypt, and its specified SSH permissions do not provide the write path needed for restoration.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 1 | 1 | 0 | 0 |

Earlier findings: ARCH-004-01 resolved by D-100 and SRS v1.6’s explicit exception; ARCH-004-02 resolved for the withdrawn manual restore path; ARCH-004-03 resolved; ARCH-004-04 resolved at the design level.

## 4. Detailed findings

### ARCH-005-01 — Staging cannot perform the specified ledger-chain verification on ciphertext alone

High · Purge integrity · BR-R08, AC-16.7, AC-35.2; ADR-009

§9.1 requires staging to check sequence numbers and the hash chain before issuing the signed receipt that permits a correction to be acknowledged. The same section says each encrypted record carries its sequence number and previous-record hash, while staging holds only ciphertext and never has the decryption key. ADR-009 repeats both claims.

Staging can hash ciphertext and inspect a filename, but the design does not give it access to the previous-record hash inside an encrypted record. It therefore cannot perform the stated chain check. A receipt from a pull that skipped this check would not establish the guarantee on which purge acknowledgment and restore depend.

Correction: Define a verifiable outer record format or sidecar manifest that exposes the required chain fields without exposing assessment data, and specify how staging authenticates and checks it. Alternatively, narrow the receipt claim and place the full chain verification at a point that has the key. Verification: Have staging reject a missing record, altered ciphertext, a mismatched predecessor hash, and a mismatched head without decrypting any record.

### ARCH-005-02 — The production-loss restore lacks a specified write-capable SSH path

Medium · Recovery operations · AC-35.1, AC-35.2; ADR-010

The staging access design gives it a forced read-only pull command and a receipt-only command on production. The production-loss procedure then requires staging to push the dump and ledger to rebuilt production. Neither specified command can do that, and the procedure does not describe how a suitable credential is provisioned during recovery.

Impact: The stated restore cannot be executed using the documented access model, risking the one-week RTO or an improvised broad SSH grant.

Correction: Define an operator-controlled, temporary restore credential or equivalent transfer path, including its permitted destination and removal after recovery. Verification: Complete the production-loss drill using only the documented credentials and permissions.

## 5. Validation performed

I traced acknowledgment, staging receipt, backup pull, local-only operation, and restore after production loss. I compared each ARCH-004 finding with the development response and checked the D-100 exception in AC-35.1. This is a document review; no implementation or tests for these paths exist, and no tests were run. No repository files were changed.

## 6. Outstanding questions

Which chain fields can staging inspect without the offline key, and which credential will authorize the staging-driven restore to rebuilt production?

## 7. Overall recommendation

Recommend revision and follow-up review of the ledger verification and restore access design. Phase 4 approval remains the project owner’s decision.