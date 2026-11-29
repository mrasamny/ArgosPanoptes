# Follow-up review — revised purge and backup design

## 1. Review metadata

Review ID: ARCH-004 · Date: 2026-11-29 · Phase: Phase 4
Reviewed revision: phase/architecture at 761e3b56f3d63ecd85215d86601052d1d43ea5a4, including uncommitted architecture v0.10 and ADR-009. main is the approved baseline at that commit.

I reviewed §9.1, §17.4, ADR-009, ARCH-003 and its development response, D-099, and the applicable SRS recovery and privacy requirements.

## 2. Executive summary

The revised design removes the manual ledger-upload verification and makes the local-only backup mode explicit. Those changes address important parts of ARCH-003. Four issues remain, chiefly a mistaken interpretation of the four-month recovery point objective and a manual restore check that cannot detect a complete but stale ledger.

ARCH-003 status: 01 resolved at the acknowledgment-design level; 02 resolved, subject to the contradictory manual-backup instruction below; 03 partially resolved.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 2 | 2 | 0 | 0 |

## 4. Detailed findings

### ARCH-004-01 — Local-only backups do not meet the approved recovery objective

High · Recovery · NFR-ARC-005, AC-35.1; D-062, D-099

§17.4 states that a host loss destroys every backup, but concludes that adding an off-server destination within four months of go-live meets the four-month RPO. That does not follow: a host loss during those first four months has no surviving recovery point and cannot meet the one-week restore requirement. D-099 expressly says NFR-ARC-005 still applies.

Impact: Production data and Authentik identities could be permanently lost during the proposed deployment period.

Correction: Reconcile the owner-approved deferral with the SRS before approving this deployment design: provide a recoverable copy from go-live, or explicitly amend the recovery requirement and document the period of accepted total-loss risk. Verification: Demonstrate restoration after a simulated host loss on an arbitrary day after go-live, against the requirement that is ultimately approved.

### ARCH-004-02 — A complete but stale manual ledger can pass the restore gate

High · Privacy and recovery · BR-R08, AC-16.7, AC-35.2

The --ledger-dir procedure checks a downloaded record chain against the head downloaded with it. An older folder containing records 1–10 and its matching old head is internally complete even when OneDrive now contains record 11, a later purge intent. If an operator supplies that older folder while restoring a backup predating record 11, the stated checks pass and that evidence can be served. The verification plan calls for rejecting a “stale head,” but specifies no independent current value against which to recognize one.

Correction: Give the manual restore gate an authoritative freshness check independent of the supplied folder, or keep users blocked until the current remote head can be verified through an authenticated channel. Verification: Supply a valid, contiguous older ledger and matching older head after a later purge; restoration must not admit users.

### ARCH-004-03 — §9.1 still permits the manual backup copy that its rules forbid

Medium · Design consistency · ADR-009; D-099

Rule 2 and §17.4 forbid hand-copying database backups off-server without verified ledger delivery. The unreachable-location paragraph nevertheless says backups “may still be copied to OneDrive by hand under D-097.” D-099 changed that earlier fallback.

Impact: An operator following the latter instruction could create a restorable pre-purge backup without its later purge records.

Correction: Make the operational instruction agree with D-099 and Rule 2. Verification: Every described backup path either delivers and verifies the corresponding ledger or explicitly prevents the database backup from leaving the host.

### ARCH-004-04 — Loss of only the local ledger blocks recovery from surviving local backups

Medium · Recovery availability · AC-35.1, AC-35.2

In local-only mode, the ledger and backups are on separate host volumes. The restore gate correctly refuses to open if the ledger volume is missing. A failure of that volume alone can therefore leave intact database backups that cannot safely be restored. The design assesses whole-host loss but does not address this narrower failure.

Correction: Define how local backups and the current ledger survive a single-volume failure together, or document that this failure cannot meet the recovery target. Verification: Lose the ledger volume while retaining the backup volume and demonstrate a safe restore within the approved RTO.

## 5. Validation performed

I traced local-only and off-server operation, normal startup, restored startup, manual ledger retrieval, whole-host loss, and single-volume loss. I compared ARCH-003’s three findings with the revised response and D-099. No application implementation or tests exist for these paths; no tests were run. No repository files were changed.

## 6. Outstanding questions

Does the owner intend D-099 to grant a temporary exception to the approved RPO and RTO? What independent value will establish that a manually supplied ledger head is current?

## 7. Overall recommendation

Recommend revision and follow-up review. The owner’s backup deferral is recorded, but the architecture currently claims compliance with a recovery requirement it cannot satisfy in local-only mode. Only the project owner may approve Phase 4.