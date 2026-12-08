"""Ledger directories: the ledger volume and its mirror on the backup volume (architecture §9.1,
Rule 1; REV-018 ARCH-004-04).

- **Records are never overwritten.** Each is created exclusively, fsynced, its directory
  fsynced, then read back and compared.
- **`head` is the only file replaced**, atomically (temporary file, fsync, rename, fsync).
- **Both locations are written synchronously.** A correction counts as stored locally only
  when its record is verified in both (`Stored.both`).
- **Writers serialize** on an exclusive `flock` of the primary location's lock file, which
  holds across the application's workers and the ops container on one host.
- **Repair** copies a record present in one location and missing from the other, and moves a
  lagging `head` forward over records that chain correctly (a crash between a record and its
  head). It never changes or removes a record.
"""

from __future__ import annotations

import fcntl
import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from argos.ledger import records as rec
from argos.ledger.records import ChainError, Head, LedgerError, Record, RecordType

LOCK = ".lock"
HEAD = "head"


class WriteError(LedgerError):
    """A record or head could not be written and verified in a location."""


def _fsync_dir(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_exclusive(path: Path, raw: bytes) -> None:
    """Create a file that must not exist, fsync it and its directory, and read it back."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)
    try:
        view = memoryview(raw)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.fsync(fd)
    finally:
        os.close(fd)
    _fsync_dir(path.parent)
    if path.read_bytes() != raw:
        raise WriteError(f"{path}: the record read back differs from the one written")


def write_atomic(path: Path, raw: bytes) -> None:
    """Replace a file atomically (head, statements), fsynced, and read it back."""
    tmp = path.with_name(f".{path.name}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o640)
    try:
        os.write(fd, raw)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    _fsync_dir(path.parent)
    if path.read_bytes() != raw:
        raise WriteError(f"{path}: the file read back differs from the one written")


def read_records(directory: Path) -> dict[int, Record]:
    """Every record file in a directory, parsed without the key. A file that looks like a
    record but does not parse, or two files with one sequence number, is a ChainError."""
    out: dict[int, Record] = {}
    if not directory.is_dir():
        return out
    for entry in sorted(os.listdir(directory)):
        if not entry.endswith(".rec"):
            continue
        if not rec.is_record_name(entry):
            raise ChainError(f"{directory}: unexpected file {entry}")
        record = rec.parse((directory / entry).read_bytes(), entry)
        if record.seq in out:
            raise ChainError(f"{directory}: two records have sequence number {record.seq}")
        out[record.seq] = record
    return out


def read_head(directory: Path) -> Head | None:
    path = directory / HEAD
    if not path.exists():
        return None
    return rec.parse_head(path.read_bytes())


@dataclass(frozen=True)
class Location:
    """One directory holding ledger records and a head."""

    path: Path

    def records(self) -> dict[int, Record]:
        return read_records(self.path)

    def head(self) -> Head | None:
        return read_head(self.path)

    def holds(self, record: Record) -> bool:
        path = self.path / record.name
        try:
            return path.read_bytes() == record.raw
        except OSError:
            return False

    def put(self, record: Record) -> None:
        path = self.path / record.name
        try:
            write_exclusive(path, record.raw)
        except FileExistsError:
            if path.read_bytes() != record.raw:
                raise ChainError(f"{path}: a different record has this name") from None

    def set_head(self, head: Head) -> None:
        current = self.head()
        if current is not None and current.seq > head.seq:
            raise ChainError(f"{self.path}: head would move back from {current.seq}")
        write_atomic(self.path / HEAD, head.encode())


@dataclass(frozen=True)
class Stored:
    """Where a record is verified: in the primary location, and in the mirror."""

    record: Record
    primary: bool
    mirror: bool

    @property
    def both(self) -> bool:
        return self.primary and self.mirror


class Ledger:
    """The ledger volume (`primary`) and the mirror on the backup volume."""

    def __init__(self, primary: Path, mirror: Path, key: bytes) -> None:
        self.primary = Location(primary)
        self.mirror = Location(mirror)
        self.key = rec.check_key(key)

    @contextmanager
    def locked(self) -> Iterator[None]:
        self.primary.path.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.primary.path / LOCK, os.O_RDWR | os.O_CREAT, 0o640)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def _readable(self, location: Location) -> dict[int, Record]:
        try:
            return location.records()
        except OSError:
            return {}

    def assembled(self) -> dict[int, Record]:
        """The union of both locations; a conflict is a ChainError."""
        return rec.assemble(self._readable(self.primary), self._readable(self.mirror))

    def authoritative_head(self) -> Head | None:
        """The more advanced of the two local heads."""
        heads = []
        for location in (self.primary, self.mirror):
            try:
                found = location.head()
            except OSError:
                found = None
            if found is not None:
                heads.append(found)
        return max(heads, key=lambda h: h.seq) if heads else None

    def repair(self) -> dict[int, Record]:
        """Under the lock: copy missing records each way, move a lagging head forward, and
        return the verified chain. A location that cannot be written is left as it is (the
        caller sees it in `stored`)."""
        records = self.assembled()
        head = self.authoritative_head()
        top = Head.of(records)
        if top is not None and (head is None or head.seq < top.seq):
            # Records beyond the head must still chain from 1; verify_chain below checks
            # them against the advanced head.
            head = top
        rec.verify_chain(records, head)
        for location in (self.primary, self.mirror):
            try:
                location.path.mkdir(parents=True, exist_ok=True)
                for seq in sorted(records):
                    if not location.holds(records[seq]):
                        location.put(records[seq])
                if head is not None and location.head() != head:
                    location.set_head(head)
            except OSError:
                continue
        return records

    def stored(self, record: Record) -> Stored:
        return Stored(record, self.primary.holds(record), self.mirror.holds(record))

    def find(self, purge_id: str, type_: RecordType) -> Record | None:
        for record in self.assembled().values():
            if record.envelope.purge_id == purge_id and record.envelope.type == type_:
                return record
        return None

    def append(self, type_: RecordType, purge_id: str, payload: dict[str, Any]) -> Stored:
        """Write a record to the ledger volume and the mirror, synchronously. Idempotent: a
        record of this type for this purge already in the ledger is returned (and repaired
        into any location missing it). Raises WriteError if the ledger volume cannot be
        written; a mirror failure is reported in the result, not raised."""
        with self.locked():
            records = self.repair()
            for record in records.values():
                if record.envelope.purge_id == purge_id and record.envelope.type == type_:
                    return self.stored(record)
            top = Head.of(records)
            envelope = rec.Envelope(
                seq=(top.seq + 1) if top else 1,
                type=type_,
                purge_id=purge_id,
                prev_hash=top.sha256 if top else rec.ZERO_HASH,
            )
            record = rec.parse(rec.encode(envelope, {**payload, "purge_id": purge_id}, self.key))
            head = Head(record.seq, record.sha256)
            try:
                self.primary.put(record)
                self.primary.set_head(head)
            except OSError as err:
                raise WriteError(f"the ledger volume could not be written: {err}") from err
            try:
                self.mirror.path.mkdir(parents=True, exist_ok=True)
                self.mirror.put(record)
                self.mirror.set_head(head)
            except (OSError, WriteError):
                # Reported through `stored`: the correction waits, unacknowledged, until a
                # later repair copies the record (UI design §7.5, awaiting_local_write).
                pass
            return self.stored(record)

    def payloads(self) -> dict[int, dict[str, Any]]:
        """Every payload, authenticated (production at startup; the restore)."""
        return rec.decrypt_all(self.assembled(), self.key)
