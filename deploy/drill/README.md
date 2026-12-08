# Operations drill (I-10)

`run-drill.sh` rehearses the purge protocol's operations on one machine with Docker, using
synthetic data and synthetic keys only:

- the real `assessment` Compose project (`deploy/production/compose.yaml`) with encryption at
  rest, the `ops` loop and the `backup` container;
- a container standing in for the production host's SSH side, with the three restricted
  accounts and forced commands of `deploy/production/host/`;
- the staging collector (`argos-staging`) over real SSH from a fixed address;
- the production restore script (`deploy/production/restore/argos-restore`) after a simulated
  loss of the whole host.

It checks the architecture §9.1 items that need hosts: staging's narrow access, no backups
after a failed ledger pull, signed receipts, a forged receipt, the temporary write-only
restore key and its expiry, a restore from a pre-correction backup with replay before users
are admitted (AC-16.7, AC-35.2), and the AC-13.12 / AC-15.1 searches against backups made by
the backup container. Everything it writes is under `deploy/drill/var/` (ignored by git) and
removed at the start of the next run.

It is not the restore drill on the DSU staging server (AC-35.1), which needs that server.
