"""I-4 sections: sections and instructors, Director-created instructor accounts, groups,
"assessment not required", bulk section import, the progress view and the versions a
section is bound to (plan §10.2, I-4 row). Synthetic data only."""

from __future__ import annotations

import json
import secrets
from typing import Any

from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from tests.api.conftest import STAKEHOLDER, csrf, login
from tests.api.curriculum_world import (
    HTTPS,
    World,
    _clo,
    _events,
    _get,
    _map,
    _ok,
    _plo,
    _post,
)


def _section(w: World, c: FlaskClient, h: dict[str, str], number: str, **kw: Any) -> Any:
    course = kw.pop("course", w.course)
    body = {"term_id": kw.pop("term", w.fall["id"]), "section_number": number, **kw}
    return _post(c, f"/api/v1/courses/{course}/sections", body, h)


def _patch(c: FlaskClient, path: str, body: Any, h: dict[str, str], version: int) -> Any:
    return c.patch(path, json=body, headers={**h, "If-Match": str(version)}, base_url=HTTPS)


def _instructor_session(app: Flask, username: str, password: str) -> FlaskClient:
    """Sign in with a one-time password and change it, as an instructor must first."""
    c = app.test_client()
    assert login(c, username, password).status_code == 200
    new = f"Synthetic-instructor-{secrets.token_hex(6)}"
    r = c.post(
        "/api/v1/auth/password",
        json={"current_password": password, "new_password": new},
        headers=csrf(c),
        base_url=HTTPS,
    )
    assert r.status_code == 200, r.get_json()
    return c


def test_ac_11_1_11_7_and_01_2_sections_and_instructors(
    world: World, app: Flask, sign_in_as: Any, make_user: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    crn = str(secrets.randbelow(10**9))
    s1 = _ok(_section(w, director, h, "01", crn=crn, canvas_section_id="9001"))
    # AC-11.1: "01" is stored and shown as "01"; course, term, CRN, Canvas ID and status.
    assert (s1["section_number"], s1["crn"], s1["status"]) == ("01", crn, "not_started")
    assert s1["course_id"] == w.course and s1["term_id"] == w.fall["id"]
    assert _section(w, director, h, "01").status_code == 409
    other = _ok(_section(w, director, h, "02"))

    # AC-01.2: the Director provisions an instructor account and assigns it to a section.
    created = _ok(
        _post(
            director,
            "/api/v1/instructors",
            {
                "display_name": "Synthetic Instructor",
                "username": f"inst-{w.tag}",
                "email": None,
                "section_ids": [s1["id"]],
            },
            h,
        )
    )
    assert created["one_time_password"]
    # A second, existing account, found by search and assigned (AC-11.7: two instructors).
    existing_id, existing_name = make_user()
    found = _ok(_get(director, f"/api/v1/instructors?q={existing_name}"), 200)
    assert [f["id"] for f in found] == [existing_id]
    s1 = _ok(
        _post(director, f"/api/v1/sections/{s1['id']}/instructors", {"user_id": existing_id}, h),
        200,
    )
    assert {i["id"] for i in s1["instructors"]} == {created["id"], existing_id}
    # Later the CRN changes; audited.
    new_crn = str(secrets.randbelow(10**9))
    s1 = _ok(
        _patch(director, f"/api/v1/sections/{s1['id']}", {"crn": new_crn}, h, s1["version"]), 200
    )
    assert s1["crn"] == new_crn

    # Each instructor gains access to that section only.
    inst = _instructor_session(app, created["username"], created["one_time_password"])
    assert _get(inst, f"/api/v1/sections/{s1['id']}").status_code == 200
    assert _get(inst, f"/api/v1/sections/{other['id']}").status_code == 403
    assert [s["id"] for s in _ok(_get(inst, f"/api/v1/sections?term={w.fall['id']}"), 200)] == [
        s1["id"]
    ]
    assert _get(inst, f"/api/v1/programs/{w.cs}/plos?term={w.fall['id']}").status_code == 403
    assert _get(inst, "/api/v1/users").status_code == 403
    with app_engine.connect() as conn:
        roles = conn.execute(
            text("SELECT COUNT(*) FROM role_assignment WHERE user_id = :u"), {"u": created["id"]}
        ).scalar()
    assert roles == 0
    actions = [e.action for e in _events(app_engine, "section", s1["id"])]
    assert actions == [
        "section_created",
        "instructor_assigned",
        "instructor_assigned",
        "section_updated",
    ]
    assert _events(app_engine, "user_account", created["id"])[0].action == "user_created"


def test_instructor_accounts_and_sections_stay_in_scope(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    # A course only in another program's curriculum is outside CS's scope.
    foreign = _ok(
        _post(
            w.admin,
            "/api/v1/courses",
            {
                "subject": f"F{w.tag}"[:10],
                "number": "101",
                "title": "Other",
                "credits": "3",
                "owning_unit_id": w.mathematics,
                "first_effective_term_id": w.fall["id"],
                "inclusions": [
                    {
                        "program_id": w.math,
                        "effective_from_term_id": w.fall["id"],
                        "requirement": "required",
                    }
                ],
            },
            w.h,
        )
    )["id"]
    assert _section(w, director, h, "01", course=foreign).status_code == 403
    theirs = _ok(_section(w, w.admin, w.h, "01", course=foreign))
    username = f"nope-{w.tag}"
    r = _post(
        director,
        "/api/v1/instructors",
        {"display_name": "X", "username": username, "email": None, "section_ids": [theirs["id"]]},
        h,
    )
    assert r.status_code == 403
    with app_engine.connect() as conn:
        assert (
            conn.execute(
                text("SELECT id FROM user_account WHERE username = :u"), {"u": username}
            ).first()
            is None
        )
    assert (
        _patch(director, f"/api/v1/sections/{theirs['id']}", {"crn": "1"}, h, 1).status_code == 403
    )
    # Read-only roles read in scope but cannot manage or search accounts.
    stakeholder = app.test_client()
    _, sh = sign_in_as(stakeholder, STAKEHOLDER)
    mine = _ok(_section(w, director, h, "07"))
    listed = _ok(_get(stakeholder, f"/api/v1/sections?term={w.fall['id']}"), 200)
    assert mine["id"] in [s["id"] for s in listed]
    assert next(s for s in listed if s["id"] == mine["id"])["can_manage"] is False
    assert _get(stakeholder, "/api/v1/instructors?q=syn").status_code == 403
    assert _post(stakeholder, f"/api/v1/sections/{mine['id']}/required", {}, sh).status_code == 403


def test_ac_11_3_groups_of_one_course_and_term(
    world: World, app: Flask, sign_in_as: Any, make_user: Any
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    a, b = _ok(_section(w, director, h, "01")), _ok(_section(w, director, h, "02"))
    spring = _ok(_section(w, director, h, "03", term=w.spring["id"]))
    uid, _ = make_user()
    _ok(_post(director, f"/api/v1/sections/{b['id']}/instructors", {"user_id": uid}, h), 200)
    body = {
        "label": "Combined shell",
        "canvas_course_id": "77",
        "section_ids": [a["id"], spring["id"]],
    }
    assert _post(director, "/api/v1/section-groups", body, h).status_code == 422  # other term
    group = _ok(
        _post(director, "/api/v1/section-groups", {**body, "section_ids": [a["id"], b["id"]]}, h)
    )
    assert (
        _post(
            director, "/api/v1/section-groups", {**body, "section_ids": [a["id"], b["id"]]}, h
        ).status_code
        == 422
    )
    groups = _ok(_get(director, f"/api/v1/section-groups?term={w.fall['id']}"), 200)
    mine = next(g for g in groups if g["id"] == group["id"])
    assert [s["section_number"] for s in mine["sections"]] == ["01", "02"] and mine[
        "status"
    ] == "not_started"
    # The group is its own reporting unit; its instructors are its sections' instructors.
    progress = _ok(_get(director, f"/api/v1/sections/progress?term={w.fall['id']}"), 200)
    assert ("group", "Combined shell") in [(p["unit_kind"], p["label"]) for p in progress]
    assert (
        _ok(_get(director, f"/api/v1/sections/{a['id']}"), 200)["group_label"] == "Combined shell"
    )


def test_ac_11_4_and_11_5_not_required_and_progress(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    a, b = _ok(_section(w, director, h, "01")), _ok(_section(w, director, h, "80"))

    def required(s: dict[str, Any], on: bool, reason: str | None = None) -> Any:
        return _post(
            director, f"/api/v1/sections/{s['id']}/required", {"required": on, "reason": reason}, h
        )

    assert required(b, False).status_code == 422  # a reason is needed
    assert _ok(required(b, False, "Independent study; not assessed."), 200) == {
        "status": "not_required"
    }
    progress = {
        p["section_id"]: p
        for p in _ok(_get(director, f"/api/v1/sections/progress?term={w.fall['id']}"), 200)
    }
    assert (
        progress[a["id"]]["status"] == "not_started"
        and progress[b["id"]]["status"] == "not_required"
    )
    assert progress[a["id"]]["pending_assignment"] is True  # AC-06.5: identified in the view
    assert (
        _ok(_get(director, f"/api/v1/sections/{b['id']}"), 200)["status_reason"]
        == "Independent study; not assessed."
    )
    # The audit event names the unit but carries no free text (database design §7.3).
    event = next(
        e for e in _events(app_engine, "unit_assessment", _unit_assessment(app_engine, b["id"]))
    )
    assert event.action == "assessment_not_required" and event.reason is None
    assert "Independent" not in json.dumps(event.new_values)
    assert _ok(required(b, True), 200) == {"status": "not_started"}
    assert required(b, True).status_code == 422


def _unit_assessment(engine: Engine, section_id: int) -> int:
    with engine.connect() as conn:
        return int(
            conn.execute(
                text(
                    "SELECT ua.id FROM unit_assessment ua"
                    " JOIN reporting_unit ru ON ru.id = ua.reporting_unit_id"
                    " WHERE ru.section_id = :s"
                ),
                {"s": section_id},
            ).scalar_one()
        )


def test_ac_11_6_sections_bind_to_versions_in_effect_at_their_term(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    clo = _clo(w, director, h, "CLO 1")
    plo = _plo(w, director, h, w.cs, "PLO 1")
    _ok(_map(w, director, h, w.cs, clo, plo))
    _ok(
        _post(
            director,
            f"/api/v1/clos/{clo}/changes",
            {
                "change_class": "revision",
                "code": "CLO 1",
                "description": "Revised.",
                "effective_from_term_id": w.spring["id"],
                "comparable_to_previous": False,
            },
            h,
        )
    )
    session = _ok(
        _post(
            w.admin,
            "/api/v1/terms",
            {
                "parent_term_id": w.fall["id"],
                "code": f"FS{w.tag}",
                "name": "Fall session",
                "term_type": "session",
                "academic_year": "2025-2026",
                "start_date": "2025-08-25",
                "end_date": "2025-10-17",
                "sequence": None,
                "submission_deadline": None,
            },
            w.h,
        )
    )
    fall = _ok(_section(w, director, h, "01"))
    spring = _ok(_section(w, director, h, "01", term=w.spring["id"]))
    accel = _ok(_section(w, director, h, "A1", term=session["id"]))
    versions = lambda s: _ok(_get(director, f"/api/v1/sections/{s['id']}/versions"), 200)  # noqa: E731
    assert [c["version_no"] for c in versions(fall)["clos"]] == [1]
    assert [c["version_no"] for c in versions(spring)["clos"]] == [2]
    assert [c["version_no"] for c in versions(accel)["clos"]] == [1]  # a session reads its term's
    assert [(m["plo_code"], m["confirmation"]) for m in versions(fall)["mappings"]] == [
        ("PLO 1", "confirmed")
    ]


def test_ac_11_2_and_11_9_bulk_section_import(
    world: World, app: Flask, sign_in_as: Any, make_user: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    course = _ok(_get(w.admin, f"/api/v1/courses/{w.course}"), 200)
    _, alice = make_user()
    _, bob = make_user()
    _ok(_section(w, director, h, "05"))
    term = w.fall["code"]

    def row(section: str, *instructors: str, **kw: Any) -> dict[str, Any]:
        return {
            "subject": course["subject"],
            "number": "201",
            "term": term,
            "section_number": section,
            "crn": None,
            "canvas_section_id": None,
            "instructors": list(instructors),
            **kw,
        }

    rows = [
        row("01", alice, bob),
        row("02", alice),
        row("03", "no-such-user"),
        row("04", number="999"),
        row("06", term="NOPE"),
        row("05"),
        row("07"),
        row("07"),
    ]
    r = _ok(_post(director, "/api/v1/sections/import", {"rows": rows}, h), 200)
    reasons = [x["reason"] for x in r["results"]]
    assert (r["created"], r["rejected"]) == (2, 6)
    assert reasons[2] == "The instructor 'no-such-user' has no account."
    assert reasons[3].startswith("Unknown course") and reasons[4] == "Unknown term NOPE."
    assert "already exists" in reasons[5]
    assert reasons[6] == reasons[7] == "The section repeats in the file."
    first = _ok(_get(director, f"/api/v1/sections/{r['results'][0]['section_id']}"), 200)
    assert {i["username"] for i in first["instructors"]} == {alice, bob}
    with app_engine.connect() as conn:
        assert (
            conn.execute(
                text("SELECT id FROM user_account WHERE username = 'no-such-user'")
            ).first()
            is None
        )
        numbers = set(
            conn.execute(
                text("SELECT section_number FROM section WHERE course_id = :c AND term_id = :t"),
                {"c": w.course, "t": w.fall["id"]},
            ).scalars()
        )
        audit_row = conn.execute(
            text(
                "SELECT new_values FROM audit_event WHERE action = 'section_import'"
                " ORDER BY id DESC LIMIT 1"
            )
        ).scalar_one()
    assert numbers == {"01", "02", "05"}  # nothing from invalid rows
    counts = audit_row if isinstance(audit_row, dict) else json.loads(audit_row)
    assert counts == {"rows": 8, "created": 2, "rejected": 6}
    # A Director's row for a course outside their scope is rejected; stakeholders cannot import.
    math_dir, mh = w.director(app, sign_in_as, w.math)
    foreign_subject = f"G{w.tag}"[:10]
    _ok(
        _post(
            w.admin,
            "/api/v1/courses",
            {
                "subject": foreign_subject,
                "number": "100",
                "title": "CS only",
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
    )
    r = _ok(
        _post(
            math_dir,
            "/api/v1/sections/import",
            {"rows": [{**row("01"), "subject": foreign_subject, "number": "100"}]},
            mh,
        ),
        200,
    )
    assert r["results"][0]["reason"] == "The course is outside your scope."
    stakeholder = app.test_client()
    _, sh = sign_in_as(stakeholder, STAKEHOLDER)
    assert (
        _post(stakeholder, "/api/v1/sections/import", {"rows": [row("09")]}, sh).status_code == 403
    )


def test_i4_001_bound_mappings_are_only_applicable_paths(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    """REV-034 I4-001: for a section's term, a mapping is listed only if its CLO and PLO are
    in effect and active and the program's curriculum includes the course then. A mapping
    awaiting confirmation is listed with that state."""
    w = world
    cs_dir, h = w.director(app, sign_in_as, w.cs)
    math_dir, mh = w.director(app, sign_in_as, w.math)
    kept, dropped = _clo(w, cs_dir, h, "CLO 1"), _clo(w, cs_dir, h, "CLO 2")
    cs_plo, math_plo = _plo(w, cs_dir, h, w.cs, "PLO 1"), _plo(w, math_dir, mh, w.math, "MATH 1")
    for clo in (kept, dropped):
        _ok(_map(w, cs_dir, h, w.cs, clo, cs_plo))
        _ok(_map(w, math_dir, mh, w.math, clo, math_plo))
    # From spring: CLO 2 is discontinued, and MATH's curriculum no longer includes the course.
    _ok(
        _post(
            cs_dir,
            f"/api/v1/clos/{dropped}/changes",
            {"change_class": "discontinuation", "effective_from_term_id": w.spring["id"]},
            h,
        )
    )
    _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/curriculum/{w.math}",
            {"active": False, "requirement": "elective", "effective_from_term_id": w.spring["id"]},
            w.h,
        )
    )
    fall = _ok(_section(w, cs_dir, h, "01"))
    spring = _ok(_section(w, cs_dir, h, "01", term=w.spring["id"]))

    def paths(s: dict[str, Any]) -> set[tuple[int, str, str]]:
        v = _ok(_get(cs_dir, f"/api/v1/sections/{s['id']}/versions"), 200)
        return {(m["clo_id"], m["program_code"], m["confirmation"]) for m in v["mappings"]}

    cs_code, math_code = f"CS{w.tag}", f"MA{w.tag}"
    assert paths(fall) == {
        (kept, cs_code, "confirmed"),
        (kept, math_code, "confirmed"),
        (dropped, cs_code, "confirmed"),
        (dropped, math_code, "confirmed"),
    }
    assert paths(spring) == {(kept, cs_code, "confirmed")}
    v = _ok(_get(cs_dir, f"/api/v1/sections/{spring['id']}/versions"), 200)
    assert [c["clo_id"] for c in v["clos"]] == [kept]

    # A mapping needing confirmation stays listed, with its state (it does not yet count).
    summer = _ok(_section(w, cs_dir, h, "01", term=w.summer["id"]))
    _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/curriculum/{w.math}",
            {"active": True, "requirement": "elective", "effective_from_term_id": w.summer["id"]},
            w.h,
        )
    )
    _ok(
        _post(
            cs_dir,
            f"/api/v1/clos/{kept}/changes",
            {
                "change_class": "revision",
                "code": "CLO 1",
                "description": "Revised.",
                "effective_from_term_id": w.summer["id"],
                "comparable_to_previous": False,
            },
            h,
        )
    )
    assert (kept, math_code, "needs_confirmation") in paths(summer)
