"""The purge ledger's files (architecture §9.1; ADR-009): format, chain checks without the key,
payload authentication, head, mirror and repair, and staging's signed statements. No
database. Synthetic identifiers only."""

from __future__ import annotations

import os
import secrets
import threading
from datetime import UTC, datetime
from pathlib import Path

import pytest

from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.store import Ledger, read_head, read_records

KEY = b"L" * 32


def _ledger(tmp_path: Path, key: bytes = KEY) -> Ledger:
    return Ledger(tmp_path / "ledger", tmp_path / "mirror", key)


def _pid() -> str:
    return secrets.token_hex(16)


def _intent(ledger: Ledger, unit: int = 7) -> str:
    purge_id = _pid()
    ledger.append("intent", purge_id, {"unit_id": unit, "version_ids": [1, 2]})
    return purge_id


def test_records_chain_and_head_in_both_locations(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    first = _intent(ledger)
    stored = ledger.append("committed", first, {})
    assert stored.both
    _intent(ledger)
    for location in (tmp_path / "ledger", tmp_path / "mirror"):
        records = read_records(location)
        assert sorted(records) == [1, 2, 3]
        rec.verify_chain(records, read_head(location))
        assert records[1].envelope.prev_hash == rec.ZERO_HASH
        assert records[2].envelope.prev_hash == records[1].sha256
    assert ledger.payloads()[1]["unit_id"] == 7


def test_the_envelope_exposes_only_what_the_file_name_does(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    purge_id = _intent(ledger, unit=4242)
    record = read_records(tmp_path / "ledger")[1]
    envelope_line = record.raw.split(b"\n")[0]
    assert b"4242" not in record.raw
    assert sorted(rec.json.loads(envelope_line)) == [
        "format",
        "prev_hash",
        "purge_id",
        "seq",
        "type",
    ]
    assert record.name == f"0000000001-{purge_id}-intent.rec"


def test_append_is_idempotent_per_purge_and_type(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    purge_id = _intent(ledger)
    again = ledger.append("intent", purge_id, {"unit_id": 7})
    assert again.record.seq == 1
    assert len(read_records(tmp_path / "ledger")) == 1


def test_a_missing_record_fails_the_chain(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    for _ in range(3):
        _intent(ledger)
    records = read_records(tmp_path / "ledger")
    del records[2]
    with pytest.raises(rec.ChainError, match="missing"):
        rec.verify_chain(records, read_head(tmp_path / "ledger"))


def test_altered_ciphertext_breaks_the_next_records_prev_hash(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    for _ in range(3):
        _intent(ledger)
    path = next((tmp_path / "ledger").glob("0000000002-*.rec"))
    lines = path.read_bytes().split(b"\n")
    body = bytearray(rec.base64.b64decode(lines[1]))
    body[-1] ^= 1
    path.write_bytes(lines[0] + b"\n" + rec.base64.b64encode(bytes(body)) + b"\n")
    with pytest.raises(rec.ChainError, match="prev_hash"):
        rec.verify_chain(read_records(tmp_path / "ledger"), read_head(tmp_path / "ledger"))


def test_a_mismatched_head_fails_the_chain(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    _intent(ledger)
    _intent(ledger)
    records = read_records(tmp_path / "ledger")
    with pytest.raises(rec.ChainError, match="head"):
        rec.verify_chain(records, rec.Head(2, records[1].sha256))
    with pytest.raises(rec.ChainError, match="head"):
        rec.verify_chain(records, rec.Head(3, "0" * 64))
    with pytest.raises(rec.ChainError, match="no head"):
        rec.verify_chain(records, None)


def test_a_valid_envelope_with_a_payload_that_fails_authentication(tmp_path: Path) -> None:
    """Staging accepts it (the chain is intact); the key holder rejects it."""
    ledger = _ledger(tmp_path)
    _intent(ledger)
    forged = rec.parse(
        rec.encode(
            rec.Envelope(2, "intent", _pid(), read_records(tmp_path / "ledger")[1].sha256),
            {"purge_id": "x"},
            b"F" * 32,
        )
    )
    (tmp_path / "ledger" / forged.name).write_bytes(forged.raw)
    (tmp_path / "ledger" / "head").write_bytes(rec.Head(2, forged.sha256).encode())
    records = read_records(tmp_path / "ledger")
    rec.verify_chain(records, read_head(tmp_path / "ledger"))
    with pytest.raises(rec.PayloadError):
        rec.decrypt_all(records, KEY)


def test_a_changed_envelope_fails_authentication(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    purge_id = _intent(ledger)
    record = read_records(tmp_path / "ledger")[1]
    lines = record.raw.split(b"\n")
    swapped = rec.Envelope(1, "committed", purge_id, rec.ZERO_HASH)
    altered = rec.parse(swapped.line() + b"\n" + lines[1] + b"\n")
    with pytest.raises(rec.PayloadError):
        rec.decrypt(altered, KEY)


def test_files_that_do_not_parse_are_refused(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    _intent(ledger)
    record = read_records(tmp_path / "ledger")[1]
    with pytest.raises(rec.ChainError, match="name"):
        rec.parse(record.raw, "0000000002-" + "0" * 32 + "-intent.rec")
    with pytest.raises(rec.ChainError):
        rec.parse(b'{"format":1}\nAAAA\n')
    (tmp_path / "ledger" / "0000000009-zz-intent.rec").write_bytes(b"x")
    with pytest.raises(rec.ChainError, match="unexpected file"):
        read_records(tmp_path / "ledger")


def test_assemble_combines_locations_and_stops_on_a_conflict(tmp_path: Path) -> None:
    a = _ledger(tmp_path / "a")
    _intent(a)
    _intent(a)
    records = read_records(tmp_path / "a" / "ledger")
    partial = {1: records[1]}
    assert rec.assemble(partial, records) == records
    b = _ledger(tmp_path / "b")
    _intent(b)
    with pytest.raises(rec.ChainError, match="two different records"):
        rec.assemble(records, read_records(tmp_path / "b" / "ledger"))


def test_repair_copies_records_into_a_lost_mirror_and_back(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    _intent(ledger)
    _intent(ledger)
    for f in (tmp_path / "mirror").iterdir():
        f.unlink()
    ledger.repair()
    assert sorted(read_records(tmp_path / "mirror")) == [1, 2]
    # The ledger volume lost; the mirror is at least as current (ARCH-004-04).
    for f in (tmp_path / "ledger").iterdir():
        f.unlink()
    ledger.repair()
    assert sorted(read_records(tmp_path / "ledger")) == [1, 2]
    assert read_head(tmp_path / "ledger") == read_head(tmp_path / "mirror")


def test_repair_moves_a_lagging_head_forward_over_a_valid_chain(tmp_path: Path) -> None:
    """A crash between writing a record and its head leaves the head one behind."""
    ledger = _ledger(tmp_path)
    _intent(ledger)
    first = read_head(tmp_path / "ledger")
    _intent(ledger)
    for location in ("ledger", "mirror"):
        (tmp_path / location / "head").write_bytes(first.encode())  # type: ignore[union-attr]
    ledger.repair()
    assert read_head(tmp_path / "ledger").seq == 2  # type: ignore[union-attr]


def test_a_mirror_that_cannot_be_written_is_reported_not_hidden(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    _intent(ledger)
    os.chmod(tmp_path / "mirror", 0o500)
    try:
        stored = ledger.append("intent", _pid(), {"unit_id": 8})
    finally:
        os.chmod(tmp_path / "mirror", 0o700)
    assert stored.primary and not stored.mirror
    ledger.repair()
    assert ledger.stored(stored.record).both


def test_concurrent_writers_never_share_a_sequence_number(tmp_path: Path) -> None:
    errors: list[BaseException] = []

    def write() -> None:
        try:
            # Each thread uses its own Ledger object, like separate worker processes.
            _intent(_ledger(tmp_path))
        except BaseException as err:  # pragma: no cover - reported below
            errors.append(err)

    threads = [threading.Thread(target=write) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    records = read_records(tmp_path / "ledger")
    assert sorted(records) == list(range(1, 9))
    rec.verify_chain(records, read_head(tmp_path / "ledger"))


def test_statements_verify_only_with_stagings_key() -> None:
    private, public = st.generate_key()
    other_private, _ = st.generate_key()
    statement = st.Statement("receipt", 3, "a" * 64, datetime.now(UTC), "dump.age")
    raw = st.sign(statement, st.load_private(private))
    found = st.verify(raw, st.load_public(public), "receipt")
    assert found.head == rec.Head(3, "a" * 64)
    assert found.last_backup == "dump.age"
    with pytest.raises(st.StatementError, match="signature"):
        st.verify(
            st.sign(statement, st.load_private(other_private)), st.load_public(public), "receipt"
        )
    with pytest.raises(st.StatementError, match="expected"):
        st.verify(raw, st.load_public(public), "restore_head")
    tampered = raw.replace(b'"seq":3', b'"seq":4')
    with pytest.raises(st.StatementError):
        st.verify(tampered, st.load_public(public), "receipt")
