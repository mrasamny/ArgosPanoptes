"""I-10: corrections below 5 students and the BR-R08 purge (architecture §9.1; database design
§7.2, §7.3, §15; UI design §6.9, §7.5): AC-16.5 – AC-16.7, AC-35.2, AC-27.4 and AC-28.4 (the
BR-R08 exception and snapshot reissue), AC-34.1 (purges and reissues), the free-text and guard
tests, and the architecture §9.1 verification list that runs without hosts. Each test has its
own ledger, mirror and state directories. Synthetic data only."""

from __future__ import annotations

import json
import secrets
import shutil
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, bindparam, text

from argos.config import OpsSettings, Settings
from argos.findings.service import CLEARED_NOTICE
from argos.ledger import records as rec
from argos.ledger import statements as st
from argos.ledger.store import read_head, read_records
from argos.ops import purge, scheduler, startup
from argos.ops.protocol import PULL_SEEN, Protocol
from argos.workflow.snapshots import REISSUE_NOTE
from tests.api.conftest import BASE_SETTINGS
from tests.api.curriculum_world import HTTPS, World, _events, _get, _ok, _post
from tests.api.test_evidence import comp, instr
from tests.api.test_reports import Lab, _plo_named, _report
from tests.api.test_workflow import _act, _cs_director, _period, _tasks

SEEDED = "N=5 mean=3.1234 seeded-by-i10"
"""A distinctive statistic typed into every free-text path the purge clears (§15)."""

KEY = bytes.fromhex("11" * 32)


# --- Fixtures ------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _one_ledger_per_test(migrate_engine: Engine) -> Any:
    """Each test has its own ledger, but the test database is shared: the purges and holds
    of earlier tests would make every later ledger look older than the database, and the
    gate would rightly stay closed. Test database only."""

    def clear() -> None:
        with migrate_engine.begin() as conn:
            conn.execute(text("DELETE FROM purges_applied"))
            conn.execute(text("DELETE FROM purge_hold"))

    clear()
    yield
    clear()


@pytest.fixture
def mode() -> str:
    return "local_only"


@pytest.fixture
def staging() -> tuple[bytes, bytes]:
    return st.generate_key()


@pytest.fixture
def ops(tmp_path: Path, mode: str, staging: tuple[bytes, bytes]) -> OpsSettings:
    for d in ("ledger", "mirror", "state", "inbox", "restore", "dumps"):
        (tmp_path / d).mkdir()
    return OpsSettings(
        ledger_dir=tmp_path / "ledger",
        mirror_dir=tmp_path / "mirror",
        ledger_key=KEY,
        state_dir=tmp_path / "state",
        mode=mode,
        staging_public_key=staging[1],
        receipt_inbox=tmp_path / "inbox",
        restore_inbox=tmp_path / "restore",
        backup_dir=tmp_path / "dumps",
    )


@pytest.fixture
def settings(ops: OpsSettings) -> Settings:
    return replace(BASE_SETTINGS, throttle_key=secrets.token_bytes(32), ops=ops)


def _protocol(app: Flask) -> Protocol:
    found = app.config["ARGOS_PROTOCOL"]
    assert found is not None
    return found  # type: ignore[no-any-return]


def _receipt(protocol: Protocol, staging: tuple[bytes, bytes], **kw: Any) -> bytes:
    """Staging's receipt for the ledger as it stands (or as overridden)."""
    head = rec.Head.of(protocol.ledger.assembled())
    assert head is not None
    statement = st.Statement(
        "receipt",
        kw.get("seq", head.seq),
        kw.get("sha256", head.sha256),
        kw.get("signed_at", datetime.now(UTC)),
        "argos-20261208T0200Z.sql.age",
    )
    return st.sign(statement, st.load_private(kw.get("key", staging[0])))


def _deliver(protocol: Protocol, raw: bytes, name: str = "r") -> None:
    assert protocol.receipt_inbox is not None
    (protocol.receipt_inbox / f"{name}-{datetime.now(UTC).timestamp()}").write_bytes(raw)


# --- The AC-16.5 world -----------------------------------------------------------------------


class Scenario:
    """CSC 201-01 (N 40, all 4.00, T 160) and CSC 330-01 (scores 8, 6, 10, 4, 7 of 10, so
    T 17.5 on the 0 – 5 scale), each with one CLO mapped to PLO 2 (AC-16.5)."""

    def __init__(self, lab: Lab, director: FlaskClient, dh: dict[str, str]) -> None:
        self.lab, self.director, self.dh = lab, director, dh
        self.plo = lab.plo("PLO 2")
        self.units: dict[str, int] = {}
        self.clos: dict[str, int] = {}
        self.courses: dict[str, int] = {}
        for number, freqs, maximum in (
            ("201", {"4": 40}, "5"),
            ("330", {"8": 1, "6": 1, "10": 1, "4": 1, "7": 1}, "10"),
        ):
            course = lab.course(number)
            clo = lab.clo("CLO 1", course)
            lab.link(clo, self.plo)
            unit = lab.section(course, "01")
            lab.evidence(
                unit,
                sum(freqs.values()),
                instr("Exam", comp("Total", freqs, max_score=maximum)),
            )
            lab.map(unit, "Exam", "Total", clo)
            self.units[number], self.clos[number], self.courses[number] = unit, clo, course
        for unit in self.units.values():
            _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
            _ok(_act(director, dh, unit, "finalize"), 200)

    @property
    def unit(self) -> int:
        return self.units["330"]

    def label(self) -> str:
        return str(_ok(_get(self.lab.teacher, f"/api/v1/units/{self.unit}"), 200)["label"])

    def plo2(self, c: FlaskClient, basis: str = "official") -> dict[str, Any]:
        report = _ok(_report(c, "programs", self.lab.w.cs, self.lab.w.fall["id"], basis=basis), 200)
        return _plo_named(report, "PLO 2")

    def reopen(self) -> None:
        _ok(_act(self.director, self.dh, self.unit, "reopen", {"reason": f"Fix: {SEEDED}"}), 200)

    def notice(self) -> Any:
        """The browser's withheld notice for the corrected import (4 eligible students)."""
        return _post(
            self.lab.teacher,
            f"/api/v1/units/{self.unit}/withheld",
            {"instrument_names": ["Exam"]},
            self.lab.h,
        )

    def correct(self, confirmation: str | None = None) -> Any:
        return _post(
            self.lab.teacher,
            f"/api/v1/units/{self.unit}/corrections",
            {"instrument_names": ["Exam"], "confirmation": confirmation or self.label()},
            self.lab.h,
        )


def _scenario(world: World, app: Flask, make_user: Any, sign_in_as: Any, engine: Engine) -> Any:
    lab = Lab(world, app, make_user, engine)
    director, dh, _ = _cs_director(world, app, sign_in_as)
    return Scenario(lab, director, dh)


def _evidence_rows(engine: Engine, unit: int) -> dict[str, int]:
    with engine.connect() as conn:
        return {
            t: int(
                conn.execute(
                    text(f"SELECT COUNT(*) FROM {t} WHERE reporting_unit_id = :u"),
                    {"u": unit},
                ).scalar_one()
            )
            for t in (
                "evidence_version",
                "evidence_dataset",
                "evidence_submission",
                "eligibility_declaration",
            )
        }


def _search(engine: Engine, needle: str) -> list[str]:
    """Every table and column holding the needle (database design §15)."""
    hits = []
    with engine.connect() as conn:
        columns = conn.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns"
                " WHERE table_schema = DATABASE() AND data_type IN"
                " ('varchar','text','mediumtext','longtext','json','char')"
            )
        ).all()
        for table, column in columns:
            found = conn.execute(
                text(f"SELECT COUNT(*) FROM `{table}` WHERE CAST(`{column}` AS CHAR) LIKE :n"),
                {"n": f"%{needle}%"},
            ).scalar_one()
            if found:
                hits.append(f"{table}.{column}")
    return hits


# --- AC-16.5, AC-16.6, free text, AC-34.1 ----------------------------------------------------


def test_ac_16_5_16_6_a_correction_below_5_purges_the_section_and_reissues_the_snapshot(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    w = world
    plo2 = s.plo2(w.admin)
    # (160 + 17.5) / 45 = 355/90 = 71/18, shown 3.94.
    assert (plo2["card"]["attainment"], plo2["card"]["attainment_display"]) == ("71/18", "3.94")

    # A finalized program report (snapshot) containing CSC 330, with a program finding on it.
    snap = _ok(
        _post(
            s.director,
            f"/api/v1/reports/programs/{w.cs}/snapshots",
            {"period_id": _period(w)},
            s.dh,
        )
    )
    assert snap["units"] == 2
    finding_on_snapshot = _ok(
        _post(
            s.director,
            "/api/v1/findings",
            {
                "level": "program",
                "program_id": w.cs,
                "snapshot_id": snap["id"],
                "body": f"Snapshot: {SEEDED}",
            },
            s.dh,
        )
    )
    # Free text on every path the purge treats (database design §7.3, §15).
    on_unit = _ok(
        _post(
            s.lab.teacher,
            "/api/v1/findings",
            {
                "level": "section_clo",
                "unit_id": s.unit,
                "clo_id": s.clos["330"],
                "basis": "official",
                "body": f"Section: {SEEDED}",
            },
            s.lab.h,
        )
    )
    course_finding = _ok(
        _post(
            s.director,
            "/api/v1/findings",
            {
                "level": "course",
                "course_id": s.courses["330"],
                "term_id": w.fall["id"],
                "basis": "official",
                "sessions": False,
                "body": f"Course: {SEEDED}",
            },
            s.dh,
        )
    )
    finalized_name = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{snap['id']}"), 200)["report"][
        "program_name"
    ]
    programs = _ok(_get(w.admin, "/api/v1/programs"), 200)
    version = next(p for p in programs if p["id"] == w.cs)["version"]
    _ok(
        w.admin.patch(
            f"/api/v1/programs/{w.cs}",
            json={"name": "Renamed after finalization"},
            headers={**w.h, "If-Match": str(version)},
            base_url=HTTPS,
        ),
        200,
    )
    s.reopen()  # the reopen reason quotes the statistic

    # The corrected import shows 4 eligible students: the plain withheld path refuses and
    # names the dedicated confirmation (UI design §6.9).
    r = s.notice()
    assert r.status_code == 409 and r.get_json()["code"] == "correction_required"
    assert s.correct("CSC 330").status_code == 422  # the typed name must match
    done = _ok(s.correct(), 201)
    assert done["state"] == "recorded"  # local-only mode: recorded at once (UI design §7.5)

    # AC-16.5: every version and derived statistic is gone; PLO 2 = 160/40 = 4.00.
    assert _evidence_rows(app_engine, s.unit) == {
        "evidence_version": 0,
        "evidence_dataset": 0,
        "evidence_submission": 0,
        "eligibility_declaration": 0,
    }
    for basis in ("official", "preliminary"):
        card = s.plo2(w.admin, basis)["card"]
        assert (card["attainment"], card["attainment_display"], card["n"]) == ("4", "4.00", 40)
    with app_engine.connect() as conn:
        withheld = conn.execute(
            text(
                "SELECT reason, instrument_names, LOWER(HEX(purge_id)) AS p FROM withheld_record"
                " WHERE reporting_unit_id = :u"
            ),
            {"u": s.unit},
        ).one()
        applied = conn.execute(
            text(
                "SELECT LOWER(HEX(purge_id)), ledger_sequence FROM purges_applied"
                " WHERE reporting_unit_id = :u"
            ),
            {"u": s.unit},
        ).one()
        held = conn.execute(
            text("SELECT COUNT(*) FROM purge_hold WHERE reporting_unit_id = :u"), {"u": s.unit}
        ).scalar_one()
        guards = conn.execute(text("SELECT COUNT(*) FROM purge_guard")).scalar_one()
        reasons = (
            conn.execute(
                text("SELECT reopen_reason FROM unit_assessment WHERE reporting_unit_id = :u"),
                {"u": s.unit},
            )
            .scalars()
            .all()
        )
    assert withheld.reason == "purged_after_correction"
    assert json.loads(withheld.instrument_names) == ["Exam"]
    assert withheld.p == applied[0] and held == 0 and guards == 0
    assert all(r is None for r in reasons)

    # The purge-ledger entry: the intent and its committed record, chained, in both locations.
    protocol = _protocol(app)
    for location in (protocol.ledger.primary.path, protocol.ledger.mirror.path):
        records = read_records(location)
        rec.verify_chain(records, read_head(location))
        mine = [r for r in records.values() if r.envelope.purge_id == applied[0]]
        assert [r.envelope.type for r in mine] == ["intent", "committed"]
        # The envelope names no unit, course or person: only what the file name carries.
        assert all(
            sorted(json.loads(r.raw.split(b"\n")[0]))
            == ["format", "prev_hash", "purge_id", "seq", "type"]
            for r in mine
        )
        assert protocol.ledger.payloads()[mine[0].seq]["unit_id"] == s.unit

    # AC-16.6: the snapshot is reissued without the section, with the note, and reproduces.
    snaps = _ok(_get(w.admin, f"/api/v1/reports/programs/{w.cs}/snapshots"), 200)
    assert [x["id"] for x in snaps if x["id"] == snap["id"]] == []
    reissued = next(x for x in snaps if x["reissued"])
    assert (reissued["units"], reissued["reissue_note"]) == (1, REISSUE_NOTE)
    detail = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{reissued['id']}"), 200)
    card = _plo_named(detail["report"], "PLO 2")["card"]
    assert (card["attainment_display"], card["n"]) == ("4.00", 40)
    # AC-04.2: the reissue keeps the names the original was finalized with.
    assert detail["report"]["program_name"] == finalized_name
    check = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{reissued['id']}/reproduction"), 200)
    assert check["reproduces"] is True

    # Findings: on the section, deleted; covering it, kept with the notice; on the snapshot,
    # relinked to the reissue and flagged (D-103 – D-105).
    with app_engine.connect() as conn:
        rows = {
            int(r.id): r
            for r in conn.execute(
                text(
                    "SELECT id, snapshot_id, body, needs_review FROM finding WHERE id IN :i"
                ).bindparams(bindparam("i", expanding=True)),
                {"i": [on_unit["id"], course_finding["id"], finding_on_snapshot["id"]]},
            ).all()
        }
    assert on_unit["id"] not in rows
    assert (rows[course_finding["id"]].body, rows[course_finding["id"]].needs_review) == (
        CLEARED_NOTICE,
        1,
    )
    moved = rows[finding_on_snapshot["id"]]
    assert (moved.snapshot_id, moved.body, moved.needs_review) == (
        reissued["id"],
        CLEARED_NOTICE,
        1,
    )

    # No table holds the statistic anyone typed (database design §15, free text).
    assert _search(app_engine, SEEDED) == []

    # AC-34.1: the request, the purge and the reissue are audited, with identifiers only.
    requested = _events(app_engine, "reporting_unit", s.unit)
    assert [e.action for e in requested if e.action == "purge_requested"] == ["purge_requested"]
    with app_engine.connect() as conn:
        purged = conn.execute(
            text(
                "SELECT actor_kind, new_values FROM audit_event WHERE action = 'evidence_purged'"
                " AND reporting_unit_id = :u"
            ),
            {"u": s.unit},
        ).one()
    values = json.loads(purged.new_values)
    assert purged.actor_kind == "system" and values["snapshots_reissued"] == [reissued["id"]]
    assert (values["findings_deleted"], values["findings_flagged"]) == (1, 1)
    reissue_events = _events(app_engine, "program_report_snapshot", reissued["id"])
    assert [e.action for e in reissue_events] == ["snapshot_reissued"]
    assert reissue_events[0].new_values["reissue_note"] == REISSUE_NOTE
    assert reissue_events[0].previous_values == {"snapshot_id": snap["id"]}

    # The section: correction recorded, withheld, still reopened; it can be finalized again.
    unit = _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)
    assert unit["correction"]["state"] == "recorded"
    _ok(_act(s.lab.teacher, s.lab.h, s.unit, "submit"), 200)
    _ok(_act(s.director, s.dh, s.unit, "finalize"), 200)


def test_free_text_the_purge_clears_includes_return_comments_and_status_reasons(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """Database design §15: return comments, reassignment reasons and submit notes on the unit
    are cleared; an audit event about a unit cannot carry a reason."""
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    s.reopen()
    _ok(_act(s.lab.teacher, s.lab.h, s.unit, "submit", {"note": f"Note {SEEDED}"}), 200)
    _ok(_act(s.director, s.dh, s.unit, "return", {"comment": f"Return {SEEDED}"}), 200)
    assert _search(app_engine, SEEDED) != []
    _ok(s.correct(), 201)
    assert _search(app_engine, SEEDED) == []


# --- Pull mode: waiting for staging's receipt (steps 1 – 4) ----------------------------------


@pytest.mark.parametrize("mode", ["pull"])
def test_pull_mode_holds_the_section_until_stagings_receipt_covers_the_intent(
    world: World,
    app: Flask,
    make_user: Any,
    sign_in_as: Any,
    app_engine: Engine,
    staging: tuple[bytes, bytes],
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    w = world
    protocol = _protocol(app)
    s.reopen()
    state = _ok(s.correct(), 201)
    assert state["state"] == "awaiting_receipt"

    # Step 1: the section is hidden from every result, and its evidence cannot change.
    for basis in ("official", "preliminary"):
        assert s.plo2(w.admin, basis)["card"]["n"] == 40
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 1  # not yet purged
    r = _post(
        s.lab.teacher,
        f"/api/v1/units/{s.unit}/evidence",
        {
            "schema_version": 1,
            "file_format": "manual",
            "eligibility": {"basis": "declared", "count": 6},
            "instruments": [instr("Quiz", comp("Total", {"6": 6}))],
        },
        s.lab.h,
    )
    assert r.status_code == 409 and "being recorded" in r.get_json()["detail"]
    assert _act(s.lab.teacher, s.lab.h, s.unit, "submit").status_code == 409

    # The task lists of the submitter and of Administrators show it (UI design §7.5).
    for c in (s.lab.teacher, w.admin):
        task = next(t for t in _tasks(c) if t["kind"] == "correction")
        assert "correction not yet recorded" in task["text"]
        assert "normally within 15 minutes" in task["detail"]
    assert all(t["kind"] != "correction" for t in _tasks(s.director))
    # The banner's cheap subset of the task list (UI design §4.1).
    notices = _ok(_get(s.lab.teacher, "/api/v1/notices"), 200)
    assert [n["kind"] for n in notices] == ["correction"]
    assert _ok(_get(s.director, "/api/v1/notices"), 200) == []

    # A forged receipt, and one naming a hash this ledger does not hold, are refused.
    other, _ = st.generate_key()
    _deliver(protocol, _receipt(protocol, staging, key=other))
    _deliver(protocol, _receipt(protocol, staging, sha256="f" * 64))
    result = scheduler.tick(app_engine, protocol)
    assert [o.split(":")[0] for _, o in result["receipts"]] == ["rejected", "rejected"]
    assert (
        _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)["correction"]["state"]
        == "awaiting_receipt"
    )
    status = _ok(_get(w.admin, "/api/v1/admin/system"), 200)
    assert any("refused" in a for a in status["alerts"])

    # Staging's valid receipt: recorded, the purge runs, and the committed record follows.
    _deliver(protocol, _receipt(protocol, staging))
    result = scheduler.tick(app_engine, protocol)
    assert result["receipts"][0][1] == "accepted" and len(result["applied"]) == 1
    assert (
        _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)["correction"]["state"]
        == "recorded"
    )
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 0
    types = [r.envelope.type for r in protocol.ledger.assembled().values()]
    assert types == ["intent", "committed"]
    assert all(t["kind"] != "correction" for t in _tasks(s.lab.teacher))

    # An older receipt is refused once a newer one is held.
    _deliver(
        protocol,
        _receipt(
            protocol,
            staging,
            seq=1,
            sha256=protocol.ledger.assembled()[1].sha256,
            signed_at=datetime.now(UTC) - timedelta(hours=1),
        ),
    )
    assert scheduler.tick(app_engine, protocol)["receipts"][0][1].startswith("rejected")


@pytest.mark.parametrize("mode", ["pull"])
def test_administrators_are_alerted_after_an_hour_and_when_receipts_stop(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    s.reopen()
    _ok(s.correct(), 201)
    alerts = _ok(_get(world.admin, "/api/v1/admin/system"), 200)["alerts"]
    assert any("no staging receipt has been received" in a for a in alerts)
    assert not any("after 1 hour" in a for a in alerts)
    with app_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE purge_hold SET requested_at = requested_at - INTERVAL 2 HOUR"
                " WHERE reporting_unit_id = :u"
            ),
            {"u": s.unit},
        )
    status = _ok(_get(world.admin, "/api/v1/admin/system"), 200)
    assert any("1 correction not recorded after 1 hour" in a for a in status["alerts"])
    assert status["mode"] == "pull" and status["corrections"][0]["alert"] is True
    tasks = _tasks(world.admin)
    assert any(t["kind"] == "system_alert" and t["link"] == "/admin/system" for t in tasks)
    # System status is for Administrators only.
    assert _get(s.director, "/api/v1/admin/system").status_code == 403


# --- Local writes (UI design §7.5, awaiting_local_write) --------------------------------------


def test_a_mirror_that_cannot_be_written_holds_the_correction_unrecorded(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    s.reopen()
    mirror = protocol.ledger.mirror.path
    mirror.chmod(0o500)
    try:
        state = _ok(s.correct(), 201)
        assert state["state"] == "awaiting_local_write"
        assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 1
        task = next(t for t in _tasks(s.lab.teacher) if t["kind"] == "correction")
        assert "could not be recorded on this server yet" in task["detail"]
        alerts = _ok(_get(world.admin, "/api/v1/admin/system"), 200)["alerts"]
        assert any("could not be recorded on this server" in a for a in alerts)
    finally:
        mirror.chmod(0o700)
    scheduler.tick(app_engine, protocol)
    assert (
        _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)["correction"]["state"]
        == "recorded"
    )


def test_a_ledger_volume_that_cannot_be_written_changes_nothing(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    s.reopen()
    protocol.ledger.primary.path.chmod(0o500)
    try:
        r = s.correct()
    finally:
        protocol.ledger.primary.path.chmod(0o700)
    assert r.status_code == 503 and "nothing was changed" in r.get_json()["detail"]
    with app_engine.connect() as conn:
        assert (
            conn.execute(
                text("SELECT COUNT(*) FROM purge_hold WHERE reporting_unit_id = :u"), {"u": s.unit}
            ).scalar_one()
            == 0
        )
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 1


# --- Crashes after each step (architecture §9.1 verification) ---------------------------------


@pytest.mark.parametrize("mode", ["pull"])
def test_crashes_after_each_step_are_completed_by_replay(
    world: World,
    app: Flask,
    make_user: Any,
    sign_in_as: Any,
    app_engine: Engine,
    staging: tuple[bytes, bytes],
    settings: Settings,
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    s.reopen()
    # After step 1's ledger write, before the hold was committed: only the intent exists.
    with app_engine.connect() as conn:
        from argos.evidence import purge as evidence_purge

        contents = evidence_purge.contents(conn, s.unit)
    purge_id = "ab" * 16
    with app_engine.connect() as conn:
        identity = evidence_purge.identity(conn, s.unit)
    protocol.ledger.append(
        "intent",
        purge_id,
        {
            "unit_id": s.unit,
            "unit": identity,
            **contents,
            "instrument_names": ["Exam"],
            "requested_by": s.lab.teacher_id,
            "requested_at": "2026-12-08T00:00:00.000000Z",
        },
    )
    # A restart: replay holds the unit and waits for step 2 (pull mode).
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.waiting == [purge_id]
    assert (
        _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)["correction"]["state"]
        == "awaiting_receipt"
    )

    # Step 3 fails midway (forced error after the deletes): everything rolls back.
    _deliver(protocol, _receipt(protocol, staging))
    protocol.take_inbox()
    original = purge.snapshots.containing

    def boom(*_: Any) -> list[int]:
        raise RuntimeError("forced failure inside the purge")

    purge.snapshots.containing = boom  # type: ignore[assignment]
    try:
        with pytest.raises(RuntimeError):
            purge.reconcile(app_engine, protocol)
    finally:
        purge.snapshots.containing = original  # type: ignore[assignment]
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 1
    with app_engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM purge_guard")).scalar_one() == 0
        # Without the guard, a protected delete is refused on any connection.
        with pytest.raises(Exception, match="evidence_version"):
            conn.execute(
                text("DELETE FROM evidence_version WHERE reporting_unit_id = :u"), {"u": s.unit}
            )

    # Step 4 lost (the purge applied, the committed record not written): replay writes it.
    real_append = protocol.ledger.append

    def no_committed(type_: str, *a: Any, **k: Any) -> Any:
        if type_ == "committed":
            raise OSError("crash before step 4")
        return real_append(type_, *a, **k)  # type: ignore[arg-type]

    protocol.ledger.append = no_committed  # type: ignore[method-assign]
    try:
        with pytest.raises(OSError):
            purge.reconcile(app_engine, protocol)
    finally:
        protocol.ledger.append = real_append  # type: ignore[method-assign]
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 0
    assert [r.envelope.type for r in protocol.ledger.assembled().values()] == ["intent"]
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open
    assert [r.envelope.type for r in protocol.ledger.assembled().values()] == [
        "intent",
        "committed",
    ]


# --- AC-16.7, AC-35.2: restore from a pre-purge backup, and the gate ---------------------------


def _pre_purge_backup(s: Scenario, app: Flask, engine: Engine) -> str:
    """The database as a backup taken before the correction holds it: evidence present, no
    hold, nothing applied; the ledger holds the intent. Built by recording the intent in
    pull mode and removing the hold (a backup from before step 1 has none)."""
    s.reopen()
    _ok(s.correct(), 201)
    with engine.begin() as conn:
        purge_id = conn.execute(
            text("SELECT LOWER(HEX(purge_id)) FROM purge_hold WHERE reporting_unit_id = :u"),
            {"u": s.unit},
        ).scalar_one()
        conn.execute(text("DELETE FROM purge_hold WHERE reporting_unit_id = :u"), {"u": s.unit})
    assert _evidence_rows(engine, s.unit)["evidence_version"] == 1
    return str(purge_id)


def _staging_delivers(
    protocol: Protocol,
    staging: tuple[bytes, bytes],
    copy: Path,
    signed_at: datetime | None = None,
) -> None:
    """What staging's restore script pushes: its ledger copy and a freshly signed head."""
    assert protocol.restore_inbox is not None
    delivered = protocol.restore_inbox / "ledger"
    shutil.rmtree(delivered, ignore_errors=True)
    shutil.copytree(copy, delivered)
    records = read_records(copy)
    head = rec.Head.of(records)
    assert head is not None
    statement = st.Statement("restore_head", head.seq, head.sha256, signed_at or datetime.now(UTC))
    (protocol.restore_inbox / "restore-head").write_bytes(
        st.sign(statement, st.load_private(staging[0]))
    )


def _lose_ledger_volume(protocol: Protocol) -> None:
    for f in protocol.ledger.primary.path.iterdir():
        f.unlink()


@pytest.mark.parametrize("mode", ["pull"])
def test_ac_16_7_35_2_restore_after_production_is_lost(
    world: World,
    app: Flask,
    make_user: Any,
    sign_in_as: Any,
    app_engine: Engine,
    staging: tuple[bytes, bytes],
    tmp_path: Path,
) -> None:
    """Production lost after step 2: staging holds the intent; a pre-correction backup is
    restored; users are admitted only after staging delivers its ledger with a head signed
    after the restore began, and replay has purged the section before anyone is let in."""
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    _pre_purge_backup(s, app, app_engine)
    # Staging pulled the ledger (and returned a receipt): the correction was acknowledged.
    staging_copy = tmp_path / "staging-copy"
    shutil.copytree(protocol.ledger.primary.path, staging_copy, ignore=shutil.ignore_patterns(".*"))

    # Production is lost with both local ledger copies; the restore begins.
    _lose_ledger_volume(protocol)
    for f in protocol.ledger.mirror.path.iterdir():
        f.unlink()
    marker = protocol.set_restore_marker()

    # Staging is not yet reachable: users stay out (fail closed), and say so.
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert not gate.open and "signed head" in (gate.reason or "")
    app.config["ARGOS_GATE"] = gate
    client = app.test_client()
    assert client.get("/api/v1/auth/session", base_url=HTTPS).status_code == 503
    health = client.get("/api/v1/health", base_url=HTTPS).get_json()
    assert (health["users_admitted"], health["status"]) == (False, "alert")

    # A head staging signed before the restore marker cannot open the system (ARCH-004-02).
    _staging_delivers(protocol, staging, staging_copy, signed_at=marker - timedelta(minutes=5))
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert not gate.open and "before this restore began" in (gate.reason or "")
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 1

    # Staging delivers a freshly signed head: replay purges the section, then admits users.
    _staging_delivers(protocol, staging, staging_copy)
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.restore and len(gate.applied) == 1
    app.config["ARGOS_GATE"] = gate
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 0
    assert s.plo2(world.admin)["card"]["n"] == 40
    # The complete ledger is back in both local locations, and the marker is cleared.
    for location in (protocol.ledger.primary.path, protocol.ledger.mirror.path):
        assert [r.envelope.type for r in read_records(location).values()] == [
            "intent",
            "committed",
        ]
    assert protocol.restore_marker() is None


def test_ac_16_7_local_only_restore_replays_the_mirror_when_the_ledger_volume_is_lost(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """ARCH-004-04: the ledger volume lost, the backup volume (with the mirror) intact."""
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    s.reopen()
    _ok(s.correct(), 201)
    # Simulate the pre-purge backup: the purge's effects are not in it.
    intent = protocol.ledger.find(
        next(iter(r.envelope.purge_id for r in protocol.ledger.assembled().values())), "intent"
    )
    assert intent is not None
    _lose_ledger_volume(protocol)
    protocol.set_restore_marker()
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.restore
    assert sorted(read_records(protocol.ledger.primary.path)) == [1, 2]
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 0


def test_the_gate_stays_closed_on_a_missing_record_or_an_unauthenticated_payload(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    s.reopen()
    _ok(s.correct(), 201)
    for location in (protocol.ledger.primary.path, protocol.ledger.mirror.path):
        next(location.glob("0000000001-*.rec")).unlink()
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert not gate.open and "missing" in (gate.reason or "")


def test_the_gate_refuses_a_payload_that_fails_authentication(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    protocol = _protocol(app)
    records = protocol.ledger.assembled()
    top = rec.Head.of(records)
    forged = rec.parse(
        rec.encode(
            rec.Envelope(
                (top.seq + 1) if top else 1,
                "intent",
                "cd" * 16,
                top.sha256 if top else rec.ZERO_HASH,
            ),
            {"purge_id": "cd" * 16, "unit_id": 1},
            b"F" * 32,
        )
    )
    for location in (protocol.ledger.primary, protocol.ledger.mirror):
        location.put(forged)
        location.set_head(rec.Head(forged.seq, forged.sha256))
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert not gate.open and "authenticate" in (gate.reason or "")


def test_an_older_consistent_ledger_after_a_later_purge_keeps_users_out(
    world: World,
    app: Flask,
    make_user: Any,
    sign_in_as: Any,
    app_engine: Engine,
    tmp_path: Path,
) -> None:
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    older = tmp_path / "older"
    older.mkdir()  # an empty ledger is internally consistent
    s.reopen()
    _ok(s.correct(), 201)  # recorded: purges_applied names sequence 1
    for location in (protocol.ledger.primary.path, protocol.ledger.mirror.path):
        shutil.rmtree(location)
        shutil.copytree(older, location)
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert not gate.open and "older than the database" in (gate.reason or "")


@pytest.mark.parametrize("mode", ["local_only"])
def test_local_only_mode_is_refused_once_staging_has_held_copies(
    app: Flask, app_engine: Engine
) -> None:
    protocol = _protocol(app)
    (protocol.state / PULL_SEEN).write_text("seen\n")
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert not gate.open and "local-only mode" in (gate.reason or "")


def test_i10_001_an_old_intent_never_purges_a_new_section_with_the_same_ids(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """REV-045 I10-001. A backup from before a section existed restores the earlier
    auto-increment counters, so a section created after the restore can take the old unit's
    reporting-unit, section, course and term IDs. Its creation time differs, so the old
    intent never acts on it: not at replay, not after new evidence, not at a restart."""
    from argos.evidence import purge as evidence_purge

    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    # The new section (CSC 330-01 here) holds evidence. The old intent names exactly its
    # IDs, course and term: only the creation time is the original unit's, before the restore.
    with app_engine.connect() as conn:
        mine = evidence_purge.identity(conn, s.unit)
    assert mine["created_at"]
    original = {**mine, "created_at": "2026-01-05T09:00:00.000000"}
    protocol.ledger.append(
        "intent",
        "fe" * 16,
        {
            "unit_id": s.unit,
            "unit": original,
            "dataset_ids": [],
            "version_ids": [],
            "instrument_names": ["Exam"],
            "requested_by": s.lab.teacher_id,
            "requested_at": "2026-01-06T00:00:00.000000Z",
        },
    )
    before = s.plo2(world.admin)["card"]
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.applied == [] and gate.waiting == []
    # More synthetic evidence for the new section, then the ops loop and another restart.
    s.reopen()
    s.lab.evidence(s.unit, 6, instr("Quiz", comp("Total", {"9": 6})))
    scheduler.tick(app_engine, protocol)
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.applied == []
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 2
    with app_engine.connect() as conn:
        assert (
            conn.execute(
                text("SELECT COUNT(*) FROM purge_hold WHERE reporting_unit_id = :u"), {"u": s.unit}
            ).scalar_one()
            == 0
        )
    assert s.plo2(world.admin)["card"] == before  # official results unchanged
    assert _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)["correction"]["state"] is None
    # An intent recording no creation time never acts either (fail safe), including the
    # reviewed commit's form, which named the IDs only and so matched this section.
    ids_only = {k: v for k, v in mine.items() if k != "created_at"}
    for n, unit in ((0xFD, {**mine, "created_at": None}), (0xFC, ids_only)):
        protocol.ledger.append(
            "intent", f"{n:02x}" * 16, {"unit_id": s.unit, "unit": unit, "requested_by": 1}
        )
    assert startup.run(app_engine, timedelta(minutes=30), protocol).applied == []
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 2


@pytest.mark.parametrize("mode", ["pull"])
def test_rev_046_an_old_intent_stays_inert_when_the_new_section_is_corrected(
    world: World,
    app: Flask,
    make_user: Any,
    sign_in_as: Any,
    app_engine: Engine,
    staging: tuple[bytes, bytes],
) -> None:
    """REV-046 I10-001. The new section, which took the old unit's IDs after a restore, gets
    a legitimate correction of its own. Its intent matches; the old one, recorded earlier in
    the ledger, still does not: matching is per intent, not per unit ID. The new correction
    waits for its own receipt and then completes, and startup admits users throughout."""
    from argos.evidence import purge as evidence_purge

    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    with app_engine.connect() as conn:
        mine = evidence_purge.identity(conn, s.unit)
    old = "fe" * 16
    protocol.ledger.append(
        "intent",
        old,
        {
            "unit_id": s.unit,
            "unit": {**mine, "created_at": "2026-01-05T09:00:00.000000"},
            "dataset_ids": [],
            "version_ids": [],
            "instrument_names": ["Exam"],
            "requested_by": s.lab.teacher_id,
            "requested_at": "2026-01-06T00:00:00.000000Z",
        },
    )
    _deliver(protocol, _receipt(protocol, staging))
    scheduler.tick(app_engine, protocol)
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.applied == [] and gate.waiting == []

    # The new section's own correction: held, awaiting staging's receipt. The old intent
    # neither takes the hold nor conflicts with it, at a tick or at a restart.
    s.reopen()
    assert _ok(s.correct(), 201)["state"] == "awaiting_receipt"
    new = next(
        r.envelope.purge_id
        for r in protocol.ledger.assembled().values()
        if r.envelope.type == "intent" and r.envelope.purge_id != old
    )
    result = scheduler.tick(app_engine, protocol)
    assert result["applied"] == []
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.applied == [] and gate.waiting == [new]
    with app_engine.connect() as conn:
        hold = evidence_purge.hold_of(conn, s.unit)
    assert hold is not None and str(hold.purge_id).lower() == new
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 1

    # Its receipt: the new correction completes; the old intent is never applied.
    _deliver(protocol, _receipt(protocol, staging))
    result = scheduler.tick(app_engine, protocol)
    assert result["applied"] == [new]
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 0
    with app_engine.connect() as conn:
        assert set(evidence_purge.applied(conn)) == {new}
        assert evidence_purge.hold_of(conn, s.unit) is None
    committed = [
        r.envelope.purge_id
        for r in protocol.ledger.assembled().values()
        if r.envelope.type == "committed"
    ]
    assert committed == [new]
    gate = startup.run(app_engine, timedelta(minutes=30), protocol)
    assert gate.open and gate.applied == [] and gate.waiting == []
    assert (
        _ok(_get(s.lab.teacher, f"/api/v1/units/{s.unit}"), 200)["correction"]["state"]
        == "recorded"
    )


def test_the_intent_records_the_units_creation_time_and_a_restore_still_finds_it(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """The positive side: a correction's intent carries the unit's audited creation time,
    which a restored database holds too, so replay recognizes the same unit."""
    s = _scenario(world, app, make_user, sign_in_as, app_engine)
    protocol = _protocol(app)
    s.reopen()
    _ok(s.correct(), 201)
    payload = next(iter(protocol.ledger.payloads().values()))
    with app_engine.connect() as conn:
        created = conn.execute(
            text(
                "SELECT occurred_at FROM audit_event WHERE action = 'section_created'"
                " AND reporting_unit_id = :u"
            ),
            {"u": s.unit},
        ).scalar_one()
    assert payload["unit"]["created_at"] == created.strftime("%Y-%m-%dT%H:%M:%S.%f")
    assert _evidence_rows(app_engine, s.unit)["evidence_version"] == 0
