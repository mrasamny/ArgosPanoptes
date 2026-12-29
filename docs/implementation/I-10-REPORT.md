# Increment Report — I-10 Purge Protocol and Operations

| Field | Value |
|---|---|
| Increment | I-10 Purge protocol and operations (implementation plan v1.0 §3) |
| Branch | `impl/i-10-purge-ops` (from `main` at `0551fbe`) |
| Date | 2026-12-08 |
| Author | Claude Code (development agent) |
| Status | Revised after REV-047. Open until the restore drill on DSU staging is done (D-139) |

## 1. Work Completed

| Plan item (§3, I-10) | Delivered |
|---|---|
| Correction flow below 5 students | When a corrected import or a new declaration shows fewer than 5 eligible students on a section with saved evidence, the withheld path refuses with `code: correction_required`. The screen then opens the dedicated confirmation of UI design §6.9: the consequences in full, and the section's name typed to confirm (UI-07).<br>`POST /units/{id}/corrections` (the section's importers: its instructors and Administrators) then runs step 1. It answers with the correction's state.<br>Only the instrument names leave the browser: no count, score or distribution. The new count is not stored (database design §5.6). |
| The ledger (records, envelope, `head`, mirror) | `argos.ledger`, which works on files only (import-linter forbids it the database and web framework).<br>**Record:** two lines. First, a canonical plaintext envelope: format, sequence, type, purge ID and `prev_hash`, the SHA-256 of the whole previous file. Second, an AES-256-GCM payload, with the envelope as associated data.<br>**File name:** `<sequence>-<purge-id>-<type>.rec`, which must agree with the envelope.<br>**Writing:** records are created exclusively, fsynced (with their directory), read back and compared, in the ledger volume and then the mirror, under an `flock` shared by every process. Only `head` is ever replaced, atomically.<br>**Repair:** copies a record missing from one location and advances a lagging `head` over a valid chain. It never changes or removes a record.<br>**Checks:** the chain is checked without the key (contiguity, `prev_hash`, `head`); payloads are authenticated with it.<br>**Staging's statements:** receipts and restore heads are Ed25519-signed canonical JSON. |
| The purge transaction and guard | `ops.purge.apply` runs database design §7.2 on a dedicated connection, discarded afterwards: the guard row first and removed last (it must remove exactly one row). Each module does its own part:<br>• `findings`: delete the unit's findings; keep every other finding covering it (course, CLO, PLO, program, by term or period, including a session's base term), flagged, with the fixed notice (D-103 – D-105);<br>• `workflow`: clear the unit's reasons and comments, and reissue its snapshots;<br>• `evidence`: delete versions, datasets, submissions and declarations, and add the withheld record (`purged_after_correction`, the instruments, the requester, the purge ID).<br>`purges_applied` and the release of the hold close it. A concurrent duplicate is recognized and rolled back. Audited: `purge_requested` (the user), `evidence_purged` and `snapshot_reissued` (system), with identifiers and counts only (AC-34.1). |
| Snapshot reissue (AC-16.6, AC-28.4) | `workflow.snapshots.reissue`: the report is recalculated from the original manifest without the unit, at the original report revision and with the original expected CLOs, and must reproduce (AC-28.2).<br>The names and states recorded at finalization are carried over (AC-04.2). The purged section is shown as withheld, and each PLO's withheld count is raised.<br>The original's finalizer and methodology are kept, with `reissue_of_finalized_at` and the note "Amended under the small-population rule". Findings on the original are relinked and flagged before the original is deleted. |
| Replay and the restore gate (AC-35.2) | `ops.startup`, before users are admitted, once per start (gunicorn `--preload`), under a lock. It assembles the locations, including staging's restore delivery after a restore in pull mode. It checks the chain, every payload, and the authoritative head (after a restore in pull mode, staging's head signed **after** the restore marker). It refuses a ledger older than the database (a purge recorded as applied but not in the ledger), and local-only mode once staging has held copies. It then completes unapplied intents.<br>**Fail closed:** every request but `/health` answers 503, and `/health` reports `users_admitted`. |
| Backup container | `deploy/images/backup.Dockerfile`: `mysqldump` from the server's own MySQL 8.4 image, and the official `age` release, pinned by SHA-256. Each night, a consistent dump goes through a pipe into `age`, encrypted to the owner's offline key, and is written under a temporary name, synced, then renamed. 14 are kept. |
| Staging pull, receipts and local-only mode | **Production:** the `ops` container takes receipts from the inbox each minute. It accepts one only if staging's signature verifies and the record it names is in this ledger with that hash. Then it completes the corrections the receipt covers.<br>**Staging:** `argos-staging` (the `collector` project) pulls the ledger every 15 minutes through `rrsync -ro`. It runs the four checks without any key, keeps an append-only copy (a changed or removed record is refused) and returns a signed receipt. It pulls dumps nightly, only after a ledger pull that succeeded, and keeps 14 nightly and N monthly. An empty ledger gets a receipt for record 0.<br>**Production host:** `deploy/production/host/` holds the setup script, the receipt forced command and the `authorized_keys` templates.<br>**Local-only mode:** a correction is recorded once its intent is verified in the ledger volume and the mirror. |
| System status | `GET /admin/system` (Administrators): the mode, the last receipt and last refusal, the ledger and mirror, corrections waiting, the last startup's replay, the local backups and the alerts.<br>**Screens:** the `/admin/system` page (S-25); the Administrators' "Attention" items (tasks of kind `system_alert`); corrections in the task lists of their submitter and of Administrators. The banner reads `GET /notices`, the cheap part of the task list (UI design §4.1, §5.3, §7.5). |
| Restore scripts and the temporary restore key | `deploy/production/restore/argos-restore`:<br>• `begin`: the restore marker;<br>• `load`: decrypts in a pipe, re-applies the grants (`migrations.regrant`), migrates;<br>• `finish`: starts the stack, waits for the gate, then removes the temporary key and empties the inbox.<br>`argos-staging restore-key` makes a temporary key and prints its line: write-only to the inbox, from staging's address, expiring in 7 days. `restore-push` sends the dump, staging's ledger and a freshly signed head, then deletes the private key. |
| Deployment files (with the plan's note that production and staging Compose files arrive with I-10) | The application image (`deploy/images/app.Dockerfile`): the built SPA, served by Flask from `ARGOS_SPA_DIR`, multi-architecture, base images pinned by digest.<br>The `assessment` project for staging and production: MySQL with InnoDB encryption at rest through the keyring component, and `app`, `ops`, `backup` and `migrate`, read-only, no new privileges, no core dumps.<br>The `collector` project for staging. |
| Operations drill | `deploy/drill/run-drill.sh` (`make drill`; a CI job). It runs the real images and Compose project, a container standing in for the production host's SSH side, and the collector over real SSH from a fixed address. It covers every host-level item of the architecture §9.1 verification list, with synthetic data and keys (§4). |

## 2. Files

**Backend (new):**
- `src/argos/ledger/`: `records.py` (format, chain, assembly), `store.py` (locations, writing, repair), `statements.py` (receipts and restore heads), `collector.py` (staging), `cli.py` (`argos-staging`).
- `src/argos/evidence/purge.py`: hold, evidence deletion, withheld record, purge bookkeeping, the unit's identity.
- `src/argos/ops/`: `protocol.py` (state files, receipts, marker), `purge.py` (steps 1 – 4, states), `scheduler.py` (the `ops` loop), `status.py` (system status), `cli.py` (`argos-ops`); `startup.py` rewritten (replay and gate).
- `src/argos/api/operations.py` (`/units/{id}/corrections`, `/admin/system`), `src/argos/api/spa.py`.
- `migrations/regrant.py`.
- `tests/ledger/test_ledger.py` (15), `tests/ledger/test_collector.py` (11), `tests/api/test_purge.py` (14).

**Backend (changed):**
- `config.py`: `OpsSettings`, required in staging and production.
- `errors.py`, `api/errors.py`: a machine-readable `code` in problem details.
- `evidence/service.py`: `correction_required`; a held unit takes no evidence.
- `workflow/service.py`: no submission while held; `clear_unit_text`.
- `workflow/snapshots.py`: `containing`, `reissue`, `delete_reissued`.
- `findings/service.py`: `purge_unit`, `relink_snapshot`.
- `api/__init__.py`: the protocol, the gate, the SPA, engine disposal before fork.
- `api/evidence.py`: `correction` on the unit.
- `api/workflow.py`: correction and system-alert tasks; `/notices`.
- `api/health.py`: `users_admitted`.
- `access/policy.py`: `system.status.read`.
- `pyproject.toml`: the `ops` layer above `workflow | findings`, the `ledger` layer and its contract, and the two console scripts.

**Frontend:**
- New: `src/assessments/CorrectionDialog.tsx`, `src/shell/OperationsBanner.tsx`, `src/admin/SystemPage.tsx`, `src/assessments/correction.test.tsx` (8 tests), `e2e/purge.spec.ts`.
- Changed: `ReviewImport.tsx` (the dialog), `WorkspacePage.tsx` (the state), `Layout.tsx` (the banner), `HomePage.tsx` (actions), `AdminHome.tsx` and `App.tsx` (S-25), `api/client.ts` (`code`), the three workspace test fixtures, `e2e/admin.spec.ts` (S-25 with axe), `e2e/global-setup.ts`, `playwright.config.ts` (the development ledger, local-only).

**Deployment and tools:**
- `deploy/images/`: `app.Dockerfile`, `backup.Dockerfile`, `backup/backup.sh`.
- `deploy/production/`: `compose.yaml`, `mysql/` (encryption, keyring, accounts), `host/` (`setup-host.sh`, `argos-receive-receipt`, `authorized_keys.example`), `restore/argos-restore`.
- `deploy/staging/compose.yaml`.
- `deploy/drill/`: `run-drill.sh`, `prodhost.Dockerfile`, `README.md`.
- `tools/drill_seed.py`, `.dockerignore`, `Makefile` (`drill`, the development ledger key), `.github/workflows/ci.yml` (the drill job), `.gitignore`.

**Documents:** `docs/operations/PURGE_AND_BACKUP_OPERATIONS.md` (new), this report, `TRACEABILITY_MATRIX.md` §5.11, `PROJECT_STATUS.md`.

No migration: the purge tables, guard and triggers have been in the schema since I-0.

## 3. Requirements Addressed (plan §10.2, I-10 row)

| Criterion | Status at I-10 |
|---|---|
| AC-16.5 | Complete: CSC 330-01 (scores 8, 6, 10, 4, 7 of 10) and CSC 201 (N 40, T 160). PLO 2 = 71/18 (3.94), then 160/40 (4.00) on both bases. No row of the unit's evidence remains, and no table holds the statistic typed into any free-text path. A later backup holds none of its values (drill). |
| AC-16.6 | Complete: the snapshot is reissued without the section, with the audited note, and reproduces; the original is deleted. |
| AC-16.7 | Complete: a pre-correction backup is restored and the ledger replayed, and no evidence of the section remains. In the drill, after the whole host is lost, a backup of the restored database holds none of its values. |
| AC-35.2 | Complete: replay before users are admitted, fail closed |
| AC-27.4 (BR-R08 exception) | Complete: the purge removes the finalized versions of every cycle |
| AC-28.4 | Complete: reissue is the only change, and only inside the guarded purge |
| AC-34.1 | Complete for purges and reissues (and the correction request) |
| AC-13.12, AC-15.1 (against a backup made by the backup container, §10.2a) | Complete for the standardized CSV and manual entry: the withheld section's record names the instrument and holds no value, and the purged section's seeded value is in no later backup (drill) |
| Database design §15: purge, guard, free text | Complete (§4) |
| Architecture §9.1 verification list | Complete, except the restore drill on DSU staging (§7) |
| AC-35.1 | **Part:** the restore scripts, and a timed restore after simulated host loss in the drill (under a minute; RTO 1 week). The drill on the DSU staging server waits for that server (§8). The owner's restore is I-12. |
| AC-27.7 | Complete: corrections not yet recorded are tasks of their submitter and of Administrators |

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4 | **475 passed** (42 new: ledger 15, collector 11, purge 16; after REV-045 one test replaced by two; REV-046 adds one) |
| Backend: ruff, mypy `--strict`, import-linter (4 contracts) | Clean |
| Frontend: Vitest | **84 passed** (8 new) |
| Frontend: ESLint, `tsc` | Clean |
| End-to-end, Chromium and Firefox | **Passed in CI** (run 48122673541), including the new journey and S-25 with axe. Locally the new journey and the Admin journey pass. On this workstation the full parallel run is unreliable: the development database has grown to 933 units, `/tasks` takes about 14 s, and repeated runs from one address trip the sign-in throttle. CI uses a fresh database (§10). |
| Operations drill | **Passed** (about 70 s): 40 checks (below) |

**The architecture §9.1 verification list:**

| Item | Where |
|---|---|
| Simulated crashes after each step | `test_crashes_after_each_step_are_completed_by_replay`: after the intent only (replay holds and waits); an error inside step 3 (everything rolls back, no guard is left, and protected deletes are refused); step 4 lost (replay writes `committed`) |
| Production lost before and after step 2, with a restore from a pre-correction backup | After: `test_ac_16_7_35_2_restore_after_production_is_lost` and the drill. Before: the correction was never acknowledged; staging's copy lacks it and the gate needs only staging's ledger, so the backup's evidence stands. The tests show the hold and the "not yet recorded" state that told the user. |
| A missing record; an older consistent ledger after a later purge; a head signed before the restore marker | `test_the_gate_stays_closed_on_a_missing_record…`, `test_an_older_consistent_ledger…`, and the restore test |
| On staging, without decrypting: missing record, altered ciphertext, mismatched `prev_hash`, mismatched head, changed copy of a held record | `test_collector.py`, one test each. No receipt is sent and no dumps are pulled. |
| A valid envelope with a payload that fails authentication | Staging accepts it; production refuses it (`test_a_valid_envelope_with_a_garbage_payload…`, `test_the_gate_refuses_a_payload…`) |
| Staging unavailable at restore | The restore test: no delivery, users kept out, 503 |
| A forged or mismatched receipt | `test_pull_mode_holds_the_section…`, the drill |
| A failed ledger pull: no backups that night | `test_dumps_wait_for_a_recent_ledger_pull` and every rejection test; the drill, over SSH |
| Ledger volume lost, backup volume intact | `test_ac_16_7_local_only_restore_replays_the_mirror…`, `test_repair_copies_records…` |
| Staging's account reads only the dumps and ledger; production holds no credential to delete staging's copies | The drill: `../state/`, `/srv/argos/state/` and `../receipts/` are refused, writes are refused, and keys are refused from any other address. Production has no key for staging. |
| A restore after simulated loss, within a week, with the documented credentials only; the temporary key is write-only, cannot read, expires and is removed | The drill |

**Database design §15:** the guard's failure path (the crash test); free text (both AC-16.5 tests seed every path, including return comments, submit notes and the reopen reason, and search every text column); the purge leaves no row (`_evidence_rows`).

## 5. Decisions and Clarifications (plan §11.3)

Each of these follows from the approved designs, or is an implementation detail within them. Items 1, 2 and 8 adjust the wording of an approved document. **The owner confirmed them (D-138).**

1. **Module layers.** Replay completes step 3, which reissues snapshots and treats findings. So `ops` now sits above `workflow` and `findings`, not beside them: architecture §5.1 lists `ops` as depending on `evidence` and `audit` only. Each module still writes its own part of the transaction. The ledger is a separate package below everything, so staging needs no database.
2. **When the purge runs** (AC-16.6 says "on re-finalization"). As architecture §9.1 specifies, the purge and the reissue run when the correction is recorded (step 3), in one transaction. The reopened section is then submitted and finalized again as withheld. Waiting for re-finalization would leave the evidence in official results after the correction is acknowledged.
3. **A restart in pull mode does not complete an unreceipted intent.** Replay holds it and waits for step 2, as the write-sequence table says ("On restart, a held correction waits for step 2"). After a restore, every delivered intent counts as off-server, because staging delivered it.
4. **A ledger-volume write failure refuses the correction** (503, nothing held, nothing changed). A failure to write or verify the mirror holds it as `awaiting_local_write`, and Administrators are alerted at once (UI design §7.5).
5. **The "correction ID"** of the `intent` is its purge ID. The correction has no other record, because the new count is not stored. The intent also records the unit's identity: its course, term, section or group, and **its creation time** from the audited creation event (REV-045 I10-001). Replay purges only a unit whose IDs and creation time all match. A section created after a restore can take the old unit's IDs, but never its creation time. An intent without a creation time never acts. The match is per intent (REV-046 I10-001): an old intent stays inert even when a later intent for the new section names the same IDs.
6. **Local-only mode is one-way.** Once any receipt has been accepted, configuring local-only mode keeps users out, because a backup on staging could lack a later intent (Rule 2). Undoing this is a deliberate owner decision (operations reference §6).
7. **A receipt for an empty ledger** (record 0, covering nothing) shows the pull working before the first correction.
8. **A fifth container and the staging collector.** Architecture §17.1 lists `app`, `mysql`, `backup` and `migrate`. The protocol's loop runs in `ops`, from the application image. The backup image is built on MySQL's own image (for its `mysqldump`) and has no Python. Staging gets a `collector` project.
9. **age for backup encryption.** Architecture §17.3 asks that dumps be encrypted to a public key whose private key the owner keeps offline. `age` (X25519, the official release, checksum-pinned) does this with one small binary. The owner's offline key is an age identity.
10. **The reissued snapshot** keeps the original's names, finalizer and methodology, and records the original's finalization time. It shows the purged section as withheld. Its withheld instruments are the unit's own and those named in the correction.
11. **A held section** takes no evidence and cannot be submitted. Mappings are untouched.
12. **The banner** reads `GET /notices`, the corrections-and-alerts part of the task list, at most once a minute. The full `/tasks` would be too slow on every screen.
13. **The application serves the built SPA** when `ARGOS_SPA_DIR` is set (architecture §17.1). Every other route answers `index.html`; `/api/` never does.

## 6. Assumptions

- Production and staging clocks are synchronized (NTP). The gate compares staging's signing time with the restore marker.
- On RHEL, `rrsync` is available from the rsync package. `setup-host.sh` installs it to `/usr/local/bin`.
- The local backup volume and the ledger volume are separate file systems where the host allows it (Rule 1). `setup-host.sh` creates directories and does not partition.

## 7. Known Limitations

- **The restore drill on the DSU staging server** (AC-35.1 part at I-10: "a restore drill on staging by the development agent") is not done, because the server is not available to the agent (IA-03). The drill rehearses the same scripts on one machine. The staging deployment also waits for the TLS certificate and staging DNS (D-097).
- **Not yet in the repository: the `edge` (nginx) and `authentik` Compose projects, and Authentik's PostgreSQL backup.** The backup is **deferred to I-12 by the owner (D-137)**, with completion criteria: encrypted, written locally, pulled by staging after a successful ledger pull, and restored on staging alongside the application before go-live. The `edge` project is likewise I-12, with the release candidate.
- **Not verified on RHEL:** SELinux labels for `sshd` and `rrsync` reading the bind-mounted directories, and the firewalld zone. These are to be checked on staging.
- **A commit failure after the intent is written** leaves an intent without its hold. The next reconciliation or replay holds the section and completes it (roll forward, ADR-009). The user saw an error, but the correction still takes effect.
- **`/tasks` is slow on a large database:** about 14 s with 933 units in the development database. This predates I-10, and I-10 adds only small reads. Added to the I-12 load-test notes, with the earlier cost notes.
- **Development:** the end-to-end server's ledger (`deploy/dev/var/`) belongs with the development database. `make db-reset` does not delete it.
- **Firefox** end-to-end runs in CI only; it does not launch on this workstation.

## 8. Outstanding Questions and Actions for the Owner

- **REV-045** (`docs/reviews/REV-045-RESPONSE.md`): both findings are accepted. I10-001 is corrected. The owner decided D-137 for I10-002 (Authentik's backup at I-12).
- **REV-046** (`docs/reviews/REV-046-RESPONSE.md`): I10-001 is accepted and corrected. Identity matching is keyed by purge intent.
- **REV-047** (`docs/reviews/REV-047-RESPONSE.md`): I10-003 is accepted. **The owner keeps I-10 open until the restore drill on DSU staging is done (D-139).** The owner confirmed §5 items 1, 2 and 8 (D-138).

- ~~Confirm §5 items 1, 2 and 8~~ Confirmed (D-138).
- **The DSU staging server** (IA-03), with access for the development agent, the wildcard certificate and staging DNS (D-097). This is for the staging restore drill (AC-35.1 part) and the deployment rehearsal. **I-10 cannot be approved without it (D-139).**
- **The monthly retention count** for staging's copies, before go-live (unchanged).

## 9. Recommended Next Steps

1. **Owner:** provide the DSU staging server (D-139).
2. **Development agent:** run the staging restore drill and record its result and elapsed time here.
3. **Codex:** follow-up review of the staging evidence; then the owner's decision on I-10.
4. **Development agent:** I-11 when the owner provides test files; I-11 when the owner provides test files; I-12 with the `edge` and `authentik` projects and Authentik's backup.

## 10. End-to-End and CI Results

| Run | Commit | Backend | Frontend | End-to-end | Drill |
|---|---|---|---|---|---|
| 48114678350 | `e268586` | Passed | Passed | Failed: an empty saved-components table after the purge failed axe (scrollable region with no focusable content) | Failed: MySQL's keyring component does not create a missing keyring file on Linux |
| 48118264158 | `7e67c94` (instruments without evidence are not listed) | Passed | Passed | Passed | Failed: as above |
| 48120131440 | `d2e7a63` (an empty keyring file before the first start, also in `setup-host.sh`) | Passed | Passed | Passed | Failed: the restore push tried to set the inbox directory's times, which the restore account does not own |
| 48122673541 | `8b80efa` (`--omit-dir-times`) | **Passed** | **Passed** | **Passed** (Chromium and Firefox) | **Passed** |
| 48186725208 | `3664c26` (REV-045 corrections) | **Passed** | **Passed** | **Passed** | **Passed** |
| 52399994529 | `8355f81` (REV-046 correction) | Passed | Passed | Failed, also on a rerun: the I-9 findings journey on Firefox. Home's tasks and program-report sections arrived after the click on "All findings" and moved the link, so the click missed. A test timing defect, not a product change. | Passed |
| 52402346028 | `b205004` (the journey waits for Home's sections before the click) | **Passed** | **Passed** | **Passed** (Chromium and Firefox) | **Passed** |

Both drill failures were real defects that a Linux host would also have hit; macOS file sharing hid them. Both are corrected in the shipped files (`setup-host.sh`, `collector.py`), not only in the drill.
