"""The staging collector (architecture §9.1 verification, "on staging, without decrypting any
record"): a missing record, altered ciphertext, a mismatched prev_hash, a mismatched head and
a changed copy of a record staging already holds are each rejected; no receipt is issued and
no backups are pulled. A good pull's receipt is accepted by production. No hosts: the
transport copies directories. Synthetic identifiers only."""

from __future__ import annotations

import base64
import secrets
import shutil
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.collector import Collector
from argos.ledger.store import Ledger, read_head
from argos.ops.protocol import Protocol

KEY = b"L" * 32


@dataclass
class LocalTransport:
    ledger: Path
    dumps: Path
    receipts: list[bytes] = field(default_factory=list)

    def fetch_ledger(self, dest: Path) -> None:
        for f in self.ledger.iterdir():
            if not f.name.startswith("."):
                shutil.copy2(f, dest / f.name)

    def fetch_dumps(self, dest: Path) -> None:
        for f in self.dumps.iterdir():
            if not (dest / f.name).exists():
                shutil.copy2(f, dest / f.name)

    def send_receipt(self, raw: bytes) -> None:
        self.receipts.append(raw)


@dataclass
class Rig:
    production: Ledger
    transport: LocalTransport
    collector: Collector
    public: bytes
    tmp: Path

    def intent(self) -> None:
        self.production.append("intent", secrets.token_hex(16), {"unit_id": 9})

    def protocol(self) -> Protocol:
        return Protocol(
            ledger=self.production,
            mode="pull",
            state=self.tmp / "state",
            staging_key=st.load_public(self.public),
            receipt_inbox=None,
            restore_inbox=None,
            backup_dir=None,
        )


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    production = Ledger(tmp_path / "prod-ledger", tmp_path / "prod-mirror", KEY)
    (tmp_path / "prod-ledger").mkdir()
    (tmp_path / "prod-dumps").mkdir()
    private, public = st.generate_key()
    transport = LocalTransport(tmp_path / "prod-ledger", tmp_path / "prod-dumps")
    collector = Collector(tmp_path / "staging", st.load_private(private), transport)
    return Rig(production, transport, collector, public, tmp_path)


def _dump(rig: Rig, when: str) -> None:
    (rig.transport.dumps / f"argos-{when}.sql.age").write_bytes(b"age-encryption.org/v1 synthetic")


def test_a_good_pull_returns_a_receipt_production_accepts(rig: Rig) -> None:
    rig.intent()
    rig.intent()
    _dump(rig, "20261207T020000Z")
    statement = rig.collector.pull_ledger()
    assert statement.seq == 2
    assert len(rig.transport.receipts) == 1
    accepted = rig.protocol().accept_receipt(rig.transport.receipts[0])
    assert accepted.seq == 2 and rig.protocol().covered(2)
    assert rig.collector.pull_dumps() == ["argos-20261207T020000Z.sql.age"]
    # Staging never needs the key: its copy is byte-identical ciphertext.
    assert sorted(p.name for p in (rig.collector.root / "ledger").glob("*.rec")) == sorted(
        p.name for p in rig.transport.ledger.glob("*.rec")
    )


def _expect_rejected(rig: Rig, match: str) -> None:
    receipts = len(rig.transport.receipts)
    with pytest.raises(rec.ChainError, match=match):
        rig.collector.pull_ledger()
    assert len(rig.transport.receipts) == receipts  # no receipt
    _dump(rig, "20261208T020000Z")
    with pytest.raises(rec.LedgerError, match="no backup is pulled"):
        rig.collector.pull_dumps()
    assert not (rig.collector.dumps / "argos-20261208T020000Z.sql.age").exists()


def test_a_missing_record_is_rejected(rig: Rig) -> None:
    for _ in range(3):
        rig.intent()
    next(rig.transport.ledger.glob("0000000002-*.rec")).unlink()
    _expect_rejected(rig, "missing")


def test_altered_ciphertext_is_rejected(rig: Rig) -> None:
    for _ in range(3):
        rig.intent()
    path = next(rig.transport.ledger.glob("0000000002-*.rec"))
    envelope, body, _ = path.read_bytes().split(b"\n")
    raw = bytearray(base64.b64decode(body))
    raw[-1] ^= 1
    path.write_bytes(envelope + b"\n" + base64.b64encode(bytes(raw)) + b"\n")
    _expect_rejected(rig, "prev_hash")


def test_a_mismatched_prev_hash_is_rejected(rig: Rig) -> None:
    rig.intent()
    first = rig.production.assembled()[1]
    rogue = rec.parse(
        rec.encode(rec.Envelope(2, "intent", "ee" * 16, "0" * 63 + "1"), {"purge_id": "x"}, KEY)
    )
    (rig.transport.ledger / rogue.name).write_bytes(rogue.raw)
    (rig.transport.ledger / "head").write_bytes(rec.Head(2, rogue.sha256).encode())
    assert first.seq == 1
    _expect_rejected(rig, "prev_hash")


def test_a_mismatched_head_is_rejected(rig: Rig) -> None:
    rig.intent()
    rig.intent()
    (rig.transport.ledger / "head").write_bytes(rec.Head(2, "a" * 64).encode())
    _expect_rejected(rig, "head")


def test_a_changed_copy_of_a_record_staging_holds_is_rejected(rig: Rig) -> None:
    """Records are append-only on staging: production cannot rewrite history."""
    rig.intent()
    rig.collector.pull_ledger()
    # Production's ledger replaced by a different, internally consistent one.
    for f in rig.transport.ledger.iterdir():
        f.unlink()
    other = Ledger(rig.transport.ledger, rig.tmp / "other-mirror", KEY)
    other.append("intent", secrets.token_hex(16), {"unit_id": 1})
    other.append("intent", secrets.token_hex(16), {"unit_id": 2})
    _expect_rejected(rig, "changed or removed")
    # And a removal of everything is refused too.
    for f in rig.transport.ledger.iterdir():
        f.unlink()
    with pytest.raises(rec.ChainError, match="changed or removed"):
        rig.collector.pull_ledger()


def test_a_valid_envelope_with_a_garbage_payload_passes_staging_but_not_production(
    rig: Rig,
) -> None:
    """The residual limit: staging cannot see payloads; the key holder rejects them."""
    rig.intent()
    top = rig.production.assembled()[1]
    garbage = rec.parse(
        rec.encode(
            rec.Envelope(2, "intent", "dd" * 16, top.sha256), {"purge_id": "dd" * 16}, b"G" * 32
        )
    )
    for location in (rig.production.primary, rig.production.mirror):
        location.put(garbage)
        location.set_head(rec.Head(2, garbage.sha256))
    assert rig.collector.pull_ledger() is not None
    with pytest.raises(rec.PayloadError):
        rig.production.payloads()


def test_dumps_wait_for_a_recent_ledger_pull(rig: Rig) -> None:
    rig.intent()
    _dump(rig, "20261207T020000Z")
    with pytest.raises(rec.LedgerError):
        rig.collector.pull_dumps()  # no ledger pull yet
    rig.collector.pull_ledger()
    late = Collector(
        rig.collector.root,
        rig.collector.key,
        rig.transport,
        clock=lambda: datetime.now(UTC) + timedelta(hours=2),
    )
    with pytest.raises(rec.LedgerError):
        late.pull_dumps()  # the last good pull is too old
    assert rig.collector.pull_dumps() == ["argos-20261207T020000Z.sql.age"]


def test_retention_keeps_fourteen_nightly_and_the_first_of_each_month(rig: Rig) -> None:
    rig.collector.dumps.mkdir(parents=True)
    start = datetime(2026, 9, 1, 2, tzinfo=UTC)
    for day in range(90):
        when = (start + timedelta(days=day)).strftime("%Y%m%dT%H%M%SZ")
        (rig.collector.dumps / f"argos-{when}.sql.age").write_bytes(b"x")
    rig.collector.monthly_keep = 2
    rig.collector.retain()
    names = sorted(p.name for p in rig.collector.dumps.iterdir())
    assert len(names) == 14 + 2
    assert "argos-20261001T020000Z.sql.age" in names and "argos-20261101T020000Z.sql.age" in names
    assert "argos-20260901T020000Z.sql.age" not in names


def test_the_restore_head_is_signed_now_over_what_staging_holds(rig: Rig) -> None:
    rig.intent()
    rig.collector.pull_ledger()
    statement = st.verify(rig.collector.restore_head(), st.load_public(rig.public), "restore_head")
    assert statement.head == read_head(rig.collector.ledger.path)
    assert datetime.now(UTC) - statement.signed_at < timedelta(minutes=1)


def test_an_empty_ledger_still_gets_a_receipt_that_covers_nothing(rig: Rig) -> None:
    """Pull mode reports a working pull before any correction exists (system status)."""
    statement = rig.collector.pull_ledger()
    assert (statement.seq, statement.sha256) == (0, rec.ZERO_HASH)
    protocol = rig.protocol()
    protocol.accept_receipt(rig.transport.receipts[0])
    assert protocol.receipt_accepted_at() is not None and not protocol.covered(1)
    # A receipt naming record 0 with any other hash is refused.
    forged = st.sign(st.Statement("receipt", 0, "a" * 64, datetime.now(UTC)), rig.collector.key)
    with pytest.raises(rec.ChainError, match="empty ledger"):
        protocol.accept_receipt(forged)
