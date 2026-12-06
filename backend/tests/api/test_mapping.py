"""I-6: component→CLO mapping, the selection mode, copying mappings, the validation
checklist and the preliminary section preview (AC-18.1 – AC-18.3, AC-19.1, AC-19.2, AC-20.1;
the BR-R03 consistency query). Synthetic data only."""

from __future__ import annotations

from typing import Any

from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from tests.api.curriculum_world import HTTPS, _clo, _get, _ok, _post
from tests.api.evidence_world import Units
from tests.api.test_evidence import _commit, _rows, comp, instr, payload


def _put(c: FlaskClient, path: str, body: Any, h: dict[str, str]) -> Any:
    return c.put(path, json=body, headers=h, base_url=HTTPS)


def _grid(c: FlaskClient, unit: int) -> Any:
    return _ok(_get(c, f"/api/v1/units/{unit}/mappings"), 200)


def _ids(grid: Any) -> tuple[dict[str, int], dict[tuple[str, str], int], dict[str, int]]:
    """Instrument ids by name, component ids by (instrument, title), CLO ids by code."""
    instruments = {i["name"]: i["id"] for i in grid["instruments"]}
    components = {
        (i["name"], c["title"]): c["id"] for i in grid["instruments"] for c in i["components"]
    }
    return instruments, components, {c["code"]: c["clo_id"] for c in grid["clos"]}


def _map(c: FlaskClient, h: dict[str, str], unit: int, component: int, clo: int, on=True) -> Any:
    return _put(
        c,
        f"/api/v1/units/{unit}/mappings",
        {"component_id": component, "clo_id": clo, "mapped": on},
        h,
    )


def _mode(c: FlaskClient, h: dict[str, str], unit: int, instrument: int, mode: str, confirm=True):
    return _put(
        c,
        f"/api/v1/units/{unit}/instruments/{instrument}/mode",
        {"selection_mode": mode, "confirm": confirm},
        h,
    )


def _clos(u: Units, *codes: str) -> None:
    for code in codes:
        _clo(u.w, u.w.admin, u.w.h, code)


def _consistency(engine: Engine) -> list[Any]:
    """The BR-R03 consistency query (database design §5.7; plan §6.2): an instrument whose
    active mappings break its selection mode, or map more than one total."""
    with engine.connect() as conn:
        return list(
            conn.execute(
                text(
                    "SELECT c.instrument_id FROM component_clo_mapping m"
                    " JOIN component_clo_mapping_version v ON v.mapping_id = m.id"
                    "  AND v.version_no = (SELECT MAX(x.version_no)"
                    "  FROM component_clo_mapping_version x WHERE x.mapping_id = m.id)"
                    " JOIN component c ON c.id = m.component_id"
                    " JOIN instrument_version iv ON iv.instrument_id = c.instrument_id"
                    "  AND iv.version_no = (SELECT MAX(y.version_no) FROM instrument_version y"
                    "  WHERE y.instrument_id = c.instrument_id)"
                    " WHERE v.active = 1 GROUP BY c.instrument_id, iv.selection_mode"
                    " HAVING SUM(c.level <> IF(iv.selection_mode = 'total', 'total', 'item')) > 0"
                    "  OR (iv.selection_mode = 'total' AND COUNT(DISTINCT c.id) > 1)"
                )
            ).all()
        )


EXAM = instr(
    "Exam",
    comp("Total", {"8": 6, "6": 4}),
    comp("Q1", {"2": 5, "1": 5}, max_score="2", level="item"),
    comp("Q2", {"2": 10}, max_score="2", level="item"),
)


def test_ac_18_1_and_18_3_the_mode_decides_what_can_be_mapped(
    units: Units, app_engine: Engine
) -> None:
    u = units
    _clos(u, "CLO 1", "CLO 2")
    _ok(_commit(u.teacher, u.one, payload(12, EXAM), u.h), 200)
    grid = _grid(u.teacher, u.one)
    _, comps, clos = _ids(grid)
    exam = grid["instruments"][0]
    # A new instrument with a total starts in Total mode (UI design §6.1).
    assert exam["selection_mode"] == "total"
    assert [c["title"] for c in exam["components"]] == ["Total", "Q1", "Q2"]

    # AC-18.3: one component to several CLOs.
    total = comps[("Exam", "Total")]
    assert _ok(_map(u.teacher, u.h, u.one, total, clos["CLO 1"]), 200) == {
        "changed": True,
        "mapped": True,
    }
    _ok(_map(u.teacher, u.h, u.one, total, clos["CLO 2"]), 200)
    # Saving the same state again adds nothing.
    assert not _ok(_map(u.teacher, u.h, u.one, total, clos["CLO 2"]), 200)["changed"]

    # AC-18.1: in Total mode an item is refused, and the message names the mode.
    r = _map(u.teacher, u.h, u.one, comps[("Exam", "Q1")], clos["CLO 1"])
    assert r.status_code == 409
    assert "total score (total mode)" in r.get_json()["detail"]
    assert _grid(u.teacher, u.one)["coverage"] == [
        {"clo_id": clos["CLO 1"], "mapped": True},
        {"clo_id": clos["CLO 2"], "mapped": True},
    ]

    # Only one total of an instrument may be mapped (BR-R03).
    _ok(
        _commit(
            u.teacher,
            u.one,
            payload(12, instr("Rubric", comp("Score", {"4": 6}), comp("Scaled", {"8": 6}))),
            u.h,
        ),
        200,
    )
    _, comps, _ = _ids(_grid(u.teacher, u.one))
    _ok(_map(u.teacher, u.h, u.one, comps[("Rubric", "Score")], clos["CLO 1"]), 200)
    r = _map(u.teacher, u.h, u.one, comps[("Rubric", "Scaled")], clos["CLO 2"])
    assert r.status_code == 409 and "Only one total-level component" in r.get_json()["detail"]

    # Unmapping appends an inactive version; the history stays.
    _ok(_map(u.teacher, u.h, u.one, total, clos["CLO 2"], on=False), 200)
    versions = _rows(
        app_engine,
        "SELECT v.version_no, v.active FROM component_clo_mapping m"
        " JOIN component_clo_mapping_version v ON v.mapping_id = m.id"
        " WHERE m.component_id = :c AND m.clo_id = :clo ORDER BY v.version_no",
        c=total,
        clo=clos["CLO 2"],
    )
    assert [(v.version_no, bool(v.active)) for v in versions] == [(1, True), (2, False)]
    assert _consistency(app_engine) == []

    # A CLO of another course, or a component of another section, is refused.
    other = _ok(
        _post(
            u.w.admin,
            "/api/v1/courses",
            {
                "subject": f"X{u.w.tag}"[:10],
                "number": "301",
                "title": "Other",
                "credits": "3",
                "owning_unit_id": u.w.computing,
                "first_effective_term_id": u.w.fall["id"],
                "inclusions": [],
            },
            u.w.h,
        )
    )["id"]
    foreign = _clo(u.w, u.w.admin, u.w.h, "CLO 9", course=other)
    assert _map(u.teacher, u.h, u.one, total, foreign).status_code == 422
    _ok(_commit(u.other, u.two, payload(12, EXAM), u.other_h), 200)
    _, theirs, _ = _ids(_grid(u.other, u.two))
    assert _map(u.teacher, u.h, u.one, theirs[("Exam", "Total")], clos["CLO 1"]).status_code == 404

    # Every mapping write is audited, with identifiers only.
    events = _rows(
        app_engine,
        "SELECT new_values FROM audit_event WHERE action = 'component_mapping_changed'"
        " AND reporting_unit_id = :u",
        u=u.one,
    )
    assert len(events) == 4


def test_ac_18_2_mode_change_confirms_removes_and_is_audited(
    units: Units, app_engine: Engine
) -> None:
    u = units
    _clos(u, "CLO 1", "CLO 2")
    _ok(_commit(u.teacher, u.one, payload(12, EXAM), u.h), 200)
    inst, comps, clos = _ids(_grid(u.teacher, u.one))
    exam = inst["Exam"]
    for clo in clos.values():
        _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Total")], clo), 200)

    # Explicit confirmation is required; nothing changes without it.
    assert _mode(u.teacher, u.h, u.one, exam, "items", confirm=False).status_code == 422
    assert _grid(u.teacher, u.one)["instruments"][0]["selection_mode"] == "total"

    r = _ok(_mode(u.teacher, u.h, u.one, exam, "items"), 200)
    assert r == {"changed": True, "selection_mode": "items", "removed": 2}
    grid = _grid(u.teacher, u.one)["instruments"][0]
    assert grid["selection_mode"] == "items" and grid["version_no"] == 2
    assert all(c["clo_ids"] == [] for c in grid["components"])
    # The mode is result-affecting, so it is a new instrument version (database design §5.6).
    modes = _rows(
        app_engine,
        "SELECT version_no, selection_mode FROM instrument_version WHERE instrument_id = :i"
        " ORDER BY version_no",
        i=exam,
    )
    assert [(m.version_no, m.selection_mode) for m in modes] == [(1, "total"), (2, "items")]
    (event,) = _rows(
        app_engine,
        "SELECT previous_values, new_values FROM audit_event"
        " WHERE action = 'selection_mode_changed' AND entity_id = :i",
        i=str(exam),
    )
    assert '"total"' in str(event.previous_values) and '"items"' in str(event.new_values)

    # Items may now be mapped, the total may not (AC-18.1, the reverse).
    _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Q1")], clos["CLO 1"]), 200)
    _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Q2")], clos["CLO 1"]), 200)
    r = _map(u.teacher, u.h, u.one, comps[("Exam", "Total")], clos["CLO 1"])
    assert (
        r.status_code == 409
        and "individual questions or criteria (items mode)" in (r.get_json()["detail"])
    )
    assert _consistency(app_engine) == []
    # The same mode again changes nothing.
    assert not _ok(_mode(u.teacher, u.h, u.one, exam, "items"), 200)["changed"]

    # An instrument with only items cannot switch to Total mode.
    _ok(
        _commit(
            u.teacher,
            u.one,
            payload(12, instr("Quiz", comp("Q1", {"1": 10}, max_score="1", level="item"))),
            u.h,
        ),
        200,
    )
    inst, _, _ = _ids(_grid(u.teacher, u.one))
    assert _mode(u.teacher, u.h, u.one, inst["Quiz"], "total").status_code == 409

    # Only while the assessment is a draft or returned (AC-18.2; the rest is I-8).
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE unit_assessment SET status = 'submitted' WHERE reporting_unit_id = :u"),
            {"u": u.one},
        )
    assert _mode(u.teacher, u.h, u.one, exam, "total").status_code == 409
    assert _map(u.teacher, u.h, u.one, comps[("Exam", "Q1")], clos["CLO 2"]).status_code == 409
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE unit_assessment SET status = 'returned' WHERE reporting_unit_id = :u"),
            {"u": u.one},
        )
    _ok(_mode(u.teacher, u.h, u.one, exam, "total"), 200)


def test_the_first_mapping_starts_the_assessment_and_retiring_removes_mappings(
    units: Units, app_engine: Engine
) -> None:
    """A component retired by a replacement loses its mappings, as for a mode change
    (database design §5.6, DB-11)."""
    u = units
    _clos(u, "CLO 1")
    _ok(_commit(u.teacher, u.one, payload(12, EXAM), u.h), 200)
    inst, comps, clos = _ids(_grid(u.teacher, u.one))
    _ok(_mode(u.teacher, u.h, u.one, inst["Exam"], "items"), 200)
    _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Q1")], clos["CLO 1"]), 200)
    _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Q2")], clos["CLO 1"]), 200)
    without_q2 = instr(
        "Exam",
        comp("Total", {"8": 6, "6": 4}),
        comp("Q1", {"2": 5, "1": 5}, max_score="2", level="item"),
        on_change="replace",
    )
    _ok(_commit(u.teacher, u.one, payload(12, without_q2), u.h), 200)
    grid = _grid(u.teacher, u.one)["instruments"][0]
    assert grid["selection_mode"] == "items"  # the mode is kept across reimports
    assert [(c["title"], c["clo_ids"]) for c in grid["components"]] == [
        ("Total", []),
        ("Q1", [clos["CLO 1"]]),
    ]
    (saved,) = _rows(
        app_engine,
        "SELECT new_values FROM audit_event WHERE action = 'evidence_saved'"
        " AND reporting_unit_id = :u ORDER BY id DESC LIMIT 1",
        u=u.one,
    )
    assert '"removed_mapping_ids": [' in str(saved.new_values)
    assert '"removed_mapping_ids": []' not in str(saved.new_values)

    # With no evidence yet, a first mapping cannot exist; the first evidence started it. A
    # second unit started by a copy is covered in the copy test.
    status = _rows(
        app_engine, "SELECT status FROM unit_assessment WHERE reporting_unit_id = :u", u=u.one
    )
    assert status[0].status == "in_progress"


def test_ac_19_1_and_19_2_copy_mappings(
    units: Units, app: Flask, app_engine: Engine, sign_in_as: Any
) -> None:
    u = units
    w = u.w
    _clos(u, "CLO 1", "CLO 2")
    # The teacher teaches both sections; the other instructor teaches only the second.
    _ok(
        _post(
            w.admin, f"/api/v1/sections/{u.section_two}/instructors", {"user_id": u.teacher_id}, w.h
        ),
        200,
    )
    source = payload(
        12,
        instr("Exam", comp("Total", {"8": 6})),
        instr(
            "Quiz",
            comp("Q1", {"1": 6}, max_score="1", level="item"),
            comp("Q2", {"1": 6}, max_score="1", level="item"),
        ),
        instr("Lab", comp("Total", {"8": 6})),
        instr(
            "Essay",
            comp("Score", {"4": 6}),
            comp("Thesis", {"4": 6}, max_score="5", level="item"),
        ),
    )
    _ok(_commit(u.teacher, u.one, source, u.h), 200)
    inst, comps, clos = _ids(_grid(u.teacher, u.one))
    _ok(_mode(u.teacher, u.h, u.one, inst["Essay"], "items"), 200)
    for key, clo in (
        (("Exam", "Total"), "CLO 1"),
        (("Quiz", "Q1"), "CLO 1"),
        (("Quiz", "Q2"), "CLO 2"),
        (("Lab", "Total"), "CLO 2"),
        (("Essay", "Thesis"), "CLO 2"),
    ):
        _ok(_map(u.teacher, u.h, u.one, comps[key], clos[clo]), 200)

    target = payload(
        12,
        instr("exam", comp("total", {"7": 6})),  # matched by identity, whatever the case
        instr("Quiz", comp("Total", {"2": 6}), comp("Q1", {"1": 6}, max_score="1", level="item")),
        instr(
            "Essay", comp("Score", {"3": 6}), comp("Thesis", {"3": 6}, max_score="5", level="item")
        ),
    )
    _ok(_commit(u.other, u.two, target, u.other_h), 200)
    _, tcomps, _ = _ids(_grid(u.other, u.two))
    # The target maps Essay by its total already, so its mode conflicts with the source's.
    _ok(_map(u.other, u.other_h, u.two, tcomps[("Essay", "Score")], clos["CLO 1"]), 200)

    # The other instructor cannot see the source section, so cannot copy from it.
    sources = _ok(_get(u.other, f"/api/v1/units/{u.two}/mappings/sources"), 200)
    assert sources == []
    body = {"source_unit_id": u.one, "apply": False}
    assert (
        _post(u.other, f"/api/v1/units/{u.two}/mappings/copy", body, u.other_h).status_code == 403
    )

    # The teacher may: the proposal lists what would be added, unmatched and conflicting.
    sources = _ok(_get(u.teacher, f"/api/v1/units/{u.two}/mappings/sources"), 200)
    assert [(s["unit_id"], s["mappings"]) for s in sources] == [(u.one, 5)]
    versions = len(_rows(app_engine, "SELECT id FROM component_clo_mapping_version"))
    p = _ok(_post(u.teacher, f"/api/v1/units/{u.two}/mappings/copy", body, u.h), 200)
    assert len(_rows(app_engine, "SELECT id FROM component_clo_mapping_version")) == versions
    by = {i["name"]: i for i in p["instruments"]}
    assert p["applied"] is False and p["source_mappings"] == 5 and p["added"] == 2
    assert by["Exam"]["add"] == [{"component": "total", "clo_code": "CLO 1"}]
    assert (by["Quiz"]["mode_change"], by["Quiz"]["unmatched"]) == (True, ["Q2"])
    assert by["Quiz"]["add"] == [{"component": "Q1", "clo_code": "CLO 1"}]
    assert by["Lab"]["matched"] is False and by["Lab"]["unmatched"] == ["Total"]
    assert by["Essay"]["add"] == [] and "already has mappings" in by["Essay"]["conflicts"][0]

    body["apply"] = True
    r = _ok(_post(u.teacher, f"/api/v1/units/{u.two}/mappings/copy", body, u.h), 200)
    assert r["applied"] is True and r["added"] == 2
    grid = {i["name"]: i for i in _grid(u.teacher, u.two)["instruments"]}
    assert grid["Quiz"]["selection_mode"] == "items"
    assert {c["title"]: c["clo_ids"] for c in grid["Quiz"]["components"]} == {
        "Total": [],
        "Q1": [clos["CLO 1"]],
    }
    assert {c["title"]: c["clo_ids"] for c in grid["Essay"]["components"]} == {
        "Score": [clos["CLO 1"]],  # the target's own mapping is kept
        "Thesis": [],
    }
    assert _consistency(app_engine) == []
    (event,) = _rows(
        app_engine,
        "SELECT new_values FROM audit_event WHERE action = 'component_mappings_copied'"
        " AND reporting_unit_id = :u",
        u=u.two,
    )
    assert f'"source_unit_id": {u.one}' in str(event.new_values)
    # Copying again adds nothing: everything is already there.
    assert (
        _ok(_post(u.teacher, f"/api/v1/units/{u.two}/mappings/copy", body, u.h), 200)["added"] == 0
    )

    # AC-19.2: no copying across terms.
    spring = _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/sections",
            {"term_id": w.spring["id"], "section_number": "01", "instructor_ids": [u.teacher_id]},
            w.h,
        )
    )
    r = _post(
        u.teacher,
        f"/api/v1/units/{spring['reporting_unit_id']}/mappings/copy",
        {"source_unit_id": u.one, "apply": False},
        u.h,
    )
    assert r.status_code == 422 and "same term" in r.get_json()["detail"]


def test_ac_20_1_preliminary_section_preview(units: Units) -> None:
    """Preliminary CLO results from the engine, with hand-computed values: CLO 1 reached by
    the exam total (6 × 4.00, 4 × 3.00; T 36) and Quiz Q1 (5 × 5.00, 5 × 2.50; T 37.5), so
    attainment = 73.5 / 20 = 147/40 (3.68), and 15 of 20 observations are at or above 3.00."""
    u = units
    _clos(u, "CLO 1", "CLO 2", "CLO 3")
    body = payload(
        20,
        instr("Exam", comp("Total", {"8": 6, "6": 4})),
        instr(
            "Quiz",
            comp("Q1", {"2": 5, "1": 5}, max_score="2", level="item"),
            comp("Q2", {}, max_score="2", level="item", excl={"missing": 3}),
        ),
        instr("Survey", comp("Total", {"5": 10}, max_score="5"), evidence_type="indirect"),
    )
    _ok(_commit(u.teacher, u.one, body, u.h), 200)
    inst, comps, clos = _ids(_grid(u.teacher, u.one))
    _ok(_mode(u.teacher, u.h, u.one, inst["Quiz"], "items"), 200)
    _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Total")], clos["CLO 1"]), 200)
    _ok(_map(u.teacher, u.h, u.one, comps[("Quiz", "Q1")], clos["CLO 1"]), 200)
    _ok(_map(u.teacher, u.h, u.one, comps[("Quiz", "Q2")], clos["CLO 2"]), 200)
    # Indirect evidence never counts toward attainment (AC-12.2).
    _ok(_map(u.teacher, u.h, u.one, comps[("Survey", "Total")], clos["CLO 1"]), 200)

    # CLO 1's own targets apply (BR-R11, AC-08.3), whatever the institution's values are.
    for key, value in (
        ("mean_target", "3.6"),
        ("observation_threshold", "3"),
        ("percentage_target", "80"),
    ):
        _ok(
            _post(
                u.w.admin,
                f"/api/v1/clos/{clos['CLO 1']}/targets",
                {"key": key, "value": value, "effective_from_term_id": u.w.fall["id"]},
                u.w.h,
            )
        )

    p = _ok(_get(u.teacher, f"/api/v1/units/{u.one}/preview"), 200)
    assert p["preliminary"] is True
    one, two, three = p["clos"]
    assert (one["code"], one["status"], one["attainment"], one["attainment_display"]) == (
        "CLO 1",
        "calculated",
        "147/40",
        "3.68",
    )
    assert (one["n"], one["datasets"], one["low_n"]) == (20, 2, False)
    assert one["distribution"] == [
        {"value": "2.50", "count": 5},
        {"value": "3.00", "count": 4},
        {"value": "4.00", "count": 6},
        {"value": "5.00", "count": 5},
    ]
    assert one["targets"] == {
        "mean_target": "3.60",
        "mean_met": True,
        "observation_threshold": "3.00",
        "at_or_above_share": "75.00%",
        "percentage_target": "80.00",
        "percentage_met": False,
    }
    assert [
        (c["instrument"], c["selection_mode"], c["components"], c["n"], c["share"])
        for c in one["contribution"]
    ] == [
        ("Exam", "total", 1, 10, "50.00%"),
        ("Quiz", "items", 1, 10, "50.00%"),
    ]
    # Evidence without valid observations is insufficient, never 0 (MR-26).
    assert (two["status"], two["attainment"], two["n"]) == ("insufficient_evidence", None, 0)
    # A CLO with no mapping is not assessed (MR-10).
    assert (three["status"], three["attainment"], three["contribution"]) == (
        "not_assessed",
        None,
        [],
    )
    assert one["methodology_version"]


def test_validation_checklist(units: Units) -> None:
    u = units
    _clos(u, "CLO 1", "CLO 2")
    items = _ok(_get(u.teacher, f"/api/v1/units/{u.one}/checklist"), 200)
    assert [(i["code"], i["severity"]) for i in items if i["code"] == "no_evidence"] == [
        ("no_evidence", "blocking")
    ]
    body = payload(
        12,
        instr("Exam", comp("Total", {"8": 6})),
        instr("Homework 3", comp("Total", {}, excl={"missing": 2})),
    )
    _ok(_commit(u.teacher, u.one, body, u.h), 200)
    _, comps, clos = _ids(_grid(u.teacher, u.one))
    _ok(_map(u.teacher, u.h, u.one, comps[("Exam", "Total")], clos["CLO 1"]), 200)
    messages = {
        i["message"]: i["severity"]
        for i in _ok(_get(u.teacher, f"/api/v1/units/{u.one}/checklist"), 200)
    }
    assert messages == {
        "Homework 3 is not mapped to any CLO, so it will not count.": "warning",
        "CLO 2 has no evidence in this section.": "warning",
        "Homework 3: Total has no valid scores; it cannot be calculated.": "warning",
        "This section can be submitted, but it cannot be finalized until an Administrator"
        " assigns a responsible program.": "information",
    }
    # A definition revision after mapping flags the mappings for review (architecture §9).
    rescaled = payload(
        12,
        instr("Exam", comp("Total", {"8": 6}, max_score="8"), on_change="replace"),
        instr("Homework 3", comp("Total", {}, excl={"missing": 2})),
    )
    _ok(_commit(u.teacher, u.one, rescaled, u.h), 200)
    messages = [i["message"] for i in _ok(_get(u.teacher, f"/api/v1/units/{u.one}/checklist"), 200)]
    assert (
        "Exam: the maximum or minimum of Total changed after it was mapped. Check its mapping"
        " to CLO 1." in messages
    )


def _review_flags(c: FlaskClient, unit: int) -> dict[str, list[int]]:
    return {
        comp_["title"]: comp_["review_clo_ids"]
        for i in _grid(c, unit)["instruments"]
        for comp_ in i["components"]
    }


def test_i6_001_definition_changes_flag_each_mapping_until_reviewed(
    units: Units, app_engine: Engine
) -> None:
    """REV-036 I6-001: a changed maximum is detected across administrations as well as
    versions, and each mapping stays flagged until it is itself reviewed or removed."""
    u = units
    _clos(u, "CLO 1", "CLO 2")
    first = payload(12, instr("Exam", comp("Total", {"8": 6}, max_score="10")))
    _ok(_commit(u.teacher, u.one, first, u.h), 200)
    _, comps, clos = _ids(_grid(u.teacher, u.one))
    total = comps[("Exam", "Total")]
    for clo in clos.values():
        _ok(_map(u.teacher, u.h, u.one, total, clo), 200)
    assert _review_flags(u.teacher, u.one) == {"Total": []}

    # A new administration with a different maximum is a definition change.
    second = payload(
        12, instr("Exam", comp("Total", {"8": 6}, max_score="8"), on_change="new_administration")
    )
    _ok(_commit(u.teacher, u.one, second, u.h), 200)
    assert _review_flags(u.teacher, u.one) == {"Total": [clos["CLO 1"], clos["CLO 2"]]}

    # Reviewing one mapping leaves the other flagged.
    r = _post(
        u.teacher,
        f"/api/v1/units/{u.one}/mappings/review",
        {"component_id": total, "clo_id": clos["CLO 1"]},
        u.h,
    )
    _ok(r, 200)
    assert _review_flags(u.teacher, u.one) == {"Total": [clos["CLO 2"]]}
    messages = [i["message"] for i in _ok(_get(u.teacher, f"/api/v1/units/{u.one}/checklist"), 200)]
    assert (
        "Exam: the maximum or minimum of Total changed after it was mapped. Check its mapping"
        " to CLO 2." in messages
    )
    (event,) = _rows(
        app_engine,
        "SELECT new_values FROM audit_event WHERE action = 'component_mapping_reviewed'"
        " AND reporting_unit_id = :u",
        u=u.one,
    )
    assert f'"clo_id": {clos["CLO 1"]}' in str(event.new_values)

    # A rescore that keeps the maximum is not a definition change: nothing new is flagged.
    _ok(_map(u.teacher, u.h, u.one, total, clos["CLO 2"], on=False), 200)
    rescored = payload(
        12, instr("Exam", comp("Total", {"7": 6}, max_score="8"), on_change="replace")
    )
    _ok(_commit(u.teacher, u.one, rescored, u.h), 200)
    assert _review_flags(u.teacher, u.one) == {"Total": []}
    # Only an active mapping can be kept.
    r = _post(
        u.teacher,
        f"/api/v1/units/{u.one}/mappings/review",
        {"component_id": total, "clo_id": clos["CLO 2"]},
        u.h,
    )
    assert r.status_code == 409


def test_i6_002_a_mapping_to_a_discontinued_clo_can_be_removed(units: Units) -> None:
    """REV-036 I6-002: a mapping to a CLO no longer active at the unit's term is shown, can
    be removed, and then no longer blocks mapping another total (BR-R03)."""
    u = units
    w = u.w
    _clos(u, "CLO 1", "CLO 2")
    spring = _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/sections",
            {"term_id": w.spring["id"], "section_number": "01", "instructor_ids": [u.teacher_id]},
            w.h,
        )
    )["reporting_unit_id"]
    body = payload(12, instr("Rubric", comp("Score", {"4": 6}), comp("Scaled", {"8": 6})))
    _ok(_commit(u.teacher, spring, body, u.h), 200)
    _, comps, clos = _ids(_grid(u.teacher, spring))
    score, scaled = comps[("Rubric", "Score")], comps[("Rubric", "Scaled")]
    _ok(_map(u.teacher, u.h, spring, score, clos["CLO 1"]), 200)
    _ok(
        _post(
            w.admin,
            f"/api/v1/clos/{clos['CLO 1']}/changes",
            {"change_class": "discontinuation", "effective_from_term_id": w.spring["id"]},
            w.h,
        )
    )

    grid = _grid(u.teacher, spring)
    assert [c["code"] for c in grid["clos"]] == ["CLO 2"]
    assert [c["code"] for c in grid["other_clos"]] == ["CLO 1"]
    rows = {c["title"]: c["clo_ids"] for c in grid["instruments"][0]["components"]}
    assert rows == {"Score": [clos["CLO 1"]], "Scaled": []}
    messages = [
        i["message"] for i in _ok(_get(u.teacher, f"/api/v1/units/{spring}/checklist"), 200)
    ]
    assert (
        "Rubric: Score is mapped to CLO 1, which is not active for this term. The mapping does"
        " not count; remove it." in messages
    )
    # It counts in no result, but still blocks another total until it is removed.
    codes = [
        c["code"] for c in _ok(_get(u.teacher, f"/api/v1/units/{spring}/preview"), 200)["clos"]
    ]
    assert codes == ["CLO 2"]
    assert _map(u.teacher, u.h, spring, scaled, clos["CLO 2"]).status_code == 409
    _ok(_map(u.teacher, u.h, spring, score, clos["CLO 1"], on=False), 200)
    assert _grid(u.teacher, spring)["other_clos"] == []
    _ok(_map(u.teacher, u.h, spring, scaled, clos["CLO 2"]), 200)
    # It cannot be mapped again while it is not active.
    assert _map(u.teacher, u.h, spring, score, clos["CLO 1"]).status_code == 422


def test_access_to_mapping_and_preview(units: Units, app: Flask, sign_in_as: Any) -> None:
    """AC-03.1 and the architecture §7 row: instructors (S) map; Administrators may correct;
    a Director over the responsible program (R) reads the preview but does not map."""
    u = units
    w = u.w
    _clos(u, "CLO 1")
    _ok(_commit(u.other, u.two, payload(12, EXAM), u.other_h), 200)
    _, comps, clos = _ids(_grid(u.other, u.two))
    missing = 999_999_999
    for path in ("mappings", "checklist", "preview", "mappings/sources"):
        r = _get(u.teacher, f"/api/v1/units/{u.two}/{path}")
        absent = _get(u.teacher, f"/api/v1/units/{missing}/{path}")
        assert r.status_code == absent.status_code == 403, path
        assert r.get_json()["detail"] == absent.get_json()["detail"]
    total = comps[("Exam", "Total")]
    assert _map(u.teacher, u.h, u.two, total, clos["CLO 1"]).status_code == 403

    # CLOs are the course's: every section maps to the same CLOs and none can add, change or
    # discontinue one (owner, 2026-12-06; AC-08.1). The section's own instructor is refused.
    assert [c["code"] for c in _grid(u.other, u.two)["clos"]] == ["CLO 1"]
    refused = (
        _post(
            u.other,
            f"/api/v1/courses/{w.course}/clos",
            {"code": "CLO 8", "description": "x", "effective_from_term_id": w.fall["id"]},
            u.other_h,
        ),
        _post(
            u.other,
            f"/api/v1/clos/{clos['CLO 1']}/changes",
            {"change_class": "discontinuation", "effective_from_term_id": w.spring["id"]},
            u.other_h,
        ),
    )
    assert [r.status_code for r in refused] == [403, 403]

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
    assert _get(director, f"/api/v1/units/{u.two}/preview").status_code == 200
    assert not _ok(_get(director, f"/api/v1/units/{u.two}"), 200)["can_map"]
    assert _map(director, dh, u.two, total, clos["CLO 1"]).status_code == 403
    assert _ok(_get(u.other, f"/api/v1/units/{u.two}"), 200)["can_map"]
    _ok(_map(w.admin, w.h, u.two, total, clos["CLO 1"]), 200)
