"""I-8: the section assessment workflow (US-27), BR-R15 authority, task lists, and program
report snapshots with their reproduction (US-28). Synthetic data only."""

from __future__ import annotations

import json
import secrets
from fractions import Fraction
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from argos.access import service as access_service
from tests.api.curriculum_world import HTTPS, World, _events, _get, _map, _ok, _post
from tests.api.test_evidence import _commit, comp, instr, payload
from tests.api.test_reports import Lab, _ac_15_4, _plo_named, _report


def _person(app: Flask, sign_in_as: Any, *grants: dict[str, Any]) -> tuple[FlaskClient, dict, int]:
    c = app.test_client()
    uid, h = sign_in_as(c, *grants)
    return c, h, uid


def _cs_director(w: World, app: Flask, sign_in_as: Any, access: str = "manage") -> Any:
    return _person(
        app,
        sign_in_as,
        {"role": "director", "access": access, "scope_type": "program", "program_id": w.cs},
    )


def _act(c: FlaskClient, h: dict, unit: int, action: str, body: dict | None = None) -> Any:
    return c.post(f"/api/v1/units/{unit}/{action}", json=body or {}, headers=h, base_url=HTTPS)


def _state(c: FlaskClient, unit: int) -> Any:
    return _ok(_get(c, f"/api/v1/units/{unit}/workflow"), 200)


def _section(lab: Lab, course: int, number: str, instructors: list[int]) -> tuple[int, int]:
    """A section with the given instructors: (section id, reporting unit id)."""
    s = _ok(
        _post(
            lab.w.admin,
            f"/api/v1/courses/{course}/sections",
            {"term_id": lab.w.fall["id"], "section_number": number, "instructor_ids": instructors},
            lab.w.h,
        )
    )
    return int(s["id"]), int(s["reporting_unit_id"])


def _ready(lab: Lab, unit: int, clo: int, freqs: dict[str, int]) -> None:
    lab.evidence(
        unit, max(sum(freqs.values()), 5), instr("Exam", comp("Total", freqs, max_score="5"))
    )
    lab.map(unit, "Exam", "Total", clo)


def _period(w: World, sessions: list[int] | None = None) -> int:
    return int(
        _ok(
            _post(
                w.admin,
                "/api/v1/periods",
                {
                    "code": f"P{secrets.token_hex(4)}",
                    "name": f"Fall {w.tag}",
                    "term_ids": [w.fall["id"], *(sessions or [])],
                },
                w.h,
            )
        )["id"]
    )


def _tasks(c: FlaskClient) -> list[dict[str, Any]]:
    return _ok(_get(c, "/api/v1/tasks"), 200)


# --- US-27: submit, return, finalize (AC-27.1, AC-27.2, AC-22.3, AC-29.1) ---------------------


def test_ac_27_1_27_2_submit_return_finalize_with_history(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    plo = lab.plo("PLO 1")
    lab.link(clo, plo)
    unit = lab.section(course, "01")
    empty = lab.section(course, "02")
    director, dh, _ = _cs_director(w, app, sign_in_as)

    # A unit without evidence cannot be submitted: the checklist's blocking item (UI §6.6).
    r = _act(lab.teacher, lab.h, empty, "submit")
    assert r.status_code == 409 and "No evidence has been added yet." in r.get_json()["detail"]

    _ready(lab, unit, clo, {"4": 10})
    s = _state(lab.teacher, unit)
    assert (s["status"], s["can_submit"], s["can_finalize"]) == ("in_progress", True, False)

    # AC-27.2: the Director cannot edit the instructor's evidence or mappings.
    body = payload(10, instr("Quiz", comp("Total", {"3": 10}, max_score="5")))
    assert _commit(director, unit, body, dh).status_code == 403
    assert _act(director, dh, unit, "submit").status_code == 403
    # An Administrator corrects records but does not submit or return others' work (§7).
    assert _act(w.admin, w.h, unit, "submit").status_code == 403

    s = _ok(_act(lab.teacher, lab.h, unit, "submit", {"note": "Ready for review."}), 200)
    assert (s["status"], s["submitted_note"]) == ("submitted", "Ready for review.")
    # Submitted: the evidence cannot change until it is returned.
    assert _commit(lab.teacher, unit, body, lab.h).status_code == 409

    # Return needs a comment; the instructor sees its first line on their task.
    assert _act(director, dh, unit, "return", {"comment": "  "}).status_code == 422
    assert _act(w.admin, w.h, unit, "return", {"comment": "No."}).status_code == 403
    s = _ok(_act(director, dh, unit, "return", {"comment": "Map the quiz.\nThen resubmit."}), 200)
    assert (s["status"], s["returned"]["comment"]) == ("returned", "Map the quiz.\nThen resubmit.")
    task = next(t for t in _tasks(lab.teacher) if t["unit_id"] == unit)
    assert (task["kind"], task["detail"]) == ("returned", "Map the quiz.")
    assert _ok(_commit(lab.teacher, unit, body, lab.h), 200)  # writable again

    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    # The Director's task list counts it; the review queue lists it.
    assert any(t["kind"] == "review" for t in _tasks(director))
    queue = _ok(_get(director, f"/api/v1/assessments/review?term={w.fall['id']}"), 200)
    item = next(q for q in queue if q["unit_id"] == unit)
    assert (item["can_finalize"], item["submitted_by_you"]) == (True, False)

    # AC-22.3 / AC-29.1: nothing finalized yet, so the official result is "not assessed".
    official = _ok(_report(w.admin, "programs", w.cs, w.fall["id"], basis="official"), 200)
    assert _plo_named(official, "PLO 1")["card"]["status"] == "not_assessed"

    s = _ok(_act(director, dh, unit, "finalize"), 200)
    assert (s["status"], s["can_reopen"]) == ("finalized", True)
    official = _ok(_report(w.admin, "programs", w.cs, w.fall["id"], basis="official"), 200)
    assert _plo_named(official, "PLO 1")["card"]["n"] == 10  # the first evidence only, N 10
    section = _ok(_report(w.admin, "units", unit, w.fall["id"], basis="official"), 200)
    assert (section["basis"], section["status"], section["included"]) == (
        "official",
        "finalized",
        True,
    )

    # AC-27.1: every transition is an event and an audit record (the text stays on the unit).
    steps = [(e["from_status"], e["to_status"]) for e in s["history"]]
    assert steps == [
        ("not_started", "in_progress"),
        ("in_progress", "submitted"),
        ("submitted", "returned"),
        ("returned", "submitted"),
        ("submitted", "finalized"),
    ]
    with app_engine.connect() as conn:
        aid = conn.execute(
            text("SELECT id FROM unit_assessment WHERE reporting_unit_id = :u"), {"u": unit}
        ).scalar_one()
    actions = [e.action for e in _events(app_engine, "unit_assessment", aid)]
    assert actions == [
        "assessment_started",
        "assessment_submitted",
        "assessment_returned",
        "assessment_submitted",
        "assessment_finalized",
    ]
    assert "Map the quiz" not in str(
        [e.new_values for e in _events(app_engine, "unit_assessment", aid)]
    )


# --- AC-27.3: a self-submitted assessment needs another person ---------------------------------


def test_ac_27_3_a_director_cannot_finalize_what_they_submitted(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    d1, h1, d1_id = _cs_director(w, app, sign_in_as)
    d2, h2, _ = _cs_director(w, app, sign_in_as)
    _, unit = _section(lab, course, "01", [lab.teacher_id, d1_id])
    _ready(lab, unit, clo, {"4": 10})
    _ok(_act(d1, h1, unit, "submit"), 200)  # the Director teaches the section and submits

    r = _act(d1, h1, unit, "finalize")
    assert r.status_code == 403 and "You submitted this assessment" in r.get_json()["detail"]
    queue = _ok(_get(d1, f"/api/v1/assessments/review?term={w.fall['id']}"), 200)
    item = next(q for q in queue if q["unit_id"] == unit)
    assert (item["submitted_by_you"], item["can_finalize"]) == (True, False)
    assert "another Director" in item["finalize_note"]
    _ok(_act(d2, h2, unit, "finalize"), 200)


# --- AC-27.8 and BR-R15: responsible-program authority and the Administrator fallback ----------


def test_ac_27_8_responsible_program_directors_finalize_and_the_administrator_fallback(
    world: World,
    app: Flask,
    make_user: Any,
    sign_in_as: Any,
    app_engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CSC 201 is in the CS and Mathematics curricula with CS responsible. Only a Director
    with manage scope over CS (directly or through its department) finalizes or reopens; a
    Mathematics Director cannot. When no eligible CS Director can act, an Administrator
    finalizes (WKF-007) or returns the assessment for revision (D-131)."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")  # w.course: in both curricula, CS responsible
    clo = lab.clo("CLO 1", course)
    math, mh, math_id = _person(
        app,
        sign_in_as,
        {"role": "director", "access": "manage", "scope_type": "program", "program_id": w.math},
    )
    dept, dh, dept_id = _person(
        app,
        sign_in_as,
        {
            "role": "director",
            "access": "manage",
            "scope_type": "org_unit",
            "org_unit_id": w.computing,
        },
    )
    cs, ch, cs_id = _cs_director(w, app, sign_in_as)
    reader, rh, reader_id = _cs_director(w, app, sign_in_as, access="read")

    # The query reads every active Director whose manage scope covers CS. The shared test
    # database also holds institution-wide Directors from other tests; each case below
    # therefore narrows the result to this test's people.
    real = access_service.managing_directors
    with app_engine.connect() as conn:
        from argos.access import positions

        found = real(conn, positions.program(conn, w.cs))  # type: ignore[arg-type]
    assert {cs_id, dept_id} <= found and math_id not in found and reader_id not in found

    def only(*ids: int) -> None:
        monkeypatch.setattr(
            access_service, "managing_directors", lambda conn, p: real(conn, p) & set(ids)
        )

    units = []
    for number in ("01", "02", "03", "04", "06"):
        unit = lab.section(course, number)
        _ready(lab, unit, clo, {"4": 10})
        _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
        units.append(unit)
    one, two, three, four, six = units

    only(cs_id, dept_id)
    r = _act(math, mh, one, "finalize")
    assert r.status_code == 403 and "Only a Director of" in r.get_json()["detail"]
    assert _act(math, mh, one, "return", {"comment": "x"}).status_code == 403
    r = _act(w.admin, w.h, one, "finalize")  # eligible CS Directors exist
    assert r.status_code == 403 and "An Administrator finalizes only when" in r.get_json()["detail"]
    assert not _state(w.admin, six)["can_return"]  # D-131: no return outside the fallback
    assert _act(w.admin, w.h, six, "return", {"comment": "x"}).status_code == 403
    _ok(_act(dept, dh, one, "finalize"), 200)  # through the Computing department
    assert _act(math, mh, one, "reopen", {"reason": "x"}).status_code == 403
    _ok(_act(w.admin, w.h, one, "reopen", {"reason": "Correction requested."}), 200)

    # Vacant: no CS Director at all. The Administrator finalizes; the state says why.
    only()
    s = _state(w.admin, two)
    assert (s["fallback"], s["can_finalize"]) == (True, True)
    assert any(t["kind"] == "fallback" for t in _tasks(w.admin))
    _ok(_act(w.admin, w.h, two, "finalize"), 200)
    # D-131: in the fallback the Administrator may instead return it for revision, and the
    # review queue offers it.
    s = _state(w.admin, six)
    assert (s["fallback"], s["can_return"]) == (True, True)
    queued = _ok(_get(w.admin, "/api/v1/assessments/review"), 200)
    assert any(q["unit_id"] == six for q in queued)
    s = _ok(_act(w.admin, w.h, six, "return", {"comment": "Add the second rubric."}), 200)
    assert s["status"] == "returned" and s["returned"]["comment"] == "Add the second rubric."

    # The only CS Director submitted it themselves (AC-27.8: "every eligible CS Director").
    _, unit = _section(lab, course, "05", [cs_id])
    _ready_as(lab, cs, ch, unit, clo)
    _ok(_act(cs, ch, unit, "submit"), 200)
    only(cs_id)
    assert _act(cs, ch, unit, "finalize").status_code == 403
    assert _state(w.admin, unit)["can_return"]  # the fallback applies, so return does too
    _ok(_act(w.admin, w.h, unit, "finalize"), 200)

    # Another eligible Director exists again: the Administrator may not finalize.
    only(cs_id, dept_id)
    assert _act(w.admin, w.h, three, "finalize").status_code == 403
    _ok(_act(cs, ch, three, "finalize"), 200)
    assert _act(reader, rh, four, "finalize").status_code == 403  # read-only Director


def _ready_as(lab: Lab, c: FlaskClient, h: dict, unit: int, clo: int) -> None:
    _ok(
        _commit(c, unit, payload(10, instr("Exam", comp("Total", {"4": 10}, max_score="5"))), h),
        200,
    )
    grid = _ok(_get(c, f"/api/v1/units/{unit}/mappings"), 200)
    cid = grid["instruments"][0]["components"][0]["id"]
    _ok(
        c.put(
            f"/api/v1/units/{unit}/mappings",
            json={"component_id": cid, "clo_id": clo, "mapped": True},
            headers=h,
            base_url=HTTPS,
        ),
        200,
    )


# --- AC-06.5: a course pending assignment ------------------------------------------------------


def test_ac_06_5_no_one_finalizes_a_section_of_a_course_pending_assignment(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = _ok(
        _post(
            w.admin,
            "/api/v1/courses",
            {
                "subject": f"P{w.tag}"[:10],
                "number": "412",
                "title": "Pending course",
                "credits": "3",
                "owning_unit_id": w.computing,
                "first_effective_term_id": w.fall["id"],
                "inclusions": [
                    {
                        "program_id": w.cs,
                        "effective_from_term_id": w.fall["id"],
                        "requirement": "required",
                    }
                ],
            },
            w.h,
        )
    )["id"]
    clo = lab.clo("CLO 1", course)
    unit = lab.section(course, "01")
    director, dh, _ = _cs_director(w, app, sign_in_as)

    # Sections, evidence, mappings and submission all work while pending.
    _ready(lab, unit, clo, {"4": 10})
    s = _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    assert s["pending_assignment"] and "no responsible program" in s["finalize_note"]
    # Nobody, including an Administrator, can finalize; the message names the assignment.
    for c, h in ((w.admin, w.h), (director, dh)):
        r = _act(c, h, unit, "finalize")
        assert r.status_code == 409, r.get_json()
        assert "assign a responsible program" in r.get_json()["detail"]
    # Nor can anyone return it: the Administrator's fallback needs a responsible program.
    assert _act(w.admin, w.h, unit, "return", {"comment": "x"}).status_code == 403
    # Administrators see the pending course in their task list; the progress view marks it.
    # (The shared test database holds other tests' pending courses, so only the task's
    # presence is checked here; the progress view identifies this one.)
    task = next(t for t in _tasks(w.admin) if t["kind"] == "pending_assignment")
    assert task["count"] >= 1 and task["link"] == "/curriculum/courses"
    progress = _ok(_get(w.admin, f"/api/v1/sections/progress?term={w.fall['id']}"), 200)
    row = next(p for p in progress if p["reporting_unit_id"] == unit)
    assert (row["status"], row["pending_assignment"]) == ("submitted", True)

    # Once assigned, BR-R15 applies in full.
    current = _ok(_get(w.admin, f"/api/v1/courses/{course}"), 200)
    _ok(
        w.admin.put(
            f"/api/v1/courses/{course}/responsible-program",
            json={"program_id": w.cs},
            headers={**w.h, "If-Match": str(current["version"])},
            base_url=HTTPS,
        ),
        200,
    )
    _ok(_act(director, dh, unit, "finalize"), 200)

    # Back to pending (AC-06.6): an Administrator may still reopen; the Director may not.
    current = _ok(_get(w.admin, f"/api/v1/courses/{course}"), 200)
    _ok(
        w.admin.put(
            f"/api/v1/courses/{course}/responsible-program",
            json={"program_id": None},
            headers={**w.h, "If-Match": str(current["version"])},
            base_url=HTTPS,
        ),
        200,
    )
    assert _act(director, dh, unit, "reopen", {"reason": "x"}).status_code == 403
    _ok(_act(w.admin, w.h, unit, "reopen", {"reason": "Correction."}), 200)


# --- AC-27.4, AC-16.4, D-103 (a): reopening keeps the finalized results ------------------------


def test_ac_27_4_and_16_4_reopening_creates_a_new_version_and_keeps_the_official_result(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    unit = lab.section(course, "01")
    director, dh, _ = _cs_director(w, app, sign_in_as)
    _ready(lab, unit, clo, {"4": 10})
    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)

    def official() -> Any:
        r = _ok(_report(w.admin, "units", unit, w.fall["id"], basis="official"), 200)
        return r["clos"][0]["card"]["attainment"]

    assert official() == "4"
    # AC-16.4: a finalized assessment's evidence is never edited; reopening is required.
    better = payload(
        10, instr("Exam", comp("Total", {"5": 10}, max_score="5"), on_change="replace")
    )
    r = _commit(lab.teacher, unit, better, lab.h)
    assert r.status_code == 409 and "finalized" in r.get_json()["detail"]
    assert _act(director, dh, unit, "reopen").status_code == 422  # a reason is required
    assert _act(lab.teacher, lab.h, unit, "reopen", {"reason": "x"}).status_code == 403
    s = _ok(_act(director, dh, unit, "reopen", {"reason": "Exam was regraded."}), 200)
    assert (s["status"], s["cycle_no"], s["reopened"]["reason"]) == (
        "in_progress",
        2,
        "Exam was regraded.",
    )
    saved = _ok(_commit(lab.teacher, unit, better, lab.h), 200)
    assert saved  # a new evidence version (AC-16.4)

    # D-103 (a): official results keep cycle 1 until it is finalized again; preliminary
    # results show the correction, labelled.
    assert official() == "4"
    preliminary = _ok(_report(w.admin, "units", unit, w.fall["id"], basis="preliminary"), 200)
    assert (preliminary["basis"], preliminary["clos"][0]["card"]["attainment"]) == (
        "preliminary",
        "5",
    )
    # The finalized cycle is kept unchanged (AC-27.4).
    with app_engine.connect() as conn:
        cycles = conn.execute(
            text(
                "SELECT cycle_no, status, finalized_revision_no IS NOT NULL AS f, reopen_reason"
                " FROM unit_assessment WHERE reporting_unit_id = :u ORDER BY cycle_no"
            ),
            {"u": unit},
        ).all()
    assert [(c.cycle_no, c.status, bool(c.f)) for c in cycles] == [
        (1, "finalized", True),
        (2, "in_progress", False),
    ]
    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)
    assert official() == "5"


# --- AC-27.6: reassignment -----------------------------------------------------------------------


def test_ac_27_6_reassigning_makes_the_assessment_the_assignees(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    unit = lab.section(course, "01")
    director, dh, director_id = _cs_director(w, app, sign_in_as)
    other, oh, other_id = _person(app, sign_in_as)
    lab.evidence(unit, 10, instr("Exam", comp("Total", {"4": 10}, max_score="5")))

    body = {"user_id": other_id, "reason": "Instructor on leave."}
    assert _act(lab.teacher, lab.h, unit, "reassign", body).status_code == 403
    assert _act(director, dh, unit, "reassign", {**body, "reason": ""}).status_code == 422
    s = _ok(_act(director, dh, unit, "reassign", body), 200)
    assert s["assignee_id"] == other_id
    assert s["history"][-1]["kind"] == "reassignment"
    assert s["history"][-1]["comment"] == "Instructor on leave."

    # The assessment is now the assignee's: they map and submit; the previous instructor
    # still reads it but no longer changes it.
    grid = _ok(_get(other, f"/api/v1/units/{unit}/mappings"), 200)
    cid = grid["instruments"][0]["components"][0]["id"]
    change = {"component_id": cid, "clo_id": clo, "mapped": True}
    assert (
        lab.teacher.put(
            f"/api/v1/units/{unit}/mappings", json=change, headers=lab.h, base_url=HTTPS
        ).status_code
        == 403
    )
    _ok(other.put(f"/api/v1/units/{unit}/mappings", json=change, headers=oh, base_url=HTTPS), 200)
    assert _act(lab.teacher, lab.h, unit, "submit").status_code == 403
    assert any(t["unit_id"] == unit for t in _tasks(other)), _tasks(other)
    assert any(u["id"] == unit for u in _ok(_get(other, "/api/v1/assessments"), 200))
    _ok(_act(other, oh, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)
    assert (
        _act(director, dh, unit, "reassign", {"user_id": director_id, "reason": "x"}).status_code
        == 409
    )


# --- AC-18.2: selection mode changes follow the workflow ---------------------------------------


def test_ac_18_2_mode_change_is_refused_once_submitted_and_allowed_when_returned(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    unit = lab.section(course, "01")
    director, dh, _ = _cs_director(w, app, sign_in_as)
    lab.evidence(
        unit,
        10,
        instr(
            "Exam",
            comp("Total", {"4": 10}, max_score="5"),
            comp("Q1", {"4": 10}, max_score="5", level="item"),
        ),
    )
    lab.map(unit, "Exam", "Total", clo)
    instrument = _ok(_get(lab.teacher, f"/api/v1/units/{unit}/mappings"), 200)["instruments"][0]

    def mode(selection: str) -> Any:
        return lab.teacher.put(
            f"/api/v1/units/{unit}/instruments/{instrument['id']}/mode",
            json={"selection_mode": selection, "confirm": True},
            headers=lab.h,
            base_url=HTTPS,
        )

    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    assert mode("items").status_code == 409
    _ok(_act(director, dh, unit, "return", {"comment": "Use the items."}), 200)
    _ok(mode("items"), 200)
    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)
    assert mode("total").status_code == 409


# --- AC-27.5: a shared course has one workflow per section -------------------------------------


def test_ac_27_5_a_shared_course_has_one_workflow_per_section(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    for program in (w.cs, w.math):
        plo = lab.plo("PLO 1", program)
        lab.link(clo, plo, program)
    unit = lab.section(course, "01")
    director, dh, _ = _cs_director(w, app, sign_in_as)
    _ready(lab, unit, clo, {"4": 10})
    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)
    with app_engine.connect() as conn:
        cycles = conn.execute(
            text("SELECT COUNT(*) FROM unit_assessment WHERE reporting_unit_id = :u"), {"u": unit}
        ).scalar_one()
    assert cycles == 1
    for program in (w.cs, w.math):
        report = _ok(_report(w.admin, "programs", program, w.fall["id"], basis="official"), 200)
        assert _plo_named(report, "PLO 1")["card"]["n"] == 10


# --- AC-11.5: the progress view by every status ------------------------------------------------


def test_ac_11_5_progress_lists_every_status(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    director, dh, _ = _cs_director(w, app, sign_in_as)
    units = {
        k: lab.section(course, n)
        for k, n in (
            ("ns", "01"),
            ("ip", "02"),
            ("sub", "03"),
            ("ret", "04"),
            ("fin", "05"),
            ("nr", "06"),
        )
    }
    for k in ("ip", "sub", "ret", "fin"):
        _ready(lab, units[k], clo, {"4": 10})
    for k in ("sub", "ret", "fin"):
        _ok(_act(lab.teacher, lab.h, units[k], "submit"), 200)
    _ok(_act(director, dh, units["ret"], "return", {"comment": "Again."}), 200)
    _ok(_act(director, dh, units["fin"], "finalize"), 200)
    section_id = _ok(_get(w.admin, f"/api/v1/sections?term={w.fall['id']}"), 200)
    nr_section = next(s["id"] for s in section_id if s.get("reporting_unit_id") == units["nr"])
    _ok(
        _post(
            w.admin,
            f"/api/v1/sections/{nr_section}/required",
            {"required": False, "reason": "Cancelled."},
            w.h,
        ),
        200,
    )
    progress = _ok(_get(director, f"/api/v1/sections/progress?term={w.fall['id']}"), 200)
    status = {p["reporting_unit_id"]: p["status"] for p in progress}
    assert {k: status[u] for k, u in units.items()} == {
        "ns": "not_started",
        "ip": "in_progress",
        "sub": "submitted",
        "ret": "returned",
        "fin": "finalized",
        "nr": "not_required",
    }


# --- US-28: program report snapshots (AC-28.1 – AC-28.3, AC-24.4, AC-04.2, AC-07.1, AC-08.4) ---


def test_ac_28_1_28_2_a_snapshot_is_immutable_and_reproduces_after_later_changes(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    units = _ac_15_4(lab)
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, rh, _ = _cs_director(w, app, sign_in_as, access="read")
    for k in ("201", "310", "320"):
        _ok(_act(lab.teacher, lab.h, units[k], "submit"), 200)
    for k in ("201", "310"):
        _ok(_act(director, dh, units[k], "finalize"), 200)
    period = _period(w)

    # The preview names what is and is not included (UI design §11.7).
    preview = _ok(
        _get(director, f"/api/v1/reports/programs/{w.cs}/finalization?period={period}"), 200
    )
    assert preview["can_finalize"] is True
    assert sorted(u["label"].split(" ")[1] for u in preview["included"]) == ["201-01", "310-01"]
    assert {u["label"].split(" ")[1]: u["status"] for u in preview["not_included"]} == {
        "320-01": "submitted",
        "499-01": "in_progress",  # its withheld record started it
    }
    # Administrators and read-only Directors read program reports but do not finalize them.
    body = {"period_id": period}
    for c, h in ((w.admin, w.h), (reader, rh)):
        r = c.post(
            f"/api/v1/reports/programs/{w.cs}/snapshots", json=body, headers=h, base_url=HTTPS
        )
        assert r.status_code == 403
    snap = _ok(
        director.post(
            f"/api/v1/reports/programs/{w.cs}/snapshots", json=body, headers=dh, base_url=HTTPS
        )
    )
    assert (snap["units"], snap["methodology_version"], snap["reissued"]) == (2, "M-1.0", False)

    detail = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{snap['id']}"), 200)
    plo = _plo_named(detail["report"], "PLO 2")
    # (160 + 36) / 52 = 49/13: CSC 320 is not finalized, so it is not included.
    assert (plo["card"]["attainment"], plo["card"]["n"]) == ("49/13", 52)
    program_name = detail["report"]["program_name"]

    # AC-28.1: the manifest records the terms, units, versions, methodology and values.
    with app_engine.connect() as conn:
        manifest, model, sha = conn.execute(
            text(
                "SELECT manifest, report_model, content_sha256 FROM program_report_snapshot"
                " WHERE id = :s"
            ),
            {"s": snap["id"]},
        ).one()
    m = json.loads(manifest)
    assert [t["term_id"] for t in m["terms"]] == [w.fall["id"]]
    assert sorted(u["unit_id"] for u in m["units"]) == sorted([units["201"], units["310"]])
    assert all(u["finalized_revision_no"] for u in m["units"])
    assert len(m["evidence_versions"]) == 2 and m["clo_versions"] and m["plo_versions"]
    assert m["methodology_version"] == "M-1.0"
    plo_values = next(iter(m["values"]["plos"].values()))
    target_then = plo["card"]["targets"]["mean_target"]
    # Exact, not a display value. (Institution settings are shared by the test database, so
    # the value is read from the card rather than assumed.)
    assert Fraction(plo_values["mean_target"]) == Fraction(target_then)

    # Later changes: a PLO target, the mapping, the CLO, the program's name and state, and a
    # reopened and refinalized section with corrected evidence.
    plo_id = plo["plo_id"]
    _ok(
        _post(
            w.admin,
            f"/api/v1/programs/{w.cs}/targets",
            {
                "key": "mean_target",
                "value": "4.5",
                "effective_from_term_id": w.fall["id"],
                "plo_id": plo_id,
            },
            w.h,
        )
    )
    _ok(
        director.post(
            f"/api/v1/units/{units['310']}/reopen",
            json={"reason": "Regraded."},
            headers=dh,
            base_url=HTTPS,
        ),
        200,
    )
    lab.evidence(
        units["310"],
        12,
        instr("Exam", comp("Total", {"5": 12}, max_score="5"), on_change="replace"),
    )
    _ok(_act(lab.teacher, lab.h, units["310"], "submit"), 200)
    _ok(_act(director, dh, units["310"], "finalize"), 200)
    # AC-07.1, AC-08.4: the PLO and a CLO are revised, and the CLO→PLO mapping is made
    # inactive, from the next term.
    revision = {
        "change_class": "revision",
        "description": "Revised.",
        "comparable_to_previous": False,
    }
    spring = w.spring["id"]
    _ok(
        _post(
            director,
            f"/api/v1/plos/{plo_id}/changes",
            {**revision, "code": "PLO 2", "title": "Revised", "effective_from_term_id": spring},
            dh,
        )
    )
    clo_201 = next(t["clo_id"] for t in plo["trace"] if t["course"].endswith("201"))
    _ok(
        _post(
            w.admin,
            f"/api/v1/clos/{clo_201}/changes",
            {**revision, "code": "CLO 1", "effective_from_term_id": spring},
            w.h,
        )
    )
    _ok(_map(w, director, dh, w.cs, clo_201, plo_id, active=False, term=spring))
    programs = _ok(_get(w.admin, "/api/v1/programs"), 200)
    version = next(p for p in programs if p["id"] == w.cs)["version"]
    _ok(
        w.admin.patch(
            f"/api/v1/programs/{w.cs}",
            json={"name": "Renamed program", "status": "discontinued"},
            headers={**w.h, "If-Match": str(version)},
            base_url=HTTPS,
        ),
        200,
    )

    # The snapshot is unchanged, and still reproduces exactly from its manifest (AC-28.2).
    with app_engine.connect() as conn:
        after = conn.execute(
            text("SELECT report_model, content_sha256 FROM program_report_snapshot WHERE id = :s"),
            {"s": snap["id"]},
        ).one()
        # No update is possible (database design §6.2).
        with pytest.raises(Exception, match=r"immutable|refused|cannot"):
            conn.execute(
                text("UPDATE program_report_snapshot SET reissue_note = 'x' WHERE id = :s"),
                {"s": snap["id"]},
            )
    assert (after.report_model, after.content_sha256) == (model, sha)
    check = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{snap['id']}/reproduction"), 200)
    assert check == {"snapshot_id": snap["id"], "reproduces": True, "differences": []}
    again = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{snap['id']}"), 200)
    # AC-04.2: the name and state as they were at finalization; AC-24.4: the target then.
    assert (again["report"]["program_name"], again["report"]["program_status"]) == (
        program_name,
        "active",
    )
    aplo = _plo_named(again["report"], "PLO 2")
    assert (aplo["card"]["attainment"], aplo["card"]["targets"]["mean_target"]) == (
        "49/13",
        target_then,
    )
    live_plo = _plo_named(
        _report(w.admin, "programs", w.cs, w.fall["id"], basis="official").get_json(), "PLO 2"
    )
    assert live_plo["card"]["targets"]["mean_target"] == "4.50"  # the later PLO target
    # The live official report now reads the corrected section (AC-07.1, AC-08.4: the
    # snapshot kept the earlier result).
    live = _ok(_report(w.admin, "programs", w.cs, w.fall["id"], basis="official"), 200)
    assert _plo_named(live, "PLO 2")["card"]["attainment"] == "55/13"  # (160 + 60) / 52

    # A second finalization adds a snapshot; the list shows both, newest first.
    listed = _ok(_get(reader, f"/api/v1/reports/programs/{w.cs}/snapshots"), 200)
    assert [s["id"] for s in listed] == [snap["id"]]
    # The read-only Director sees it filtered as a restricted viewer (BR-R09).
    restricted = _ok(_get(reader, f"/api/v1/reports/snapshots/{snap['id']}"), 200)
    assert restricted["report"]["units"] == []
    assert "201-01" not in str(restricted["report"])


def test_ac_28_1_a_period_spans_one_term(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """Multi-term reports are post-MVP (CAL-012): a period over two terms is refused."""
    w = world
    director, dh, _ = _cs_director(w, app, sign_in_as)
    period = _ok(
        _post(
            w.admin,
            "/api/v1/periods",
            {
                "code": f"Y{secrets.token_hex(4)}",
                "name": "Year",
                "term_ids": [w.fall["id"], w.spring["id"]],
            },
            w.h,
        )
    )["id"]
    r = director.post(
        f"/api/v1/reports/programs/{w.cs}/snapshots",
        json={"period_id": period},
        headers=dh,
        base_url=HTTPS,
    )
    assert r.status_code == 422 and "one term" in r.get_json()["detail"]
    r = director.post(
        f"/api/v1/reports/programs/{w.cs}/snapshots",
        json={"period_id": _period(w)},
        headers=dh,
        base_url=HTTPS,
    )
    assert r.status_code == 409 and "nothing to finalize" in r.get_json()["detail"]


def test_ac_28_2_the_reproduction_check_detects_a_changed_result(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """The check compares every result: a stored value that no longer matches what the
    recorded versions give is reported (and finalization would have refused it)."""
    from argos.workflow import snapshots

    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, lab.plo("PLO 1"))
    unit = lab.section(course, "01")
    director, dh, _ = _cs_director(w, app, sign_in_as)
    _ready(lab, unit, clo, {"4": 10})
    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)
    snap = _ok(
        director.post(
            f"/api/v1/reports/programs/{w.cs}/snapshots",
            json={"period_id": _period(w)},
            headers=dh,
            base_url=HTTPS,
        )
    )
    with app_engine.connect() as conn:
        found = snapshots.get(conn, snap["id"])
        period = snapshots.period_scope(conn, found["period_id"])
        assert snapshots.reproduce(conn, w.cs, period, found["model"], found["manifest"]) == []
        found["model"]["plos"][0]["card"]["attainment"] = "41/10"
        differences = snapshots.reproduce(conn, w.cs, period, found["model"], found["manifest"])
    assert differences == ["report.plos[0].card.attainment"]


def test_ac_28_3_reports_under_different_definitions_are_labelled(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A PLO revised for Spring (not comparable): the Fall and Spring finalized reports are
    listed together, and the older one is labelled as using different definitions."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    plo = lab.plo("PLO 1")
    lab.link(clo, plo)
    director, dh, _ = _cs_director(w, app, sign_in_as)
    ids = []
    for term in (w.fall, w.spring):
        if term is w.spring:
            _ok(
                _post(
                    director,
                    f"/api/v1/plos/{plo}/changes",
                    {
                        "change_class": "revision",
                        "code": "PLO 1",
                        "title": "Revised title",
                        "description": "Revised.",
                        "effective_from_term_id": w.spring["id"],
                        "comparable_to_previous": False,
                    },
                    dh,
                )
            )
        unit = lab.section(course, "01", term["id"])
        _ready(lab, unit, clo, {"4": 10})
        _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
        _ok(_act(director, dh, unit, "finalize"), 200)
        period = _ok(
            _post(
                w.admin,
                "/api/v1/periods",
                {
                    "code": f"P{secrets.token_hex(4)}",
                    "name": term["name"],
                    "term_ids": [term["id"]],
                },
                w.h,
            )
        )["id"]
        ids.append(
            _ok(
                director.post(
                    f"/api/v1/reports/programs/{w.cs}/snapshots",
                    json={"period_id": period},
                    headers=dh,
                    base_url=HTTPS,
                )
            )["id"]
        )
    listed = _ok(_get(director, f"/api/v1/reports/programs/{w.cs}/snapshots"), 200)
    assert [(s["id"], s["definitions_differ"]) for s in listed] == [(ids[1], False), (ids[0], True)]


# --- REV-041 --------------------------------------------------------------------------------


def _finalize_report(director: FlaskClient, dh: dict, program: int, period: int) -> dict:
    return _ok(
        director.post(
            f"/api/v1/reports/programs/{program}/snapshots",
            json={"period_id": period},
            headers=dh,
            base_url=HTTPS,
        )
    )


def test_i8_001_reproduction_uses_the_recorded_scope_after_the_period_changes(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A snapshot over Fall and one of its sessions still reproduces after an Administrator
    removes the session from the period, or makes the period span two terms."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    session = _ok(
        _post(
            w.admin,
            "/api/v1/terms",
            {
                "parent_term_id": w.fall["id"],
                "code": f"S{secrets.token_hex(3)}",
                "name": "Fall I",
                "academic_year": "2025-2026",
                "start_date": "2025-08-25",
                "end_date": "2025-10-17",
            },
            w.h,
        )
    )["id"]
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, lab.plo("PLO 1"))
    director, dh, _ = _cs_director(w, app, sign_in_as)
    for number, term, freqs in (("01", w.fall["id"], {"4": 10}), ("80", session, {"2": 6})):
        unit = lab.section(course, number, term)
        _ready(lab, unit, clo, freqs)
        _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
        _ok(_act(director, dh, unit, "finalize"), 200)
    period = _period(w, [session])
    snap = _finalize_report(director, dh, w.cs, period)
    detail = _ok(_get(w.admin, f"/api/v1/reports/snapshots/{snap['id']}"), 200)
    assert _plo_named(detail["report"], "PLO 1")["card"]["attainment"] == "13/4"  # 52/16

    def edit(term_ids: list[int]) -> None:
        current = next(p for p in _ok(_get(w.admin, "/api/v1/periods"), 200) if p["id"] == period)
        _ok(
            w.admin.patch(
                f"/api/v1/periods/{period}",
                json={"term_ids": term_ids},
                headers={**w.h, "If-Match": str(current["version"])},
                base_url=HTTPS,
            ),
            200,
        )

    check = f"/api/v1/reports/snapshots/{snap['id']}/reproduction"
    for term_ids in ([w.fall["id"]], [w.fall["id"], w.spring["id"]]):
        edit(term_ids)
        assert _ok(_get(w.admin, check), 200) == {
            "snapshot_id": snap["id"],
            "reproduces": True,
            "differences": [],
        }


def test_i8_004_a_renamed_period_keeps_the_finalized_name(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A snapshot's list entry and page show the period's name as finalized, not its
    current name (AC-28.1; REV-042 I8-004)."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, lab.plo("PLO 1"))
    director, dh, _ = _cs_director(w, app, sign_in_as)
    unit = lab.section(course, "01", w.fall["id"])
    _ready(lab, unit, clo, {"4": 10})
    _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
    _ok(_act(director, dh, unit, "finalize"), 200)
    period = _period(w)
    snap = _finalize_report(director, dh, w.cs, period)
    finalized = f"Fall {w.tag}"
    assert snap["period"] == finalized

    current = next(p for p in _ok(_get(w.admin, "/api/v1/periods"), 200) if p["id"] == period)
    _ok(
        w.admin.patch(
            f"/api/v1/periods/{period}",
            json={"name": f"Renamed {w.tag}"},
            headers={**w.h, "If-Match": str(current["version"])},
            base_url=HTTPS,
        ),
        200,
    )
    listed = _ok(_get(director, f"/api/v1/reports/programs/{w.cs}/snapshots"), 200)
    assert next(s for s in listed if s["id"] == snap["id"])["period"] == finalized
    page = _ok(_get(director, f"/api/v1/reports/snapshots/{snap['id']}"), 200)
    assert page["period"] == finalized


def test_i8_002_an_older_snapshot_and_todays_course_report_hide_the_same_courses(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """D-129 across time: the Fall snapshot hides CSC 320 (N 4) and CSC 310 as its
    complement. CSC 320 is then reopened and refinalized with N 6, so today's reports need
    no suppression. A restricted viewer must still not see CSC 310 in its course report,
    or (206 − 160 − 36)/(56 − 40 − 12) = 2.50 recovers the old CSC 320 result."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    units = _ac_15_4(lab)
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, _, _ = _cs_director(w, app, sign_in_as, access="read")
    for k in ("201", "310", "320"):
        _ok(_act(lab.teacher, lab.h, units[k], "submit"), 200)
        _ok(_act(director, dh, units[k], "finalize"), 200)
    old = _finalize_report(director, dh, w.cs, _period(w))

    _ok(_act(director, dh, units["320"], "reopen", {"reason": "Late enrolments."}), 200)
    lab.evidence(
        units["320"],
        6,
        instr("Exam", comp("Total", {"2.5": 6}, max_score="5"), on_change="replace"),
    )
    _ok(_act(lab.teacher, lab.h, units["320"], "submit"), 200)
    _ok(_act(director, dh, units["320"], "finalize"), 200)

    fall = w.fall["id"]
    live = _ok(_report(reader, "programs", w.cs, fall, basis="official"), 200)
    trace = {t["course"].split(" ")[1]: t for t in _plo_named(live, "PLO 2")["trace"]}
    snapshot = _ok(_get(reader, f"/api/v1/reports/snapshots/{old['id']}"), 200)
    courses = {
        c["course"].split(" ")[1]: c
        for c in _plo_named(snapshot["report"], "PLO 2")["card"]["contribution"]["courses"]
    }
    assert courses["320"]["n"] is None and courses["310"]["n"] is None
    assert courses["201"]["n"] == 40
    for basis in ("official", "preliminary"):
        card = _ok(_report(reader, "courses", trace["310"]["course_id"], fall, basis=basis), 200)[
            "clos"
        ][0]["card"]
        assert (card["attainment"], card.get("suppressed")) == (
            None,
            "Suppressed to protect a small group",
        ), basis
    # The live program report agrees: CSC 310 is hidden there too.
    assert trace["310"]["attainment"] is None


def test_i8_003_a_replaced_plo_and_combined_clo_versions_are_labelled(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    plo = lab.plo("PLO 1")
    lab.link(clo, plo)
    director, dh, director_id = _cs_director(w, app, sign_in_as)
    ids = []
    for term in (w.fall, w.spring):
        if term is w.spring:
            # A replacement is a new PLO identity (BR-R14); the CLO is mapped to it.
            replacement = _ok(
                _post(
                    director,
                    f"/api/v1/plos/{plo}/changes",
                    {
                        "change_class": "replacement",
                        "code": "PLO 1",
                        "title": "Replacement",
                        "description": "Replacement.",
                        "effective_from_term_id": w.spring["id"],
                    },
                    dh,
                )
            )["replacement_id"]
            _ok(_map(w, director, dh, w.cs, clo, replacement, term=w.spring["id"]))
        unit = lab.section(course, "01", term["id"])
        _ready(lab, unit, clo, {"4": 10})
        _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
        _ok(_act(director, dh, unit, "finalize"), 200)
        period = _ok(
            _post(
                w.admin,
                "/api/v1/periods",
                {
                    "code": f"P{secrets.token_hex(4)}",
                    "name": term["name"],
                    "term_ids": [term["id"]],
                },
                w.h,
            )
        )["id"]
        ids.append(_finalize_report(director, dh, w.cs, period)["id"])
    listed = _ok(_get(director, f"/api/v1/reports/programs/{w.cs}/snapshots"), 200)
    assert [(s["id"], s["definitions_differ"]) for s in listed] == [(ids[1], False), (ids[0], True)]
    assert not any(s["mixed_definitions"] for s in listed)

    # A report whose CLO evidence read two versions of the CLO is labelled as combining them.
    # (Within one term, the API admits no such report, so the manifest is written directly.)
    with app_engine.begin() as conn:
        row = conn.execute(
            text(
                "SELECT period_id, methodology_version_id FROM program_report_snapshot"
                " WHERE id = :s"
            ),
            {"s": ids[0]},
        ).one()
        conn.execute(
            text(
                "INSERT INTO program_report_snapshot (program_id, period_id,"
                " methodology_version_id, finalized_by, finalized_at, report_model, manifest,"
                " content_sha256) VALUES (:p, :pe, :m, :u, '2000-01-01', '{}', :mf, :h)"
            ),
            {
                "p": w.cs,
                "pe": row.period_id,
                "m": row.methodology_version_id,
                "u": director_id,
                "mf": json.dumps({"outcome_versions": {"plos": {}, "clos": {str(clo): [1, 2]}}}),
                "h": b"0" * 32,
            },
        )
    listed = _ok(_get(director, f"/api/v1/reports/programs/{w.cs}/snapshots"), 200)
    assert listed[-1]["mixed_definitions"] is True
