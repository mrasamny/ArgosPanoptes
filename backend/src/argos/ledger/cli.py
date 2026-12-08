"""`argos-staging`: the collector on the staging server (architecture §9.1; D-100). It needs
no database and no key that can read anything: only staging's signing key and its SSH keys.

    argos-staging run                 pull the ledger every 15 minutes; dumps nightly after it
    argos-staging pull-ledger         one ledger pull, check and receipt
    argos-staging pull-dumps          one dump pull (refused unless the ledger pull succeeded)
    argos-staging status              the collector's last pulls, as JSON
    argos-staging new-signing-key DIR write staging's receipt key pair (private stays here)
    argos-staging restore-key DIR ADDRESS
                                      make the temporary restore key; print the line the
                                      operator installs on production (7-day expiry)
    argos-staging restore-push KEY TARGET DUMP...
                                      push the dumps, staging's ledger and a freshly signed
                                      head into production's restore inbox; then delete KEY

Environment: ARGOS_COLLECTOR_ROOT, ARGOS_STAGING_SIGNING_KEY, ARGOS_PRODUCTION_PULL
(user@host), ARGOS_PRODUCTION_RECEIPT (user@host), ARGOS_PULL_KEY, ARGOS_RECEIPT_KEY,
ARGOS_PRODUCTION_KNOWN_HOSTS, ARGOS_MONTHLY_KEEP (default 12), ARGOS_DUMP_PULL_HOUR (UTC,
default 3).
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.collector import Collector, SshTransport, push_restore

log = logging.getLogger("argos.staging")

LEDGER_EVERY = timedelta(minutes=15)
SSH_KEYGEN = "/usr/bin/ssh-keygen"
RESTORE_INBOX = "/srv/argos/restore-inbox"
RRSYNC = "/usr/bin/rrsync"


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default or "")
    if not value:
        raise SystemExit(f"{name} is not set")
    return value


def _collector() -> Collector:
    transport = SshTransport(
        host=_env("ARGOS_PRODUCTION_PULL"),
        receipt_host=_env("ARGOS_PRODUCTION_RECEIPT"),
        pull_key=Path(_env("ARGOS_PULL_KEY")),
        receipt_key=Path(_env("ARGOS_RECEIPT_KEY")),
        known_hosts=Path(_env("ARGOS_PRODUCTION_KNOWN_HOSTS")),
    )
    key = st.load_private(Path(_env("ARGOS_STAGING_SIGNING_KEY")).read_bytes())
    return Collector(
        Path(_env("ARGOS_COLLECTOR_ROOT")),
        key,
        transport,
        monthly_keep=int(os.environ.get("ARGOS_MONTHLY_KEEP", "12")),
    )


def _run(collector: Collector) -> None:
    hour = int(os.environ.get("ARGOS_DUMP_PULL_HOUR", "3"))
    pulled_on = None
    while True:
        try:
            collector.pull_ledger()
            today = datetime.now(UTC).date()
            if datetime.now(UTC).hour >= hour and pulled_on != today:
                # Nightly, and only straight after a ledger pull that succeeded (Rule 2).
                collector.pull_dumps()
                pulled_on = today
        except (rec.LedgerError, OSError, subprocess.SubprocessError) as err:
            log.error("staging pull failed; no receipt and no backups this round: %s", err)
        time.sleep(LEDGER_EVERY.total_seconds())


def _restore_key(directory: Path, address: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    key = directory / "argos-restore-temp"
    subprocess.run(  # noqa: S603
        [SSH_KEYGEN, "-q", "-t", "ed25519", "-N", "", "-C", "argos-restore-temp", "-f", str(key)],
        check=True,
    )
    expiry = (datetime.now(UTC) + timedelta(days=7)).strftime("%Y%m%d%H%M")
    public = (directory / "argos-restore-temp.pub").read_text().strip()
    sys.stdout.write(
        "Install this line in the restore account's authorized_keys on production:\n\n"
        f'restrict,from="{address}",expiry-time="{expiry}Z",'
        f'command="{RRSYNC} -wo {RESTORE_INBOX}" {public}\n'
    )


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    command = args[0] if args else "help"
    logging.basicConfig(level=logging.INFO)
    if command == "new-signing-key" and len(args) == 2:
        directory = Path(args[1])
        directory.mkdir(parents=True, exist_ok=True)
        private, public = st.generate_key()
        (directory / "staging-receipt.key").write_bytes(private)
        os.chmod(directory / "staging-receipt.key", 0o600)
        (directory / "staging-receipt.pub").write_bytes(public)
        sys.stdout.write(f"wrote {directory}/staging-receipt.key and .pub\n")
        return 0
    if command == "restore-key" and len(args) == 3:
        _restore_key(Path(args[1]), args[2])
        return 0
    if command not in {"run", "pull-ledger", "pull-dumps", "status", "restore-push"}:
        sys.stdout.write(__doc__ or "")
        return 0 if command == "help" else 2
    collector = _collector()
    if command == "status":
        sys.stdout.write(json.dumps(collector.status(), indent=2, sort_keys=True) + "\n")
        return 0
    if command == "pull-ledger":
        statement = collector.pull_ledger()
        sys.stdout.write(f"receipt for record {statement.seq if statement else 0}\n")
        return 0
    if command == "pull-dumps":
        sys.stdout.write("\n".join(collector.pull_dumps()) + "\n")
        return 0
    if command == "restore-push" and len(args) >= 4:
        key, target, dumps = Path(args[1]), args[2], [Path(p) for p in args[3:]]
        try:
            push_restore(collector, dumps, target, key, Path(_env("ARGOS_PRODUCTION_KNOWN_HOSTS")))
        finally:
            key.unlink(missing_ok=True)
            Path(f"{key}.pub").unlink(missing_ok=True)
        sys.stdout.write("pushed; the temporary key was deleted here\n")
        return 0
    if command == "run":
        _run(collector)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
