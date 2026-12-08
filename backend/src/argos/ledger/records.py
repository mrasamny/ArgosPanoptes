"""Ledger record files: a plaintext envelope around an encrypted payload (architecture §9.1).

A record file is two lines of ASCII:

1. the **envelope**, canonical JSON: format version, sequence number, record type, purge ID
   and `prev_hash`, the SHA-256 of the entire previous record file (64 zeros for the first);
2. the **payload**, base64 of a 12-byte nonce followed by the AES-256-GCM ciphertext of the
   payload's canonical JSON, with the envelope line as associated data.

The file is named `<sequence>-<purge-id>-<type>.rec` (the sequence zero-padded to 10 digits),
and the name must agree with the envelope. The envelope holds nothing beyond the name: no
course, section, program or person. `head` names the highest sequence number and the SHA-256
of that record file.

Everything here except `encode` and `decrypt` works without the key, so staging can check a
chain it cannot read.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
from dataclasses import dataclass
from typing import Any, Literal

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FORMAT = 1
TYPES = ("intent", "committed")
RecordType = Literal["intent", "committed"]
ZERO_HASH = "0" * 64
MAX_RECORD_BYTES = 64 * 1024

_NAME = re.compile(r"^(\d{10})-([0-9a-f]{32})-(intent|committed)\.rec$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class LedgerError(Exception):
    """The ledger cannot be used as it stands."""


class ChainError(LedgerError):
    """The set of records is incomplete, altered or inconsistent (fail closed)."""


class PayloadError(LedgerError):
    """A payload does not decrypt and authenticate against its envelope."""


def canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Envelope:
    seq: int
    type: RecordType
    purge_id: str
    prev_hash: str

    def line(self) -> bytes:
        return canonical(
            {
                "format": FORMAT,
                "prev_hash": self.prev_hash,
                "purge_id": self.purge_id,
                "seq": self.seq,
                "type": self.type,
            }
        )

    @property
    def name(self) -> str:
        return f"{self.seq:010d}-{self.purge_id}-{self.type}.rec"


@dataclass(frozen=True)
class Record:
    envelope: Envelope
    raw: bytes

    @property
    def seq(self) -> int:
        return self.envelope.seq

    @property
    def name(self) -> str:
        return self.envelope.name

    @property
    def sha256(self) -> str:
        return sha256_hex(self.raw)


@dataclass(frozen=True)
class Head:
    seq: int
    sha256: str

    def encode(self) -> bytes:
        return canonical({"format": FORMAT, "seq": self.seq, "sha256": self.sha256}) + b"\n"

    @classmethod
    def of(cls, records: dict[int, Record]) -> Head | None:
        if not records:
            return None
        top = max(records)
        return cls(top, records[top].sha256)


def check_key(key: bytes) -> bytes:
    if len(key) != 32:
        raise LedgerError("the ledger key must be 32 bytes (AES-256)")
    return key


def encode(envelope: Envelope, payload: dict[str, Any], key: bytes) -> bytes:
    """The record file for an envelope and its payload, encrypted with the ledger key."""
    aad = envelope.line()
    nonce = os.urandom(12)
    sealed = AESGCM(check_key(key)).encrypt(nonce, canonical(payload), aad)
    raw = aad + b"\n" + base64.b64encode(nonce + sealed) + b"\n"
    if len(raw) > MAX_RECORD_BYTES:
        raise LedgerError("a ledger record is too large")
    return raw


def parse(raw: bytes, name: str | None = None) -> Record:
    """Parse a record without the key: the envelope must be canonical and agree with the file
    name, and the payload must be well-formed base64."""
    if len(raw) > MAX_RECORD_BYTES:
        raise ChainError(f"{name}: the record is too large")
    lines = raw.split(b"\n")
    if len(lines) != 3 or lines[2] != b"":
        raise ChainError(f"{name}: not a ledger record")
    try:
        fields = json.loads(lines[0])
    except ValueError as err:
        raise ChainError(f"{name}: the envelope is not JSON") from err
    if not isinstance(fields, dict) or set(fields) != {
        "format",
        "prev_hash",
        "purge_id",
        "seq",
        "type",
    }:
        raise ChainError(f"{name}: the envelope has unexpected fields")
    if fields["format"] != FORMAT or fields["type"] not in TYPES:
        raise ChainError(f"{name}: unknown format or record type")
    seq = fields["seq"]
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1:
        raise ChainError(f"{name}: invalid sequence number")
    if not isinstance(fields["purge_id"], str) or not re.fullmatch(
        r"[0-9a-f]{32}", fields["purge_id"]
    ):
        raise ChainError(f"{name}: invalid purge ID")
    if not isinstance(fields["prev_hash"], str) or not _HEX64.fullmatch(fields["prev_hash"]):
        raise ChainError(f"{name}: invalid prev_hash")
    envelope = Envelope(seq, fields["type"], fields["purge_id"], fields["prev_hash"])
    if envelope.line() != lines[0]:
        raise ChainError(f"{name}: the envelope is not in canonical form")
    if name is not None and name != envelope.name:
        raise ChainError(f"{name}: the file name does not match the envelope")
    try:
        body = base64.b64decode(lines[1], validate=True)
    except (binascii.Error, ValueError) as err:
        raise ChainError(f"{name}: the payload is not base64") from err
    if len(body) < 12 + 16:
        raise ChainError(f"{name}: the payload is too short")
    return Record(envelope, raw)


def decrypt(record: Record, key: bytes) -> dict[str, Any]:
    """The payload, authenticated against its envelope; PayloadError otherwise."""
    body = base64.b64decode(record.raw.split(b"\n")[1])
    try:
        plain = AESGCM(check_key(key)).decrypt(body[:12], body[12:], record.envelope.line())
    except InvalidTag as err:
        raise PayloadError(f"{record.name}: the payload does not authenticate") from err
    payload = json.loads(plain)
    if not isinstance(payload, dict) or payload.get("purge_id") != record.envelope.purge_id:
        raise PayloadError(f"{record.name}: the payload does not match its envelope")
    return payload


def parse_head(raw: bytes) -> Head:
    try:
        fields = json.loads(raw)
    except ValueError as err:
        raise ChainError("head is not JSON") from err
    if (
        not isinstance(fields, dict)
        or fields.get("format") != FORMAT
        or not isinstance(fields.get("seq"), int)
        or isinstance(fields.get("seq"), bool)
        or fields["seq"] < 1
        or not isinstance(fields.get("sha256"), str)
        or not _HEX64.fullmatch(fields["sha256"])
    ):
        raise ChainError("head is malformed")
    return Head(fields["seq"], fields["sha256"])


def is_record_name(name: str) -> bool:
    return _NAME.fullmatch(name) is not None


def verify_chain(records: dict[int, Record], head: Head | None) -> None:
    """The checks staging makes on every pull, without any key (architecture §9.1):

    1. the sequence numbers are contiguous from 1, and none is missing;
    2. each record's `prev_hash` is the SHA-256 of the previous record file;
    3. `head` names the highest sequence number and the hash of that file.

    An empty ledger has no head. Raises ChainError on the first failure."""
    if not records:
        if head is not None:
            raise ChainError(f"head names record {head.seq}, but the ledger is empty")
        return
    top = max(records)
    missing = sorted(set(range(1, top + 1)) - set(records))
    if missing:
        raise ChainError(f"records missing from the ledger: {missing[:10]}")
    previous = ZERO_HASH
    for seq in range(1, top + 1):
        record = records[seq]
        if record.envelope.prev_hash != previous:
            raise ChainError(f"record {seq}: prev_hash does not match record {seq - 1}")
        previous = record.sha256
    if head is None:
        raise ChainError("the ledger has records but no head")
    if head.seq != top or head.sha256 != records[top].sha256:
        raise ChainError(
            f"head names record {head.seq}, but the highest record is {top} or its hash differs"
        )


def assemble(*sets: dict[int, Record]) -> dict[int, Record]:
    """Combine the records of several locations (replay stage 1): a record present in one and
    missing from another is combined; two different records with one sequence number stop
    the system."""
    out: dict[int, Record] = {}
    for records in sets:
        for seq, record in records.items():
            found = out.get(seq)
            if found is not None and found.raw != record.raw:
                raise ChainError(f"two different records have sequence number {seq}")
            out[seq] = record
    return out


def decrypt_all(records: dict[int, Record], key: bytes) -> dict[int, dict[str, Any]]:
    """Authenticate every payload (only the key holder can); PayloadError on the first
    failure."""
    return {seq: decrypt(records[seq], key) for seq in sorted(records)}
