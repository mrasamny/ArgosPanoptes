"""I-5 anonymous evidence: instruments and components, the payload and its server
safeguards, eligibility declarations, withheld records, preview and commit, fingerprints,
duplicates, revisions and new administrations, and the privacy cases of plan §10.2a.
Synthetic data only."""

from __future__ import annotations

import io
import json
import os
import tempfile
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from marshmallow import fields as mf
from sqlalchemy import Engine, text

from argos.api.evidence import EvidencePayload
from argos.evidence import payload as pl
from tests.api.conftest import csrf, login
from tests.api.curriculum_world import HTTPS, World, _events, _get, _ok, _post

# --- Payload builders -------------------------------------------------------------------------


def comp(
    key: str,
    freqs: dict[str, int],
    *,
    max_score: str = "10",
    min_score: str = "0",
    level: str = "total",
    ctype: str | None = None,
    excl: dict[str, int] | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    try:
        top, bottom = Decimal(max_score), Decimal(min_score)
    except ArithmeticError:  # a deliberately malformed maximum
        top, bottom = Decimal(10**9), Decimal(-(10**9))
    return {
        "key": key,
        "title": title or key,
        "level": level,
        "component_type": ctype or ("score" if level == "total" else "question"),
        "max_score": max_score,
        "min_score": min_score,
        "frequencies": [{"score": s, "count": c} for s, c in freqs.items()],
        "exclusions": [{"reason": r, "count": c} for r, c in (excl or {}).items()],
        "capped_count": sum(c for s, c in freqs.items() if Decimal(s) > top),
        "floored_count": sum(c for s, c in freqs.items() if Decimal(s) < bottom),
    }


def instr(key: str, *components: dict[str, Any], **kw: Any) -> dict[str, Any]:
    return {
        "key": key,
        "name": kw.pop("name", key),
        "instrument_type": kw.pop("instrument_type", "exam"),
        "assessment_date": kw.pop("assessment_date", None),
        "evidence_type": kw.pop("evidence_type", "direct"),
        "group_graded": kw.pop("group_graded", False),
        "components": list(components),
        **kw,
    }


def payload(count: int | None, *instruments: dict[str, Any], fmt: str = "manual") -> dict:
    return {
        "schema_version": 1,
        "file_format": fmt,
        "eligibility": {"basis": "declared", "count": count},
        "instruments": list(instruments),
    }


@dataclass
class Units:
    w: World
    one: int
    two: int
    section_one: int
    section_two: int
    teacher: FlaskClient
    h: dict[str, str]
    teacher_id: int
    other: FlaskClient
    other_h: dict[str, str]


def _teacher(app: Flask, make_user: Any) -> tuple[FlaskClient, dict[str, str], int]:
    uid, username = make_user()
    c = app.test_client()
    assert login(c, username).status_code == 200
    return c, csrf(c), uid


@pytest.fixture
def units(world: World, app: Flask, make_user: Any) -> Units:
    """CSC 201-01 and -02 in fall, each with its own instructor (AC-03.1)."""
    w = world
    teacher, h, teacher_id = _teacher(app, make_user)
    other, other_h, other_id = _teacher(app, make_user)
    ids = []
    for number, uid in (("01", teacher_id), ("02", other_id)):
        s = _ok(
            _post(
                w.admin,
                f"/api/v1/courses/{w.course}/sections",
                {"term_id": w.fall["id"], "section_number": number, "instructor_ids": [uid]},
                w.h,
            )
        )
        ids.append((s["reporting_unit_id"], s["id"]))
    return Units(
        w, ids[0][0], ids[1][0], ids[0][1], ids[1][1], teacher, h, teacher_id, other, other_h
    )


def _commit(c: FlaskClient, unit: int, body: Any, h: dict[str, str]) -> Any:
    return _post(c, f"/api/v1/units/{unit}/evidence", body, h)


def _preview(c: FlaskClient, unit: int, body: Any, h: dict[str, str]) -> Any:
    return _post(c, f"/api/v1/units/{unit}/evidence/preview", body, h)


def _evidence(c: FlaskClient, unit: int) -> Any:
    return _ok(_get(c, f"/api/v1/units/{unit}/evidence"), 200)


def _rows(engine: Engine, sql: str, **params: Any) -> list[Any]:
    with engine.connect() as conn:
        return list(conn.execute(text(sql), params).all())


def _count(engine: Engine, table: str, unit: int) -> int:
    return len(_rows(engine, f"SELECT 1 FROM {table} WHERE reporting_unit_id = :u", u=unit))


CSC340 = [comp(f"Q{i}", {"8": 4}, level="item") for i in range(1, 8)] + [
    comp("Q8", {"8": 2}, level="item")
]
"""AC-14.3: 30 valid observations across 8 components with N 4, 4, 4, 4, 4, 4, 4 and 2."""


# --- US-12, US-14, AC-17.5: a first manual entry ----------------------------------------------


def test_ac_12_14_17_manual_entry_is_stored_exactly(units: Units, app_engine: Engine) -> None:
    u = units
    body = payload(
        20,
        instr(
            "Oral presentation",
            comp(
                "Overall score",
                {"4": 6, "3": 9, "2": 3},
                max_score="4",
                min_score="1",
                ctype="rubric_total",
                excl={"excused": 1, "missing": 1},
            ),
            name="Oral presentation",
            instrument_type="project",
            assessment_date="2025-10-14",
        ),
        instr(
            "Midterm",
            comp("Total", {"11": 1, "7": 4, "-1": 1, "7.25": 2}),
            comp("Q1", {"2": 5}, max_score="2", level="item"),
        ),
    )
    preview = _ok(_preview(u.teacher, u.one, body, u.h), 200)
    # AC-13.4: per component N, exclusions by reason and the normalized distribution.
    oral = next(i for i in preview["instruments"] if i["key"] == "Oral presentation")
    assert oral["classification"] == "new" and not oral["needs_choice"]
    overall = oral["components"][0]
    assert overall["n"] == 18
    assert overall["exclusions"] == [
        {"reason": "excused", "count": 1},
        {"reason": "missing", "count": 1},
    ]
    # AC-17.1: on a rubric with levels 1 – 4, 3 normalizes to 10/3 (3.33).
    assert overall["distribution"] == [
        {"value": "1.67", "count": 3},
        {"value": "3.33", "count": 9},
        {"value": "5.00", "count": 6},
    ]
    midterm = next(i for i in preview["instruments"] if i["key"] == "Midterm")
    total = next(c for c in midterm["components"] if c["key"] == "Total")
    # AC-17.2: 11/10 counts as 5.00 and is capped; a negative score is floored at 0.00.
    assert (total["capped_count"], total["floored_count"]) == (1, 1)
    assert {"value": "5.00", "count": 1} in total["distribution"]
    assert {"value": "0.00", "count": 1} in total["distribution"]
    assert _count(app_engine, "evidence_version", u.one) == 0  # nothing stored by a preview

    saved = _ok(_commit(u.teacher, u.one, body, u.h), 200)
    assert [i["outcome"] for i in saved["instruments"]] == ["saved", "saved"]

    ev = _evidence(u.teacher, u.one)
    oral_saved = next(i for i in ev["instruments"] if i["key"] == "Oral presentation")
    # AC-12.1, AC-12.4, AC-12.5: separate instrument and component, with name, type, date,
    # source, maximum and the default selection mode.
    assert (oral_saved["instrument_type"], oral_saved["assessment_date"]) == (
        "project",
        "2025-10-14",
    )
    assert (oral_saved["source"], oral_saved["selection_mode"], oral_saved["max_score"]) == (
        "external",
        "total",
        "4",
    )
    ds = oral_saved["components"][0]["datasets"][0]
    # AC-17.5: exact raw values and maxima, valid and excluded counts by reason, the source,
    # the time and the rules applied.
    assert (ds["max_score"], ds["min_score"], ds["n"]) == ("4", "1", 18)
    assert ds["frequencies"] == [
        {"score": "2", "count": 3},
        {"score": "3", "count": 9},
        {"score": "4", "count": 6},
    ]
    assert (ds["file_format"], ds["rules_version"], ds["classification"]) == (
        "manual",
        "M-1.0",
        "new",
    )
    assert ds["saved_at"]
    midterm_saved = next(i for i in ev["instruments"] if i["key"] == "Midterm")
    assert midterm_saved["max_score"] == "10"
    raw = next(c for c in midterm_saved["components"] if c["key"] == "Total")["datasets"][0]
    assert raw["frequencies"][0] == {"score": "-1", "count": 1}  # stored uncapped, unfloored
    assert raw["frequencies"][-1] == {"score": "11", "count": 1}
    assert {"score": "7.25", "count": 2} in raw["frequencies"]
    # AC-14.2: the declaration is stored with the unit, the user and the time.
    assert ev["declaration"]["eligible_count"] == 20 and ev["declaration"]["basis"] == "declared"
    # n_valid equals the sum of the version's frequency counts (database design §5.6).
    for v in _rows(
        app_engine,
        "SELECT ev.n_valid, (SELECT SUM(obs_count) FROM score_frequency f"
        " WHERE f.evidence_version_id = ev.id) AS total FROM evidence_version ev"
        " WHERE ev.reporting_unit_id = :u",
        u=u.one,
    ):
        assert v.n_valid == (v.total or 0)
    # The first evidence starts the assessment (UI design §6.2).
    unit = _ok(_get(u.teacher, f"/api/v1/units/{u.one}"), 200)
    assert unit["status"] == "in_progress" and unit["can_import"]
    # AC-34.1: audited with identifiers only (DB-07): no count or score in the events.
    events = _rows(
        app_engine,
        "SELECT action, new_values, reason FROM audit_event WHERE reporting_unit_id = :u"
        " AND action <> 'section_created'",
        u=u.one,
    )
    actions = sorted(e.action for e in events)
    assert actions == [
        "assessment_started",
        "eligibility_declared",
        "evidence_saved",
        "evidence_saved",
    ]
    for e in events:
        assert e.reason is None
        values = json.loads(e.new_values)
        assert "eligible_count" not in values and "20" not in json.dumps(values)


# --- AC-14.3, AC-14.4, AC-14.5, AC-14.7, AC-15.2: declarations ---------------------------------


def test_ac_14_3_to_14_7_declarations(units: Units, app_engine: Engine) -> None:
    u = units
    csc340 = instr("Final exam", *CSC340)

    def code(count: int | None) -> tuple[int, str | None]:
        r = _commit(u.teacher, u.one, payload(count, csc340), u.h)
        return r.status_code, (r.get_json() or {}).get("code")

    # No declaration: withheld. 3: inconsistent (below the largest N, 4). 4: withheld.
    assert code(None) == (422, "withheld_required")
    r = _commit(u.teacher, u.one, payload(3, csc340), u.h)
    assert r.status_code == 422 and "cannot be lower than the 4 scores" in r.get_json()["detail"]
    assert code(4) == (422, "withheld_required")
    # AC-14.7: the preview shows nothing without an accepted declaration either.
    assert _preview(u.teacher, u.one, payload(None, csc340), u.h).status_code == 422
    assert _preview(u.teacher, u.one, payload(4, csc340), u.h).status_code == 422
    assert _count(app_engine, "evidence_version", u.one) == 0
    assert _count(app_engine, "eligibility_declaration", u.one) == 0
    # 6: retained, with the count of 6 stored; the 30 observations never decide.
    assert code(6) == (200, None)
    assert _evidence(u.teacher, u.one)["declaration"]["eligible_count"] == 6

    # AC-14.4: a component with N = 7 and a declaration of 6 is inconsistent.
    r = _commit(u.other, u.two, payload(6, instr("Quiz", comp("Total", {"5": 7}))), u.other_h)
    assert r.status_code == 422 and "cannot be lower than the 7 scores" in r.get_json()["detail"]
    # The declaration is the unit's: not lower than the N already saved for another of its
    # instruments either.
    _ok(_commit(u.other, u.two, payload(10, instr("Lab", comp("Total", {"5": 8}))), u.other_h), 200)
    r = _commit(u.other, u.two, payload(7, instr("Quiz", comp("Total", {"5": 6}))), u.other_h)
    assert r.status_code == 422 and "already saved for Total" in r.get_json()["detail"]


def test_ac_15_2_students_not_observations(units: Units) -> None:
    """CSC 320-01: 10 eligible students and 4 valid observations are retained, count 10."""
    u = units
    _ok(_commit(u.teacher, u.one, payload(10, instr("Lab", comp("Total", {"6": 4}))), u.h), 200)
    ev = _evidence(u.teacher, u.one)
    assert ev["declaration"]["eligible_count"] == 10
    assert ev["instruments"][0]["components"][0]["datasets"][0]["n"] == 4


def test_ac_15_1_and_15_4_withheld_record(
    units: Units, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    """CSC 499 withheld with its record; the other sections' evidence retained (AC-15.4,
    I-5 part). The PLO result and the report statement are I-7."""
    u, w = units, units.w
    retained = {}
    for number, n in (("03", 40), ("04", 12), ("05", 4)):
        c, h, uid = _teacher(app, make_user)
        s = _ok(
            _post(
                w.admin,
                f"/api/v1/courses/{w.course}/sections",
                {"term_id": w.fall["id"], "section_number": number, "instructor_ids": [uid]},
                w.h,
            )
        )
        count = max(n, 10)
        _ok(
            _commit(
                c, s["reporting_unit_id"], payload(count, instr("Exam", comp("Total", {"8": n}))), h
            ),
            200,
        )
        retained[s["reporting_unit_id"]] = n
    # CSC 499-01, one eligible student: the browser sends only the withheld notice.
    before = _rows(app_engine, "SELECT UTC_TIMESTAMP(6) AS now_at")[0].now_at
    r = _post(
        u.teacher,
        f"/api/v1/units/{u.one}/withheld",
        {"instrument_names": ["Exam", " Exam ", "Lab"]},
        u.h,
    )
    record_id = _ok(r)["id"]
    ev = _evidence(u.teacher, u.one)
    assert ev["instruments"] == [] and ev["declaration"] is None
    (record,) = ev["withheld"]
    assert (record["id"], record["reason"], record["instrument_names"]) == (
        record_id,
        "fewer_than_5",
        ["Exam", "Lab"],
    )
    assert record["recorded_by"] == "Synthetic User"
    row = _rows(
        app_engine,
        "SELECT recorded_by, recorded_at FROM withheld_record WHERE id = :i",
        i=record_id,
    )[0]
    assert row.recorded_by == u.teacher_id and row.recorded_at >= before
    # No evidence row of any kind for the withheld section, and none removed elsewhere.
    for table in (
        "evidence_version",
        "evidence_dataset",
        "evidence_submission",
        "eligibility_declaration",
        "instrument",
    ):
        assert _count(app_engine, table, u.one) == 0
    for unit, n in retained.items():
        assert (
            _rows(
                app_engine,
                "SELECT n_valid FROM evidence_version WHERE reporting_unit_id = :u",
                u=unit,
            )[0].n_valid
            == n
        )
    assert [e.action for e in _events(app_engine, "withheld_record", record_id)] == [
        "evidence_withheld"
    ]
    # A notice for a unit that already keeps evidence is the BR-R08 correction (I-10).
    unit = next(iter(retained))
    r = _post(w.admin, f"/api/v1/units/{unit}/withheld", {"instrument_names": ["Exam"]}, w.h)
    assert r.status_code == 409 and _count(app_engine, "withheld_record", unit) == 0


# --- AC-16.1, AC-16.2: duplicates, revisions and administrations -------------------------------


def test_ac_16_1_16_2_reimport(units: Units, app_engine: Engine) -> None:
    u = units
    first = payload(
        12,
        instr(
            "Exam",
            comp("Total", {"8": 6, "6": 4}),
            comp("Q1", {"1": 10}, max_score="2", level="item"),
        ),
    )
    _ok(_commit(u.teacher, u.one, first, u.h), 200)
    versions = _count(app_engine, "evidence_version", u.one)

    # AC-16.1: an exact duplicate is detected and adds nothing, whatever the input route and
    # the order of the scores (AC-13.3).
    shuffled = json.loads(json.dumps(first))
    shuffled["file_format"] = "standard_csv"
    shuffled["instruments"][0]["components"].reverse()
    shuffled["instruments"][0]["components"][1]["frequencies"].reverse()
    shuffled["instruments"][0]["name"] = "Exam (renamed)"
    p = _ok(_preview(u.teacher, u.one, shuffled, u.h), 200)
    assert p["instruments"][0]["classification"] == "duplicate"
    r = _ok(_commit(u.teacher, u.one, shuffled, u.h), 200)
    assert r["instruments"][0]["outcome"] == "unchanged"
    assert _count(app_engine, "evidence_version", u.one) == versions
    assert _count(app_engine, "evidence_submission", u.one) == 1

    # AC-16.2: a changed file proposes a revision; nothing is saved until the user chooses.
    regraded = payload(
        12,
        instr(
            "Exam",
            comp("Total", {"8": 7, "6": 3}),
            comp("Q1", {"1": 10}, max_score="2", level="item"),
        ),
    )
    p = _ok(_preview(u.teacher, u.one, regraded, u.h), 200)["instruments"][0]
    assert (p["classification"], p["groups"], p["rescored"], p["needs_choice"]) == (
        "score_revision",
        ["scores"],
        ["Total"],
        True,
    )
    r = _commit(u.teacher, u.one, regraded, u.h)
    assert r.status_code == 409 and "Exam" in r.get_json()["detail"]
    assert _count(app_engine, "evidence_version", u.one) == versions
    # Replace: a new version of the changed component replaces the old in current use.
    regraded["instruments"][0]["on_change"] = "replace"
    _ok(_commit(u.teacher, u.one, regraded, u.h), 200)
    ev = _evidence(u.teacher, u.one)["instruments"][0]
    total = next(c for c in ev["components"] if c["key"] == "Total")
    (current,) = total["datasets"]
    assert (current["version_no"], current["classification"]) == (2, "score_revision")
    assert current["frequencies"] == [{"score": "6", "count": 3}, {"score": "8", "count": 7}]
    q1 = next(c for c in ev["components"] if c["key"] == "Q1")["datasets"][0]
    assert q1["version_no"] == 1  # unchanged components keep their version
    history = _ok(
        _get(u.teacher, f"/api/v1/units/{u.one}/datasets/{current['dataset_id']}/versions"), 200
    )
    assert [v["version_no"] for v in history] == [2, 1]

    # A separate administration only when the user declares it (AC-16.2).
    again = payload(
        12,
        instr(
            "Exam",
            comp("Total", {"9": 10}),
            comp("Q1", {"2": 10}, max_score="2", level="item"),
            on_change="new_administration",
        ),
    )
    r = _ok(_commit(u.teacher, u.one, again, u.h), 200)["instruments"][0]
    assert r["administration_no"] == 2
    ev = _evidence(u.teacher, u.one)["instruments"][0]
    total = next(c for c in ev["components"] if c["key"] == "Total")
    assert [(d["administration_no"], d["version_no"]) for d in total["datasets"]] == [
        (1, 2),
        (2, 1),
    ]
    sub = _rows(
        app_engine,
        "SELECT classification FROM evidence_submission WHERE reporting_unit_id = :u"
        " ORDER BY id DESC",
        u=u.one,
    )
    assert sub[0].classification == "new_administration"


def test_i5_001_earlier_administrations_bound_the_declaration(
    units: Units, app_engine: Engine
) -> None:
    """Review finding I5-001: a declaration may not fall below the N of an earlier
    administration that stays current, whether the new write adds an administration or
    replaces the latest one (AC-14.4)."""
    u = units
    eight = {"5": 4, "7": 4}
    six = {"5": 3, "7": 3}
    _ok(_commit(u.teacher, u.one, payload(8, instr("Exam", comp("Total", eight))), u.h), 200)
    declarations = _count(app_engine, "eligibility_declaration", u.one)
    versions = _count(app_engine, "evidence_version", u.one)

    # The review's example: a second administration with N 6 and a declaration of 6.
    second = payload(6, instr("Exam", comp("Total", six), on_change="new_administration"))
    r = _commit(u.teacher, u.one, second, u.h)
    assert r.status_code == 422, r.get_json()
    assert "cannot be lower than the 8 scores already saved for Total" in str(r.get_json())
    assert _count(app_engine, "evidence_version", u.one) == versions
    assert _count(app_engine, "eligibility_declaration", u.one) == declarations
    # The same check refuses the preview when the choice is already in the payload.
    assert _preview(u.teacher, u.one, second, u.h).status_code == 422
    # A preview sent before the user chooses is checked as a replacement, which is allowed
    # (the regraded 6 supersedes the 8); the save then checks the actual choice.
    undecided = payload(6, instr("Exam", comp("Total", six)))
    _ok(_preview(u.teacher, u.one, undecided, u.h), 200)
    # A replacement of the only administration may lower the count.
    undecided["instruments"][0]["on_change"] = "replace"
    _ok(_commit(u.teacher, u.one, undecided, u.h), 200)

    # Now two administrations: 6 (administration 1, replaced) and 8 (administration 2).
    _ok(
        _commit(
            u.teacher,
            u.one,
            payload(8, instr("Exam", comp("Total", eight), on_change="new_administration")),
            u.h,
        ),
        200,
    )
    # Replacing administration 2 with N 6 may not lower the count below administration 1's
    # retained N either way round: here administration 1 has 6, so 6 is accepted ...
    _ok(
        _commit(
            u.teacher,
            u.one,
            payload(6, instr("Exam", comp("Total", six), on_change="replace")),
            u.h,
        ),
        200,
    )
    # ... and a new administration of 5 with a declaration of 5 is refused by the 6s.
    r = _commit(
        u.teacher,
        u.one,
        payload(5, instr("Exam", comp("Total", {"5": 5}), on_change="new_administration")),
        u.h,
    )
    assert r.status_code == 422
    assert "6 scores already saved for Total (administration" in str(r.get_json())


def test_i5_001_replacing_the_latest_keeps_earlier_administrations_binding(
    units: Units,
) -> None:
    """Administration 1 has N 8; replacing administration 2 with N 6 and a declaration of
    6 would leave the 8 current, so it is refused (I5-001)."""
    u = units
    eight = {"5": 4, "7": 4}
    _ok(_commit(u.teacher, u.one, payload(8, instr("Exam", comp("Total", eight))), u.h), 200)
    _ok(
        _commit(
            u.teacher,
            u.one,
            payload(8, instr("Exam", comp("Total", {"6": 8}), on_change="new_administration")),
            u.h,
        ),
        200,
    )
    r = _commit(
        u.teacher,
        u.one,
        payload(6, instr("Exam", comp("Total", {"6": 6}), on_change="replace")),
        u.h,
    )
    assert r.status_code == 422
    assert "8 scores already saved for Total (administration 1)" in str(r.get_json())


def test_i5_002_declared_administration_with_identical_scores(
    units: Units, app_engine: Engine
) -> None:
    """Owner decision on review finding I5-002: an explicit new-administration declaration
    overrides the duplicate check; a repeated import without it is still a duplicate."""
    u = units
    body = payload(10, instr("Quiz", comp("Total", {"6": 4, "9": 6})))
    _ok(_commit(u.teacher, u.one, body, u.h), 200)
    # Without the declaration: a duplicate, nothing added (AC-16.1).
    p = _ok(_preview(u.teacher, u.one, body, u.h), 200)["instruments"][0]
    assert (p["classification"], p["needs_choice"]) == ("duplicate", False)
    assert _ok(_commit(u.teacher, u.one, body, u.h), 200)["instruments"][0]["outcome"] == (
        "unchanged"
    )
    assert _count(app_engine, "evidence_submission", u.one) == 1

    # With the declaration: administration 2, with the same scores.
    declared = json.loads(json.dumps(body))
    declared["instruments"][0]["on_change"] = "new_administration"
    p = _ok(_preview(u.teacher, u.one, declared, u.h), 200)["instruments"][0]
    assert p["classification"] == "new_administration"
    r = _ok(_commit(u.teacher, u.one, declared, u.h), 200)["instruments"][0]
    assert (r["outcome"], r["administration_no"], r["classification"]) == (
        "saved",
        2,
        "new_administration",
    )
    total = _evidence(u.teacher, u.one)["instruments"][0]["components"][0]
    assert [(d["administration_no"], d["n"]) for d in total["datasets"]] == [(1, 10), (2, 10)]
    sub = _rows(
        app_engine,
        "SELECT classification FROM evidence_submission WHERE reporting_unit_id = :u"
        " ORDER BY id DESC",
        u=u.one,
    )
    assert [s.classification for s in sub] == ["new_administration", "new"]
    audit = _rows(
        app_engine,
        "SELECT new_values FROM audit_event WHERE action = 'evidence_saved'"
        " AND reporting_unit_id = :u ORDER BY id DESC LIMIT 1",
        u=u.one,
    )
    assert '"new_administration"' in str(audit[0].new_values)

    # Repeating the same file again without the declaration is a duplicate of the latest.
    assert _ok(_commit(u.teacher, u.one, body, u.h), 200)["instruments"][0]["outcome"] == (
        "unchanged"
    )
    assert _count(app_engine, "evidence_submission", u.one) == 2


def test_definition_revision_replacement_and_eligibility(units: Units, app_engine: Engine) -> None:
    u = units
    base = payload(
        10,
        instr(
            "Rubric",
            comp("Total", {"2": 6}, max_score="5"),
            comp("Crit A", {"1": 6}, max_score="2", level="item", ctype="rubric_criterion"),
        ),
    )
    _ok(_commit(u.teacher, u.one, base, u.h), 200)
    # Architecture §9: a rubric minimum changed from 0 to 1 (raw 2, maximum 5: 2.00 → 1.25)
    # is a definition revision, never a duplicate.
    rescaled = payload(
        10,
        instr(
            "Rubric",
            comp("Total", {"2": 6}, max_score="5", min_score="1"),
            comp("Crit A", {"1": 6}, max_score="2", level="item", ctype="rubric_criterion"),
            on_change="replace",
        ),
    )
    p = _ok(_preview(u.teacher, u.one, rescaled, u.h), 200)["instruments"][0]
    assert (p["classification"], p["rescaled"]) == ("definition_revision", ["Total"])
    shown = next(c for c in p["components"] if c["key"] == "Total")
    assert shown["distribution"] == [{"value": "1.25", "count": 6}]
    _ok(_commit(u.teacher, u.one, rescaled, u.h), 200)
    total = next(
        c
        for c in _evidence(u.teacher, u.one)["instruments"][0]["components"]
        if c["key"] == "Total"
    )
    assert (total["datasets"][0]["version_no"], total["datasets"][0]["min_score"]) == (2, "1")

    # A component whose level changes is retired and replaced (DB-11), never changed in place.
    relevel = payload(
        10,
        instr(
            "Rubric",
            comp("Total", {"2": 6}, max_score="5", min_score="1"),
            comp("Crit A", {"1": 6}, max_score="2", level="total", ctype="score"),
            on_change="replace",
        ),
    )
    p = _ok(_preview(u.teacher, u.one, relevel, u.h), 200)["instruments"][0]
    assert p["reclassified"] == ["Crit A"]
    _ok(_commit(u.teacher, u.one, relevel, u.h), 200)
    rows = _rows(
        app_engine,
        "SELECT id, level, retired_at, replaces_component_id FROM component"
        " WHERE reporting_unit_id = :u AND component_key = 'Crit A' ORDER BY id",
        u=u.one,
    )
    assert [(r.level, r.retired_at is not None) for r in rows] == [("item", True), ("total", False)]
    assert rows[1].replaces_component_id == rows[0].id
    # A component left out of a replacement is removed (retired), and listed first.
    dropped = payload(
        10,
        instr("Rubric", comp("Total", {"2": 6}, max_score="5", min_score="1"), on_change="replace"),
    )
    assert _ok(_preview(u.teacher, u.one, dropped, u.h), 200)["instruments"][0]["removed"] == [
        "Crit A"
    ]
    _ok(_commit(u.teacher, u.one, dropped, u.h), 200)
    assert [c["key"] for c in _evidence(u.teacher, u.one)["instruments"][0]["components"]] == [
        "Total"
    ]

    # Only the count differs: an eligibility correction, a new declaration version, and no
    # new evidence version (architecture §9).
    versions = _count(app_engine, "evidence_version", u.one)
    corrected = payload(11, instr("Rubric", comp("Total", {"2": 6}, max_score="5", min_score="1")))
    p = _ok(_preview(u.teacher, u.one, corrected, u.h), 200)["instruments"][0]
    assert (p["classification"], p["needs_choice"]) == ("eligibility_correction", True)
    _ok(_commit(u.teacher, u.one, corrected, u.h), 200)
    assert _count(app_engine, "evidence_version", u.one) == versions
    decl = _evidence(u.teacher, u.one)["declaration"]
    assert (decl["version_no"], decl["eligible_count"]) == (2, 11)
    # The evidence type affects results: a new instrument version (AC-12.3).
    indirect = payload(
        11,
        instr(
            "Rubric",
            comp("Total", {"2": 6}, max_score="5", min_score="1"),
            evidence_type="indirect",
            on_change="replace",
        ),
    )
    _ok(_commit(u.teacher, u.one, indirect, u.h), 200)
    inst = _evidence(u.teacher, u.one)["instruments"][0]
    assert (inst["version_no"], inst["evidence_type"]) == (2, "indirect")


def test_ac_17_3_non_assessable_and_payload_rules(units: Units, app_engine: Engine) -> None:
    u = units
    bad = [
        (comp("Total", {"1": 5}, max_score="0"), "not assessable"),
        (comp("Total", {"1": 5}, max_score="4", min_score="4"), "not assessable"),
        (comp("Total", {"1": 5}, max_score="ten"), "must be a number"),
        ({**comp("Total", {"11": 5}), "capped_count": 0}, "do not match"),
        (comp("Total", {"1": 5}, ctype="question"), "cannot be a question"),
    ]
    for component, message in bad:
        r = _commit(u.teacher, u.one, payload(10, instr("Exam", component)), u.h)
        assert r.status_code == 422 and message in r.get_json()["detail"], r.get_json()
    twice = payload(
        10, instr("Exam", comp("Total", {"1": 5})), instr(" exam ", comp("Total", {"1": 5}))
    )
    assert _commit(u.teacher, u.one, twice, u.h).status_code == 422
    assert _count(app_engine, "evidence_version", u.one) == 0


# --- AC-03.1 and the permission matrix --------------------------------------------------------


def test_ac_03_1_another_sections_evidence_is_refused(
    units: Units, app: Flask, sign_in_as: Any
) -> None:
    u = units
    _ok(
        _commit(u.other, u.two, payload(10, instr("Exam", comp("Total", {"8": 6}))), u.other_h), 200
    )
    body = payload(10, instr("Exam", comp("Total", {"8": 6})))
    missing = 999_999_999
    for path, method in (
        (f"/api/v1/units/{u.two}", "get"),
        (f"/api/v1/units/{u.two}/evidence", "get"),
        (f"/api/v1/units/{u.two}/evidence/preview", "post"),
        (f"/api/v1/units/{u.two}/evidence", "post"),
        (f"/api/v1/units/{u.two}/withheld", "post"),
    ):
        if method == "get":
            r, absent = (
                _get(u.teacher, path),
                _get(u.teacher, path.replace(str(u.two), str(missing))),
            )
        else:
            data = {"instrument_names": ["X"]} if path.endswith("withheld") else body
            r = _post(u.teacher, path, data, u.h)
            absent = _post(u.teacher, path.replace(str(u.two), str(missing)), data, u.h)
        assert r.status_code == 403, path
        # Nothing about the section is disclosed: the refusal matches a section that does not exist.
        assert r.get_json()["detail"] == absent.get_json()["detail"]
        assert absent.status_code == 403
    assert all(unit["id"] != u.two for unit in _ok(_get(u.teacher, "/api/v1/assessments"), 200))

    # Directors do not import evidence; a Director over the responsible program reads it (R),
    # a read-only Director does not; an Administrator may correct it (audited).
    w = u.w
    course = _ok(_get(w.admin, f"/api/v1/courses/{w.course}"), 200)
    _ok(
        w.admin.put(
            f"/api/v1/courses/{w.course}/responsible-program",
            json={"program_id": w.cs},
            headers={**w.h, "If-Match": str(course["version"])},
            base_url=HTTPS,
        ),
        200,
    )
    director, dh = w.director(app, sign_in_as, w.cs)
    assert _get(director, f"/api/v1/units/{u.two}/evidence").status_code == 200
    assert not _ok(_get(director, f"/api/v1/units/{u.two}"), 200)["can_import"]
    assert _commit(director, u.two, body, dh).status_code == 403
    reader, _ = w.director(app, sign_in_as, w.cs, access="read")
    assert _get(reader, f"/api/v1/units/{u.two}/evidence").status_code == 403
    assert (
        _commit(w.admin, u.two, payload(10, instr("Lab", comp("Total", {"8": 6}))), w.h).status_code
        == 200
    )


def test_assessments_list_and_workflow_states(units: Units, app_engine: Engine) -> None:
    u, w = units, units.w
    group = _ok(
        _post(
            w.admin,
            "/api/v1/section-groups",
            {"label": "Combined shell", "section_ids": [u.section_one, u.section_two]},
            w.h,
        )
    )
    group_unit = _rows(
        app_engine, "SELECT id FROM reporting_unit WHERE section_group_id = :g", g=group["id"]
    )[0].id
    group = {**group, "reporting_unit_id": group_unit}
    mine = _ok(_get(u.teacher, "/api/v1/assessments"), 200)
    labels = {m["label"] for m in mine}
    # A group's instructors are its sections' instructors (DB-04).
    assert {m["id"] for m in mine} == {u.one, group["reporting_unit_id"]}
    assert any(label.endswith("-01") for label in labels)
    assert _get(u.other, f"/api/v1/units/{group['reporting_unit_id']}/evidence").status_code == 200
    # Not required: no evidence until a Director makes it required again.
    _ok(
        _post(
            w.admin,
            f"/api/v1/sections/{u.section_one}/required",
            {"required": False, "reason": "Synthetic reason"},
            w.h,
        ),
        200,
    )
    r = _commit(u.teacher, u.one, payload(10, instr("Exam", comp("Total", {"8": 6}))), u.h)
    assert r.status_code == 409 and "not required" in r.get_json()["detail"]
    assert (
        _post(
            u.teacher, f"/api/v1/units/{u.one}/withheld", {"instrument_names": ["Exam"]}, u.h
        ).status_code
        == 409
    )
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE unit_assessment SET status = 'submitted' WHERE reporting_unit_id = :u"),
            {"u": u.two},
        )
    r = _commit(u.other, u.two, payload(10, instr("Exam", comp("Total", {"8": 6}))), u.other_h)
    assert r.status_code == 409 and "submitted" in r.get_json()["detail"]


# --- Server safeguards and privacy (plan §10.2a; AC-13.3, AC-13.7, AC-13.11, AC-13.12) ---------

SEED = "7.3141"
"""A distinctive synthetic score value (AC-13.12)."""


def _dump_and_search(engine: Engine, needle: str) -> list[str]:
    """A logical dump of every table, written by the test harness to a temporary file and
    searched there (plan §10.2a: the backup container arrives in I-10), then removed."""
    hits: list[str] = []
    with (
        engine.connect() as conn,
        tempfile.NamedTemporaryFile("w+", suffix=".dump", delete=False) as f,
    ):
        for table, kind in conn.execute(text("SHOW FULL TABLES")).all():
            if kind != "BASE TABLE":
                continue
            for row in conn.execute(text(f"SELECT * FROM `{table}`")).all():
                f.write(f"{table}\t{json.dumps([str(v) for v in row])}\n")
        path = f.name
    try:
        with open(path, encoding="utf-8") as dump:
            hits = [line.split("\t", 1)[0] for line in dump if needle in line]
    finally:
        os.unlink(path)
    return hits


def _new_temp_files_containing(since: float, needle: str) -> list[str]:
    found = []
    root = tempfile.gettempdir()
    for entry in os.scandir(root):
        try:
            if entry.is_file(follow_symlinks=False) and entry.stat().st_mtime >= since:
                with open(entry.path, "rb") as fh:
                    if needle.encode() in fh.read(5_000_000):
                        found.append(entry.path)
        except OSError:
            continue
    return found


def test_privacy_server_safeguards_and_seeded_value(
    units: Units, app: Flask, app_engine: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    u = units
    started = time.time()
    seeded = instr("Seeded quiz", comp("Total", {SEED: 3, "9": 1}))
    # No file-upload endpoint exists (AC-13.11).
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api/"):
            continue
        assert "upload" not in rule.rule and "file" not in rule.rule
    r = u.teacher.post(
        f"/api/v1/units/{u.one}/evidence",
        data={"file": (io.BytesIO(b"score\n" + SEED.encode()), "scores.csv")},
        headers=u.h,
        base_url=HTTPS,
        content_type="multipart/form-data",
    )
    assert r.status_code in (415, 422)
    # Unknown fields are refused, not ignored, and their names are not echoed.
    smuggled = payload(10, {**seeded, "student_names": ["Synthetic Student"]})
    r = _commit(u.teacher, u.one, smuggled, u.h)
    assert r.status_code == 422 and "student_names" not in r.get_data(as_text=True)
    smuggled = json.loads(json.dumps(payload(10, seeded)))
    smuggled["instruments"][0]["components"][0]["frequencies"][0]["student_id"] = "S-000123"
    r = _commit(u.teacher, u.one, smuggled, u.h)
    assert r.status_code == 422 and "student_id" not in r.get_data(as_text=True)
    # AC-13.12 case 3: an anonymous upload with no declaration, seeded with a distinctive
    # value. Refused before anything is written, then recorded as withheld by its notice.
    for body in (payload(None, seeded), payload(4, seeded)):
        for send in (_preview, _commit):
            r = send(u.teacher, u.one, body, u.h)
            assert r.status_code == 422 and SEED not in r.get_data(as_text=True)
    # Component N above the declaration is refused (AC-14.4).
    assert _commit(u.teacher, u.one, payload(3, seeded), u.h).status_code == 422
    _ok(
        _post(
            u.teacher, f"/api/v1/units/{u.one}/withheld", {"instrument_names": ["Seeded quiz"]}, u.h
        )
    )
    # Afterwards: no seeded value in any table (including the audit log), the logs or a
    # temporary file, and no evidence row for the unit.
    assert _dump_and_search(app_engine, SEED) == []
    out = capsys.readouterr()
    assert SEED not in out.out and SEED not in out.err
    assert '"route": "/api/v1/units/<int:unit_id>/evidence"' in out.out  # the access log ran
    assert _new_temp_files_containing(started, SEED) == []
    assert _count(app_engine, "evidence_version", u.one) == 0
    # A retained import's values are in the evidence tables only, never in the audit log or
    # the logs (AC-13.7; DB-07).
    _ok(_commit(u.other, u.two, payload(10, seeded), u.other_h), 200)
    assert set(_dump_and_search(app_engine, SEED)) == {"score_frequency"}
    out = capsys.readouterr()
    assert SEED not in out.out and SEED not in out.err


def test_ac_13_10_manual_and_standard_csv_are_equivalent(units: Units, app_engine: Engine) -> None:
    """The same synthetic evidence entered by hand and through the standardized CSV gives
    identical stored distributions and metadata, apart from the recorded source."""
    u = units
    body = payload(
        15,
        instr(
            "Exam",
            comp("Total", {"8": 6, "7.5": 4}, excl={"missing": 2}),
            comp("Q1", {"1": 9, "0": 1}, max_score="1", level="item"),
        ),
    )
    _ok(_commit(u.teacher, u.one, body, u.h), 200)
    _ok(_commit(u.other, u.two, {**body, "file_format": "standard_csv"}, u.other_h), 200)

    def strip(ev: dict[str, Any]) -> dict[str, Any]:
        for i in ev["instruments"]:
            i.pop("id")
            for c in i["components"]:
                c.pop("id")
                for d in c["datasets"]:
                    for k in ("dataset_id", "saved_at", "file_format"):
                        d.pop(k)
        ev["declaration"].pop("declared_at")
        ev["declaration"].pop("declared_by")
        return ev

    one, two = _evidence(u.teacher, u.one), _evidence(u.other, u.two)
    formats = {
        d["file_format"]
        for e in (one, two)
        for i in e["instruments"]
        for c in i["components"]
        for d in c["datasets"]
    }
    assert formats == {"manual", "standard_csv"}
    assert strip(one) == strip(two)
    fps = _rows(
        app_engine,
        "SELECT fingerprint FROM evidence_submission WHERE reporting_unit_id IN (:a, :b)",
        a=u.one,
        b=u.two,
    )
    assert len({bytes(r.fingerprint) for r in fps}) == 1  # computed from sanitized data only


# --- The fingerprint marking (architecture §9) --------------------------------------------------


def _paths(schema: Any, prefix: str = "") -> set[str]:
    out = set()
    for name, f in schema.fields.items():
        path = f"{prefix}{name}"
        out.add(path)
        assert "fingerprint" in f.metadata, f"{path} has no fingerprint marking"
        assert f.metadata["fingerprint"] == pl.FINGERPRINT_FIELDS.get(path), path
        inner = f.inner if isinstance(f, mf.List) else f
        if isinstance(inner, mf.Nested):
            sep = "[]." if isinstance(f, mf.List) else "."
            out |= _paths(inner.schema, f"{path}{sep}")
    return out


def test_every_payload_field_is_marked_for_the_fingerprint() -> None:
    assert _paths(EvidencePayload()) == set(pl.FINGERPRINT_FIELDS)


def test_included_fields_change_the_fingerprint_and_excluded_do_not() -> None:
    def fp(body: dict[str, Any]) -> bytes:
        p = pl.build(EvidencePayload().load(body))
        return pl.fingerprint(p, p.instruments[0])

    def base() -> dict[str, Any]:
        return payload(
            10,
            instr(
                "Exam",
                comp("Total", {"8": 6}, excl={"missing": 1}),
                name="Exam",
                assessment_date="2025-10-01",
            ),
        )

    original = fp(base())
    excluded = [
        lambda b: b.update(file_format="standard_csv"),
        lambda b: b["instruments"][0].update(name="Renamed"),
        lambda b: b["instruments"][0].update(instrument_type="quiz"),
        lambda b: b["instruments"][0].update(assessment_date="2025-10-02"),
        lambda b: b["instruments"][0].update(on_change="replace"),
        lambda b: b["instruments"][0]["components"][0].update(title="Renamed"),
        lambda b: b["instruments"][0].update(key=" exam "),  # same key, compared as stored
    ]
    included = [
        lambda b: b["eligibility"].update(count=11),
        lambda b: b["instruments"][0].update(evidence_type="indirect"),
        lambda b: b["instruments"][0].update(group_graded=True),
        lambda b: b["instruments"][0].update(key="Exam 2"),
        lambda b: b["instruments"][0]["components"][0].update(key="Total 2"),
        lambda b: b["instruments"][0]["components"][0].update(max_score="9"),
        lambda b: b["instruments"][0]["components"][0].update(min_score="1"),
        lambda b: b["instruments"][0]["components"][0].update(component_type="rubric_total"),
        lambda b: b["instruments"][0]["components"][0]["frequencies"][0].update(count=5),
        lambda b: b["instruments"][0]["components"][0]["frequencies"][0].update(score="7"),
        lambda b: b["instruments"][0]["components"][0]["exclusions"][0].update(reason="excused"),
        lambda b: b["instruments"][0]["components"][0]["exclusions"][0].update(count=2),
    ]
    for change in excluded:
        body = base()
        change(body)
        assert fp(body) == original
    for change in included:
        body = base()
        change(body)
        assert fp(body) != original
    # 8 and 8.000 are the same raw score.
    body = base()
    body["instruments"][0]["components"][0]["frequencies"][0]["score"] = "8.000"
    assert fp(body) == original


def test_ac_17_4_r02_tally_through_the_server(units: Units) -> None:
    """AC-17.4 (I-5 part, D-117): the adapters' tally of the R-02 example, previewed and
    stored as sent: N 28, the 0 – 5 distribution and the exclusions by reason."""
    u = units
    tallied = comp(
        "Total",
        {"10": 8, "8": 10, "6": 7, "0": 3},
        excl={"test_student": 1, "withdrawn": 1, "excused": 1, "missing": 1, "ungraded": 1},
    )
    body = payload(30, instr("Assignment", tallied, instrument_type="assignment"))
    shown = _ok(_preview(u.teacher, u.one, body, u.h), 200)["instruments"][0]["components"][0]
    assert shown["n"] == 28
    assert shown["distribution"] == [
        {"value": "0.00", "count": 3},
        {"value": "3.00", "count": 7},
        {"value": "4.00", "count": 10},
        {"value": "5.00", "count": 8},
    ]
    assert [e["reason"] for e in shown["exclusions"]] == [
        "excused",
        "missing",
        "test_student",
        "ungraded",
        "withdrawn",
    ]
    _ok(_commit(u.teacher, u.one, body, u.h), 200)
    saved = _evidence(u.teacher, u.one)["instruments"][0]["components"][0]["datasets"][0]
    assert saved["n"] == 28 and len(saved["exclusions"]) == 5
