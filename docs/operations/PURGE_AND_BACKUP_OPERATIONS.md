# Purge Protocol, Backups and Restore — Operations Reference (I-10)

| Field | Value |
|---|---|
| Status | Technical reference for I-10; input to the operator guide (I-12, AC-35.4) |
| Date | 2026-12-08 |
| Author | Claude Code (development agent) |
| Sources | Architecture §9.1, §17; database design §7.2, §12; UI design §6.9, §7.5, §10.8; ADR-009, ADR-012; D-099, D-100 |

This document says how the I-10 software is configured and operated. It is not the operator guide: that guide (I-12) will walk an operator through these steps on DSU's servers. Every command here was exercised by the operations drill (`deploy/drill/run-drill.sh`) with synthetic data and synthetic keys.

## 1. What Runs Where

| Server | Compose project | Containers | Role in the protocol |
|---|---|---|---|
| Production | `assessment` (`deploy/production/compose.yaml`) | `mysql`, `migrate`, `app`, `ops`, `backup` | `app` writes the `intent` and holds the section (step 1), and replays the ledger at startup (the restore gate). `ops` takes staging's receipts and completes corrections (steps 2 – 4) each minute. `backup` writes the nightly encrypted dump. |
| Production host | — | sshd with three restricted accounts (`deploy/production/host/`) | Staging reads the ledger and dumps (`argos-pull`), delivers receipts (`argos-receipt`) and, during a restore only, writes to the restore inbox (`argos-restore`). |
| Staging | `assessment` (same file, `ARGOS_ENV=staging`, local-only) and `collector` (`deploy/staging/compose.yaml`) | the same five, plus `collector` | `collector` pulls production's ledger every 15 minutes and its dumps nightly, checks the chain without any key, keeps both append-only, and signs receipts. Staging's own application holds synthetic data only. |

## 2. Configuration

### 2.1 Application and `ops` (environment file, `/etc/argos/argos.env`)

| Variable | Meaning |
|---|---|
| `ARGOS_ENV` | `production` or `staging`. Both require the ledger settings below; the application refuses to start without them. |
| `ARGOS_BACKUP_MODE` | `pull` (staging pulls and returns signed receipts) or `local_only` (D-100). Local-only mode is **refused once any receipt has been accepted** (§6.3). |
| `ARGOS_LEDGER_DIR` | The ledger volume (container path `/srv/argos/ledger`). |
| `ARGOS_LEDGER_MIRROR_DIR` | The mirror on the local backup volume (`/srv/argos/mirror`). Must differ from the ledger volume. |
| `ARGOS_LEDGER_KEY_FILE` (or `ARGOS_LEDGER_KEY`) | The 32-byte ledger key as 64 hex digits (`argos-ops new-ledger-key`). Also in the owner's offline recovery kit. |
| `ARGOS_STATE_DIR` | Accepted receipts, the restore marker, the last startup's replay. |
| `ARGOS_STAGING_PUBLIC_KEY_FILE` | Staging's Ed25519 receipt key (public). Required in pull mode. |
| `ARGOS_RECEIPT_INBOX` | Where the host's forced command drops receipts for `ops`. |
| `ARGOS_RESTORE_INBOX` | Where staging pushes a restore (read by the startup replay). |
| `ARGOS_BACKUP_DIR` | The dump directory, read-only, for system status. |
| `ARGOS_BACKUP_RECIPIENT` | The owner's **age** public key (`age1…`). Dumps are encrypted to it; the private identity stays offline. |
| `ARGOS_IMAGE`, `ARGOS_BACKUP_IMAGE` | The image tags (built multi-architecture from `deploy/images/`). |

The Compose file maps these to the container paths. Database passwords, the session, throttle and field keys are as before (architecture §17.4).

### 2.2 Host directories (`deploy/production/host/setup-host.sh`)

Under `/srv/argos`, group `argos` (gid 10001; the containers run in it, never as root):

| Directory | Contents | Notes |
|---|---|---|
| `ledger/` | Ledger records and `head` | Its own file system where possible (Rule 1) |
| `backup/mirror/` | The ledger mirror | On the local backup volume |
| `backup/dumps/` | Encrypted nightly dumps | On the local backup volume; 14 kept |
| `state/` | Receipts accepted, restore marker, `startup.json` | |
| `receipts/` | The receipt inbox | Written by `argos-receive-receipt` |
| `restore-inbox/` | A restore's dumps, ledger and signed head | Written only with the temporary key |
| `pull/ledger`, `pull/dumps` | Read-only bind mounts of `ledger/` and `backup/dumps/` | The only tree `argos-pull` can read (`rrsync -ro /srv/argos/pull`) |
| `mysql/`, `keyring/` | MySQL data and its keyring component file | Encryption at rest (ADR-012) |

### 2.3 Staging's access to production (`deploy/production/host/authorized_keys.example`)

| Account | Forced command | Accepted from |
|---|---|---|
| `argos-pull` | `rrsync -ro /srv/argos/pull` | Staging's address (`from=` and a firewalld zone) |
| `argos-receipt` | `argos-receive-receipt` (one receipt on standard input, at most 4 KiB) | Staging's address |
| `argos-restore` | Empty in normal operation. During a restore: `rrsync -wo /srv/argos/restore-inbox`, with `expiry-time` 7 days | Staging's address |

`restrict` disables forwarding, terminals and agents. Staging pins production's host key (`known_hosts`). Production holds no credential for staging.

### 2.4 The collector on staging (`/etc/argos/collector.env`)

`ARGOS_IMAGE`, `ARGOS_PRODUCTION_HOST`, the store (`/srv/argos-collector`), the keys directory (`staging-receipt.key` from `argos-staging new-signing-key`, the `pull` and `receipt` SSH keys, `known_hosts`), `ARGOS_MONTHLY_KEEP` (to be set before go-live; default 12) and `ARGOS_DUMP_PULL_HOUR` (UTC; default 3, after production's dump at 2).

## 3. Normal Operation

- **A correction below 5 students** (UI design §6.9): the section is held at once. In local-only mode it is recorded at once. In pull mode it is recorded when the next receipt covers it, normally within 15 minutes.
- **`ops`** reads the receipt inbox every minute. It accepts a receipt only if staging's signature verifies, the record it names is in this ledger with that hash, and it is newer than the receipt held. A refused receipt is shown on the system status page for a day.
- **Staging** pulls the ledger every 15 minutes and, once a night, the new dumps, but only straight after a ledger pull that succeeded. An empty ledger still gets a receipt (for record 0), so a working pull is visible before any correction.
- **Alerts** (Administrators' Home "Attention", the banner and `/admin/system`): no receipt for an hour; a refused receipt; a mirror that differs from the ledger volume; a correction not recorded after an hour, or at once when its local write failed; no local backup for 26 hours; users not admitted at the last startup.
- **`argos-ops status`** prints the same status as JSON on the host: `docker compose -p assessment … exec ops argos-ops status`.

## 4. Startup and the Restore Gate

Each start of `app` replays the ledger **once, before gunicorn forks its workers** (`--preload`), under a lock in the state directory, and admits users only if:

1. the records of the ledger volume and the mirror (and, after a restore in pull mode, staging's delivery) combine without conflict;
2. they are contiguous from 1, each `prev_hash` matches, every payload authenticates with the ledger key, and the highest record matches the authoritative head (after a restore in pull mode: staging's head **signed after the restore marker**);
3. every purge the database records as applied is in the ledger with its sequence number;
4. local-only mode is not configured after staging has held copies.

Otherwise every request except `/api/v1/health` answers 503, and `health` reports `users_admitted: false`. The reason is in `state/startup.json` and the application log. Unapplied intents are then completed: at a normal restart in pull mode only those staging's receipt covers; after a restore, all of them.

## 5. Restore

### 5.1 After production is lost (pull mode), in order

1. Rebuild production: Docker, `setup-host.sh`, the Compose files, `/etc/argos/argos.env`, and from the offline recovery kit the ledger key, the field keys and staging's public key.
2. **Production:** `deploy/production/restore/argos-restore begin`. It sets the restore marker. From now on users are admitted only after staging's delivery.
3. **Staging:** `argos-staging restore-key DIR STAGING_ADDRESS`. It prints one `authorized_keys` line: write-only to the inbox, from staging's address, expiring in 7 days. Install it for `argos-restore` on production.
4. **Staging:** `argos-staging restore-push DIR/argos-restore-temp argos-restore@PRODUCTION DUMP`. It pushes the dump, staging's whole ledger and a head signed now, then deletes the temporary private key.
5. **Production:** `argos-restore load /srv/argos/restore-inbox/dumps/DUMP OWNER_IDENTITY`. The owner's age identity is supplied for this step only; the plaintext exists only in the pipe into MySQL. It then re-applies the application account's grants (`python -m migrations.regrant`) and any newer migrations.
6. **Production:** `argos-restore finish`. It starts the stack, waits for users to be admitted (replay first), then removes the temporary key and empties the inbox. If the gate stays closed it removes nothing and prints the reason.
7. Reinstall staging's normal pull and receipt keys if they were replaced; pulls resume.

### 5.2 After a local failure, without host loss

Use a local dump from `backup/dumps/`. In pull mode, steps 2 – 4 above still apply, because the gate needs a head signed by staging after the marker. In local-only mode, skip steps 3 and 4: the ledger volume or, if it is lost, the mirror must pass the check.

### 5.3 Timing

The drill's restore after a simulated host loss took under a minute on a laptop (RTO: 1 week). The restore drill on the DSU staging server (AC-35.1) is still to be done when that server is available.

## 6. Rules the Software Enforces

1. **No backup copied off the host by hand** (Rule 2). The collector pulls dumps only after a ledger pull that succeeded; no tool here copies a dump anywhere else.
2. **A manually supplied ledger cannot open the system.** Only a head signed by staging after the restore marker, or the local copies in local-only mode, is accepted.
3. **Local-only mode is one-way.** Once a receipt has been accepted (`state/pull-seen`), configuring local-only mode keeps users out: a backup held on staging could lack a later intent. If staging is permanently lost with all its copies, removing `state/pull-seen` is a deliberate decision for the owner, to be recorded in the decision log.
4. **Fail closed.** A missing or altered record, a payload that does not authenticate, a ledger older than the database, or a stale signed head keeps users out.

## 7. Development and the Drill

- **Development:** `make dev-env` adds `ARGOS_LEDGER_KEY`. The end-to-end server keeps its ledger in `deploy/dev/var/` (local-only mode). That ledger belongs with the development database: after `make db-reset`, delete `deploy/dev/var` too, or the gate will find a ledger newer than the database (harmless) or, if only the ledger is deleted, older (users kept out).
- **Drill:** `make drill` builds the images and rehearses the whole protocol on one machine. It also runs in CI.
