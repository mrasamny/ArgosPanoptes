"""The staging collector (architecture §9.1; D-100): staging pulls production's purge ledger
about every 15 minutes and its encrypted dumps nightly, checks the ledger **without any key**,
keeps everything append-only, and returns signed receipts. It never decrypts anything, and
production holds no credential for staging.

On every ledger pull staging checks (and otherwise issues no receipt, pulls no backups that
night, and records the failure for the operator):

1. the sequence numbers are contiguous from 1;
2. each record's `prev_hash` is the SHA-256 of the previous record file;
3. `head` names the highest record and its hash;
4. every record staging already holds is byte-identical to production's copy. A changed or
   removed record is refused.

The network is behind `Transport` so the checks are tested without hosts; `SshTransport` is
the real one (forced commands on production, architecture §9.1 "Staging's access").
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.store import Location, read_head, read_records, write_atomic

SSH = "/usr/bin/ssh"
RSYNC = "/usr/bin/rsync"
DUMP_SUFFIX = ".age"
NIGHTLY_KEEP = 14
STATUS = "collector.json"
LEDGER_PULL_VALID = timedelta(minutes=30)
"""Dumps are pulled only if a ledger pull succeeded this recently, with no failure since."""


class Transport(Protocol):
    def fetch_ledger(self, dest: Path) -> None:
        """Copy production's ledger directory (records and head) into an empty `dest`."""

    def fetch_dumps(self, dest: Path) -> None:
        """Copy production's dump files into `dest`, which may already hold some."""

    def send_receipt(self, raw: bytes) -> None:
        """Deliver a signed receipt to production's receipt inbox."""


@dataclass
class Collector:
    root: Path
    """Staging's store: `ledger/` (append-only copy), `dumps/`, `status`."""
    key: Ed25519PrivateKey
    transport: Transport
    monthly_keep: int = 12
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)

    @property
    def ledger(self) -> Location:
        return Location(self.root / "ledger")

    @property
    def dumps(self) -> Path:
        return self.root / "dumps"

    # --- Status ---------------------------------------------------------------------------

    def status(self) -> dict[str, str | None]:
        try:
            found: dict[str, str | None] = json.loads((self.root / STATUS).read_text())
            return found
        except FileNotFoundError:
            return {}

    def _record(self, **values: str | None) -> None:
        current = {**self.status(), **values}
        self.root.mkdir(parents=True, exist_ok=True)
        write_atomic(self.root / STATUS, json.dumps(current, sort_keys=True).encode() + b"\n")

    def _now(self) -> str:
        return self.clock().strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    # --- The ledger pull ---------------------------------------------------------------------

    def check(self, incoming: Path) -> tuple[dict[int, rec.Record], rec.Head | None]:
        """The four checks, on files only."""
        records = read_records(incoming)
        head = read_head(incoming)
        rec.verify_chain(records, head)
        held = self.ledger.records()
        for seq, mine in held.items():
            theirs = records.get(seq)
            if theirs is None or theirs.raw != mine.raw:
                raise rec.ChainError(
                    f"record {seq}, which staging already holds, was changed or removed on"
                    " production"
                )
        return records, head

    def pull_ledger(self) -> st.Statement:
        """Pull, check, store, and return the signed receipt sent to production. An empty
        ledger gets a receipt for record 0, which covers nothing but tells production the
        pull works. Raises on any failure, after recording it; no receipt is sent."""
        self.ledger.path.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.TemporaryDirectory(dir=self.root, prefix=".incoming-") as tmp:
                incoming = Path(tmp)
                self.transport.fetch_ledger(incoming)
                records, found = self.check(incoming)
                for seq in sorted(records):
                    if not self.ledger.holds(records[seq]):
                        self.ledger.put(records[seq])
                if found is not None:
                    self.ledger.set_head(found)
            head = found or rec.Head(0, rec.ZERO_HASH)
            statement = st.Statement(
                "receipt", head.seq, head.sha256, self.clock(), self.latest_dump()
            )
            self.transport.send_receipt(st.sign(statement, self.key))
        except (rec.LedgerError, OSError, subprocess.CalledProcessError) as err:
            self._record(ledger_pull_error=f"{self._now()} {err}")
            raise
        self._record(ledger_pull_ok=self._now(), ledger_pull_error=None, receipt_seq=str(head.seq))
        return statement

    # --- Dumps (nightly, after a good ledger pull; Rule 2) ------------------------------------

    def may_pull_dumps(self) -> bool:
        status = self.status()
        ok, error = status.get("ledger_pull_ok"), status.get("ledger_pull_error")
        if not ok:
            return False
        when = datetime.strptime(ok, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=UTC)
        if error and error.split(" ", 1)[0] > ok:
            return False
        return self.clock() - when <= LEDGER_PULL_VALID

    def pull_dumps(self) -> list[str]:
        """The new dump files. Refused unless this session's ledger pull succeeded (no
        backup is ever held off the host without the ledger, architecture §9.1 Rule 2)."""
        if not self.may_pull_dumps():
            self._record(dump_pull_error=f"{self._now()} skipped: the ledger pull did not succeed")
            raise rec.LedgerError("the ledger pull did not succeed, so no backup is pulled")
        self.dumps.mkdir(parents=True, exist_ok=True)
        before = {p.name for p in self.dumps.iterdir()}
        self.transport.fetch_dumps(self.dumps)
        new = sorted(p.name for p in self.dumps.iterdir() if p.name not in before)
        self.retain()
        self._record(dump_pull_ok=self._now(), dump_pull_error=None)
        return new

    def latest_dump(self) -> str | None:
        if not self.dumps.is_dir():
            return None
        names = sorted(p.name for p in self.dumps.iterdir() if p.name.endswith(DUMP_SUFFIX))
        return names[-1] if names else None

    def retain(self) -> list[str]:
        """Keep the 14 newest dumps, plus the first dump of each of the last `monthly_keep`
        months. Dump names start with the UTC time they were taken (`backup.sh`), so name
        order is time order. Returns the names removed."""
        names = sorted(p.name for p in self.dumps.iterdir() if p.name.endswith(DUMP_SUFFIX))
        keep = set(names[-NIGHTLY_KEEP:])
        months: dict[str, str] = {}
        for name in names:
            month = _month(name)
            if month is not None and month not in months:
                months[month] = name
        for month in sorted(months)[-self.monthly_keep :]:
            keep.add(months[month])
        removed = [n for n in names if n not in keep]
        for name in removed:
            (self.dumps / name).unlink()
        return removed

    # --- Restore (architecture §9.1, "Restore after production is lost") --------------------

    def restore_head(self) -> bytes:
        """A head signed now, over the ledger staging holds, for a restore."""
        records = self.ledger.records()
        head = read_head(self.ledger.path)
        rec.verify_chain(records, head)
        if head is None:
            head = rec.Head(0, rec.ZERO_HASH)
        return st.sign(st.Statement("restore_head", head.seq, head.sha256, self.clock()), self.key)


def _month(name: str) -> str | None:
    """`argos-20261208T020000Z.sql.age` → `2026-12`."""
    stem = name.split("-", 1)[-1]
    if len(stem) >= 6 and stem[:6].isdigit():
        return f"{stem[:4]}-{stem[4:6]}"
    return None


@dataclass(frozen=True)
class SshTransport:
    """rsync and ssh with pinned host keys and dedicated keys (architecture §9.1)."""

    host: str
    """`user@production-host` of the pull account."""
    receipt_host: str
    """`user@production-host` of the receipt account."""
    pull_key: Path
    receipt_key: Path
    known_hosts: Path

    def _ssh(self, key: Path) -> list[str]:
        return [
            SSH,
            "-T",
            "-i",
            str(key),
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            f"UserKnownHostsFile={self.known_hosts}",
        ]

    def _rsync(self, source: str, dest: Path, *extra: str) -> None:
        shell = " ".join(self._ssh(self.pull_key))
        subprocess.run(  # noqa: S603
            [
                RSYNC,
                "-rt",
                "--safe-links",
                *extra,
                "-e",
                shell,
                f"{self.host}:{source}",
                f"{dest}/",
            ],
            check=True,
            timeout=600,
        )

    def fetch_ledger(self, dest: Path) -> None:
        self._rsync("ledger/", dest, "--exclude=.*")

    def fetch_dumps(self, dest: Path) -> None:
        self._rsync("dumps/", dest, "--ignore-existing", "--exclude=.*")

    def send_receipt(self, raw: bytes) -> None:
        subprocess.run(  # noqa: S603
            [*self._ssh(self.receipt_key), self.receipt_host],
            input=raw,
            check=True,
            timeout=120,
        )


def push_restore(
    collector: Collector,
    dumps: list[Path],
    target: str,
    key: Path,
    known_hosts: Path,
) -> None:
    """Push the chosen dumps, staging's whole ledger and a freshly signed head into
    production's restore inbox with the temporary write-only key (`rrsync -wo`)."""
    ssh = " ".join(
        [
            SSH,
            "-i",
            str(key),
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            f"UserKnownHostsFile={known_hosts}",
        ]
    )
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp)
        (bundle / "dumps").mkdir()
        for dump in dumps:
            shutil.copy2(dump, bundle / "dumps" / dump.name)
        shutil.copytree(
            collector.ledger.path, bundle / "ledger", ignore=shutil.ignore_patterns(".*")
        )
        (bundle / "ledger" / "head").unlink(missing_ok=True)
        # Signed last, so it covers everything pushed with it.
        (bundle / "restore-head").write_bytes(collector.restore_head())
        os.chmod(bundle, 0o700)
        subprocess.run(  # noqa: S603
            # --omit-dir-times: the inbox belongs to root; the restore account only writes
            # into it.
            [RSYNC, "-rt", "--omit-dir-times", "-e", ssh, f"{bundle}/", f"{target}:"],
            check=True,
            timeout=3600,
        )
