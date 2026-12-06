"""I-3 curriculum: courses and inclusions, the responsible program, CLOs and PLOs with the
change dialog, targets, performance categories, framework adoption, mappings, confirmations,
the curriculum map, gap analysis, expected evidence and bulk course import (plan §10.2,
I-3 row). Synthetic data only."""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from argos.audit import service as audit
from argos.settings import service as settings_service
from tests.api.conftest import ADMIN, STAKEHOLDER

HTTPS = "https://localhost"


def _post(c: FlaskClient, path: str, body: Any, h: dict[str, str], **kw: Any) -> Any:
    return c.post(path, json=body, headers={**h, **kw.pop("headers", {})}, base_url=HTTPS)


def _get(c: FlaskClient, path: str) -> Any:
    return c.get(path, base_url=HTTPS)


def _ok(r: Any, status: int = 201) -> Any:
    assert r.status_code == status, r.get_json()
    return r.get_json()


def _events(engine: Engine, etype: str, eid: Any) -> list[audit.AuditEvent]:
    with engine.connect() as conn:
        return audit.events_for(conn, etype, eid)


@dataclass
class World:
    """A college with two departments, Computing (owning CS and CSC 201) and Mathematics
    (owning MATH); two consecutive terms; CSC 201 in both curricula."""

    admin: FlaskClient
    h: dict[str, str]
    tag: str
    computing: int
    mathematics: int
    cs: int
    math: int
    fall: dict[str, Any]
    spring: dict[str, Any]
    summer: dict[str, Any]
    course: int

    def director(self, app: Flask, sign_in_as: Any, program: int, access: str = "manage") -> Any:
        c = app.test_client()
        _, h = sign_in_as(
            c,
            {"role": "director", "access": access, "scope_type": "program", "program_id": program},
        )
        return c, h


@pytest.fixture
def world(app: Flask, sign_in_as: Any) -> World:
    admin = app.test_client()
    _, h = sign_in_as(admin, ADMIN)
    t = secrets.token_hex(3).upper()
    college = _ok(
        _post(
            admin,
            "/api/v1/org-units",
            {"unit_type": "college", "code": f"COL{t}", "name": f"College {t}"},
            h,
        )
    )
    units = {
        key: _ok(
            _post(
                admin,
                "/api/v1/org-units",
                {
                    "unit_type": "department",
                    "code": f"{key}{t}",
                    "name": f"{name} {t}",
                    "parent_id": college["id"],
                },
                h,
            )
        )["id"]
        for key, name in (("CMP", "Computing"), ("MTH", "Mathematics"))
    }
    programs = {
        key: _ok(
            _post(
                admin,
                "/api/v1/programs",
                {
                    "code": f"{key}{t}",
                    "name": f"{key} program {t}",
                    "level": "undergraduate",
                    "owning_unit_id": units[unit],
                },
                h,
            )
        )["id"]
        for key, unit in (("CS", "CMP"), ("MA", "MTH"))
    }
    seq = secrets.randbelow(10**8) + 2 * 10**8
    terms = [
        _ok(
            _post(
                admin,
                "/api/v1/terms",
                {
                    "code": f"{code}{t}",
                    "name": f"{name} {t}",
                    "term_type": kind,
                    "academic_year": "2025-2026",
                    "start_date": start,
                    "end_date": end,
                    "sequence": seq + i,
                    "submission_deadline": None,
                },
                h,
            )
        )
        for i, (code, name, kind, start, end) in enumerate(
            (
                ("FA", "Fall", "fall", "2025-08-25", "2025-12-12"),
                ("SP", "Spring", "spring", "2026-01-12", "2026-05-08"),
                ("SU", "Summer", "summer", "2026-05-18", "2026-08-07"),
            )
        )
    ]
    course = _ok(
        _post(
            admin,
            "/api/v1/courses",
            {
                "subject": f"C{t}"[:10],
                "number": "201",
                "title": "Data Structures",
                "credits": "3",
                "owning_unit_id": units["CMP"],
                "first_effective_term_id": terms[0]["id"],
                "inclusions": [
                    {
                        "program_id": programs["CS"],
                        "effective_from_term_id": terms[0]["id"],
                        "requirement": "required",
                    },
                    {
                        "program_id": programs["MA"],
                        "effective_from_term_id": terms[0]["id"],
                        "requirement": "elective",
                    },
                ],
            },
            h,
        )
    )["id"]
    return World(
        admin,
        h,
        t,
        units["CMP"],
        units["MTH"],
        programs["CS"],
        programs["MA"],
        terms[0],
        terms[1],
        terms[2],
        course,
    )


def _clo(w: World, c: FlaskClient, h: dict[str, str], code: str, course: int | None = None) -> int:
    return _ok(
        _post(
            c,
            f"/api/v1/courses/{course or w.course}/clos",
            {
                "code": code,
                "description": f"Synthetic {code} text.",
                "effective_from_term_id": w.fall["id"],
            },
            h,
        )
    )["id"]


def _plo(w: World, c: FlaskClient, h: dict[str, str], program: int, code: str) -> int:
    return _ok(
        _post(
            c,
            f"/api/v1/programs/{program}/plos",
            {
                "code": code,
                "title": f"{code} title",
                "description": f"Synthetic {code}.",
                "effective_from_term_id": w.fall["id"],
            },
            h,
        )
    )["id"]


def _map(
    w: World,
    c: FlaskClient,
    h: dict[str, str],
    program: int,
    clo: int,
    plo: int,
    active: bool = True,
    term: int | None = None,
) -> Any:
    return _post(
        c,
        f"/api/v1/programs/{program}/clo-mappings",
        {
            "clo_id": clo,
            "plo_id": plo,
            "active": active,
            "effective_from_term_id": term or w.fall["id"],
        },
        h,
    )


# --- Courses, inclusions and the responsible program -----------------------------------------


def test_ac_06_1_06_2_06_5_06_6_courses_inclusions_and_responsible_program(
    world: World, app_engine: Engine
) -> None:
    w = world
    course = _ok(_get(w.admin, f"/api/v1/courses/{w.course}"), 200)
    assert course["responsible_program_id"] is None  # pending assignment (AC-06.5)
    assert {(i["program_id"], i["requirement"]) for i in course["inclusions"]} == {
        (w.cs, "required"),
        (w.math, "elective"),
    }
    # A pending course can have CLOs (AC-06.5, I-3 part).
    _clo(w, w.admin, w.h, "CLO 1")
    # Stored once: no duplicate subject + number.
    dup = _post(
        w.admin,
        "/api/v1/courses",
        {
            "subject": course["subject"],
            "number": "201",
            "title": "Again",
            "credits": "3",
            "owning_unit_id": w.computing,
            "first_effective_term_id": w.fall["id"],
        },
        w.h,
    )
    assert dup.status_code == 409

    # The responsible program must be in the curriculum; only Administrators set it.
    put = lambda body, v: w.admin.put(  # noqa: E731
        f"/api/v1/courses/{w.course}/responsible-program",
        json=body,
        headers={**w.h, "If-Match": str(v)},
        base_url=HTTPS,
    )
    other = _ok(
        _post(
            w.admin,
            "/api/v1/programs",
            {
                "code": f"OT{w.tag}",
                "name": "Other",
                "level": "graduate",
                "owning_unit_id": w.computing,
            },
            w.h,
        )
    )
    assert put({"program_id": other["id"]}, course["version"]).status_code == 422
    course = _ok(put({"program_id": w.cs}, course["version"]), 200)
    assert course["responsible_program_id"] == w.cs
    assert _events(app_engine, "course", w.course)[-1].action == "responsible_program_changed"

    # AC-06.6: CS's inclusion cannot end while CS is responsible.
    end = {"active": False, "requirement": "required", "effective_from_term_id": w.spring["id"]}
    refused = _post(w.admin, f"/api/v1/courses/{w.course}/curriculum/{w.cs}", end, w.h)
    assert refused.status_code == 422 and "AC-06.6" in refused.get_json()["detail"]
    course = _ok(put({"program_id": None}, course["version"]), 200)
    assert course["responsible_program_id"] is None
    _ok(_post(w.admin, f"/api/v1/courses/{w.course}/curriculum/{w.cs}", end, w.h))

    # AC-06.2: required or elective, changed by a new version; history kept.
    change = {"active": True, "requirement": "required", "effective_from_term_id": w.spring["id"]}
    _ok(_post(w.admin, f"/api/v1/courses/{w.course}/curriculum/{w.math}", change, w.h))
    course = _ok(_get(w.admin, f"/api/v1/courses/{w.course}"), 200)
    by_program = {i["program_id"]: i for i in course["inclusions"]}
    assert by_program[w.cs]["active"] is False
    assert [v["active"] for v in by_program[w.cs]["versions"]] == [True, False]
    assert [v["requirement"] for v in by_program[w.math]["versions"]] == ["elective", "required"]
    # A course in no current curriculum of a program cannot get it as responsible.
    assert put({"program_id": w.cs}, course["version"]).status_code == 422
    actions = [e.action for e in _events(app_engine, "course", w.course)]
    assert actions.count("curriculum_inclusion_changed") == 2 and actions[0] == "course_created"


def test_ac_06_4_a_course_holds_only_its_attributes(app_engine: Engine) -> None:
    """CRS-006: no prerequisites, catalogue text, scheduling or approval workflow."""
    with app_engine.connect() as conn:
        columns = set(
            conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns"
                    " WHERE table_schema = DATABASE() AND table_name = 'course'"
                )
            ).scalars()
        )
    assert columns == {
        "id", "subject", "number", "title", "credits", "owning_unit_id",
        "first_effective_term_id", "status", "responsible_program_id", "row_version",
    }  # fmt: skip


def test_directors_manage_courses_only_in_their_curricula(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    w = world
    cs_dir, h = w.director(app, sign_in_as, w.cs)
    body = {
        "subject": f"D{w.tag}"[:10],
        "number": "301",
        "title": "Algorithms",
        "credits": "3",
        "owning_unit_id": w.computing,
        "first_effective_term_id": w.fall["id"],
    }
    # A Director's course must be in a curriculum they manage, without a responsible program.
    assert _post(cs_dir, "/api/v1/courses", body, h).status_code == 403
    inc = [
        {"program_id": w.math, "effective_from_term_id": w.fall["id"], "requirement": "elective"}
    ]
    assert _post(cs_dir, "/api/v1/courses", {**body, "inclusions": inc}, h).status_code == 403
    inc = [{"program_id": w.cs, "effective_from_term_id": w.fall["id"], "requirement": "required"}]
    assert (
        _post(
            cs_dir,
            "/api/v1/courses",
            {**body, "inclusions": inc, "responsible_program_id": w.cs},
            h,
        ).status_code
        == 403
    )
    created = _ok(_post(cs_dir, "/api/v1/courses", {**body, "inclusions": inc}, h))
    detail = _ok(_get(cs_dir, f"/api/v1/courses/{created['id']}"), 200)
    assert detail["responsible_program_id"] is None and detail["can_manage"] is True
    assert detail["can_assign_responsible"] is False
    # The Director cannot change MATH's curriculum or assign a responsible program.
    end = {"active": True, "requirement": "elective", "effective_from_term_id": w.fall["id"]}
    assert (
        _post(cs_dir, f"/api/v1/courses/{created['id']}/curriculum/{w.math}", end, h).status_code
        == 403
    )
    r = cs_dir.put(
        f"/api/v1/courses/{created['id']}/responsible-program",
        json={"program_id": w.cs},
        headers={**h, "If-Match": str(detail["version"])},
        base_url=HTTPS,
    )
    assert r.status_code == 403
    # Edit attributes in scope; not a course only in MATH's curriculum.
    r = cs_dir.patch(
        f"/api/v1/courses/{created['id']}",
        json={"title": "Algorithms I"},
        headers={**h, "If-Match": str(detail["version"])},
        base_url=HTTPS,
    )
    assert _ok(r, 200)["title"] == "Algorithms I"


# --- Bulk course import (AC-11.8, AC-11.9) ------------------------------------------------


def test_ac_11_8_and_11_9_bulk_course_import(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    cs, ma = f"CS{w.tag}", f"MA{w.tag}"
    unit = f"CMP{w.tag}"
    term = w.fall["code"]
    subject = f"I{w.tag}"[:10]

    def row(number: str, curricula: list[str], responsible: str = "", **kw: Any) -> dict[str, Any]:
        return {
            "subject": subject,
            "number": number,
            "title": f"Course {number}",
            "credits": "3",
            "owning_unit": unit,
            "first_term": term,
            "status": "active",
            "curricula": [
                {"program": p, "term": term, "requirement": "required"} for p in curricula
            ],
            "responsible_program": responsible,
            **kw,
        }

    r = _ok(
        _post(
            w.admin,
            "/api/v1/courses/import",
            {
                "rows": [
                    row("410", [cs, ma], cs),
                    row("411", [ma], cs),
                    row("414", [cs], owning_unit="NOPE"),
                    row("415", [cs]),
                    row("415", [cs]),
                ]
            },
            w.h,
        ),
        200,
    )
    assert (r["created"], r["rejected"]) == (1, 4)
    results = {x["row"]: x for x in r["results"]}
    assert (
        results[1]["created"]
        and results[2]["reason"]
        == "The responsible program is not among the row's curriculum programs."
    )
    assert "Unknown owning unit" in results[3]["reason"]
    assert (
        "repeats in the file" in results[4]["reason"]
        and "repeats in the file" in results[5]["reason"]
    )
    c410 = _ok(_get(w.admin, f"/api/v1/courses/{results[1]['course_id']}"), 200)
    assert c410["responsible_program_id"] == w.cs and len(c410["inclusions"]) == 2

    director, h = w.director(app, sign_in_as, w.cs)
    r = _ok(
        _post(
            director,
            "/api/v1/courses/import",
            {"rows": [row("412", [cs]), row("413", [cs], cs), row("416", [ma]), row("410", [cs])]},
            h,
        ),
        200,
    )
    reasons = [x["reason"] for x in r["results"]]
    assert r["results"][0]["created"] and r["created"] == 1
    assert reasons[1] == "Only an Administrator assigns a responsible program."
    assert reasons[2] == "You can add a course only to the curricula of programs you manage."
    assert "already exists" in reasons[3]
    c412 = _ok(_get(director, f"/api/v1/courses/{r['results'][0]['course_id']}"), 200)
    assert c412["responsible_program_id"] is None  # pending assignment
    # Atomic rows: nothing from a rejected row exists.
    with app_engine.connect() as conn:
        assert not conn.execute(
            text("SELECT id FROM course WHERE subject = :s AND number IN ('411','413','416')"),
            {"s": subject},
        ).first()
        counts = [
            value
            for (value,) in conn.execute(
                text(
                    "SELECT new_values FROM audit_event WHERE action = 'course_import'"
                    " ORDER BY id DESC LIMIT 2"
                )
            ).all()
        ]
    assert [c if isinstance(c, dict) else json.loads(c) for c in counts] == [
        {"rows": 4, "created": 1, "rejected": 3},
        {"rows": 5, "created": 1, "rejected": 4},
    ]
    # AC-11.9: only users who may create courses can import.
    stakeholder = app.test_client()
    _, sh = sign_in_as(stakeholder, STAKEHOLDER)
    assert (
        _post(stakeholder, "/api/v1/courses/import", {"rows": [row("417", [cs])]}, sh).status_code
        == 403
    )


# --- PLOs, the change dialog and versions -------------------------------------------------


def test_ac_07_4_and_07_2_plos_and_the_change_dialog(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    reader, rh = w.director(app, sign_in_as, w.cs, access="read")
    math_dir, mh = w.director(app, sign_in_as, w.math)
    # AC-07.4: a Director with manage scope creates a PLO; others cannot (refused before
    # the body is validated, AC-03.4).
    assert _post(reader, f"/api/v1/programs/{w.cs}/plos", {}, rh).status_code == 403
    assert _post(math_dir, f"/api/v1/programs/{w.cs}/plos", {}, mh).status_code == 403
    plo = _plo(w, director, h, w.cs, "PLO 1")
    assert (
        _post(
            director,
            f"/api/v1/programs/{w.cs}/plos",
            {
                "code": "PLO 1",
                "title": "x",
                "description": "y",
                "effective_from_term_id": w.fall["id"],
            },
            h,
        ).status_code
        == 409
    )

    listed = _ok(_get(reader, f"/api/v1/programs/{w.cs}/plos?term={w.fall['id']}"), 200)
    v1 = listed[0]["in_effect"]
    assert (v1["code"], v1["change_class"], v1["status"]) == ("PLO 1", "initial", "active")

    change = lambda body: _post(director, f"/api/v1/plos/{plo}/changes", body, h)  # noqa: E731
    # Correction: wording only, in place, no new version.
    _ok(change({"change_class": "correction", "version_id": v1["id"], "title": "Analyze problems"}))
    # Revision: a later term and a comparability declaration (D-032).
    rev = {
        "change_class": "revision",
        "code": "PLO 1",
        "title": "Analyze complex problems",
        "description": "Revised.",
        "effective_from_term_id": w.fall["id"],
        "comparable_to_previous": False,
    }
    assert change(rev).status_code == 422  # not a later term
    assert (
        change(
            {**rev, "effective_from_term_id": w.spring["id"], "comparable_to_previous": True}
        ).status_code
        == 422
    )  # no justification
    _ok(change({**rev, "effective_from_term_id": w.spring["id"]}))
    fall = _ok(_get(director, f"/api/v1/programs/{w.cs}/plos?term={w.fall['id']}"), 200)[0][
        "in_effect"
    ]
    spring = _ok(_get(director, f"/api/v1/programs/{w.cs}/plos?term={w.spring['id']}"), 200)[0][
        "in_effect"
    ]
    assert (fall["version_no"], fall["title"]) == (1, "Analyze problems")  # AC-07.1 part
    assert (spring["version_no"], spring["change_class"], spring["comparable_to_previous"]) == (
        2,
        "revision",
        False,
    )

    # Replacement: a new outcome naming its predecessor; the old one is discontinued.
    plo2 = _plo(w, director, h, w.cs, "PLO 2")
    r = _ok(
        change := _post(
            director,
            f"/api/v1/plos/{plo2}/changes",
            {
                "change_class": "replacement",
                "code": "PLO 2",
                "title": "New",
                "description": "Replacement.",
                "effective_from_term_id": w.spring["id"],
            },
            h,
        )
    )
    del change
    spring_list = {
        p["id"]: p
        for p in _ok(_get(director, f"/api/v1/programs/{w.cs}/plos?term={w.spring['id']}"), 200)
    }
    assert spring_list[plo2]["in_effect"]["status"] == "discontinued"
    assert spring_list[r["replacement_id"]]["replaces_id"] == plo2
    # Discontinuation.
    _ok(
        _post(
            director,
            f"/api/v1/plos/{plo}/changes",
            {"change_class": "discontinuation", "effective_from_term_id": w.spring["id"]},
            h,
        )
    )
    actions = [e.action for e in _events(app_engine, "plo", plo)]
    assert actions == ["plo_created", "plo_corrected", "plo_revised", "plo_discontinued"]
    # A comparable revision keeps its justification (D-032).
    plo3 = _plo(w, director, h, w.cs, "PLO 3")
    _ok(
        _post(
            director,
            f"/api/v1/plos/{plo3}/changes",
            {
                **rev,
                "code": "PLO 3",
                "effective_from_term_id": w.spring["id"],
                "comparable_to_previous": True,
                "justification": "Same construct, clearer wording.",
            },
            h,
        )
    )
    revised = _events(app_engine, "plo", plo3)[-1]
    assert revised.new_values["comparable_to_previous"] is True
    assert revised.reason == "Same construct, clearer wording."


# --- Targets (AC-07.3, AC-07.5) and performance categories (MR-44) -------------------------


def test_ac_07_3_and_07_5_target_precedence(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    plo1, plo2 = _plo(w, director, h, w.cs, "PLO 1"), _plo(w, director, h, w.cs, "PLO 2")
    targets = lambda term: _ok(_get(director, f"/api/v1/programs/{w.cs}/targets?term={term}"), 200)  # noqa: E731
    with app_engine.connect() as conn:
        institution = settings_service.resolve(conn, w.fall["id"])
    # AC-07.3: with nothing set, the institutional values apply.
    t = targets(w.fall["id"])
    assert t["program"]["mean_target"] == {
        "value": str(institution["mean_target"].value),
        "source": "institution",
    }

    set_ = lambda body: _post(director, f"/api/v1/programs/{w.cs}/targets", body, h)  # noqa: E731
    _ok(
        set_(
            {
                "key": "mean_target",
                "value": "3.75",
                "effective_from_term_id": w.fall["id"],
                "plo_id": None,
            }
        )
    )
    _ok(
        set_(
            {
                "key": "mean_target",
                "value": "4.00",
                "effective_from_term_id": w.fall["id"],
                "plo_id": plo2,
            }
        )
    )
    t = targets(w.fall["id"])
    by_plo = {p["plo_id"]: p["targets"] for p in t["plos"]}
    assert by_plo[plo2]["mean_target"] == {"value": "4.0000", "source": "plo"}
    assert by_plo[plo1]["mean_target"] == {"value": "3.7500", "source": "program"}
    # Each measure resolves separately: the threshold still comes from the institution.
    assert by_plo[plo2]["observation_threshold"]["source"] == "institution"
    # Versioned by term: a change from spring leaves fall alone; clearing falls back.
    _ok(
        set_(
            {
                "key": "mean_target",
                "value": None,
                "effective_from_term_id": w.spring["id"],
                "plo_id": plo2,
            }
        )
    )
    assert {p["plo_id"]: p["targets"] for p in targets(w.spring["id"])["plos"]}[plo2][
        "mean_target"
    ]["source"] == "program"
    assert {p["plo_id"]: p["targets"] for p in targets(w.fall["id"])["plos"]}[plo2]["mean_target"][
        "value"
    ] == "4.0000"
    assert (
        set_(
            {
                "key": "mean_target",
                "value": "5.5",
                "effective_from_term_id": w.fall["id"],
                "plo_id": None,
            }
        ).status_code
        == 422
    )
    assert (
        set_(
            {
                "key": "low_n_threshold",
                "value": "3",
                "effective_from_term_id": w.fall["id"],
                "plo_id": None,
            }
        ).status_code
        == 422
    )
    events = _events(app_engine, "plo", plo2)
    assert [e.action for e in events if e.action == "target_changed"] == ["target_changed"] * 2


def test_mr_44_performance_categories_by_term(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    initial = _ok(_get(director, f"/api/v1/programs/{w.cs}/categories?term={w.fall['id']}"), 200)
    assert initial["version_no"] is None
    assert [(c["label"], c["lower_bound"]) for c in initial["categories"]] == [
        ("Below", "0"), ("Approaching", "2"), ("Meets", "3"), ("Exceeds", "4"),
    ]  # fmt: skip
    new = [
        {"label": "Developing", "lower_bound": "0"},
        {"label": "Proficient", "lower_bound": "3.5"},
    ]
    post = lambda cats: _post(  # noqa: E731
        director,
        f"/api/v1/programs/{w.cs}/categories",
        {"effective_from_term_id": w.spring["id"], "categories": cats},
        h,
    )
    assert (
        post([{"label": "A", "lower_bound": "1"}, {"label": "B", "lower_bound": "3"}]).status_code
        == 422
    )
    assert (
        post([{"label": "A", "lower_bound": "0"}, {"label": "B", "lower_bound": "0"}]).status_code
        == 422
    )
    _ok(post(new))
    spring = _ok(_get(director, f"/api/v1/programs/{w.cs}/categories?term={w.spring['id']}"), 200)
    assert spring["version_no"] == 1 and [c["label"] for c in spring["categories"]] == [
        "Developing",
        "Proficient",
    ]
    assert (
        _ok(_get(director, f"/api/v1/programs/{w.cs}/categories?term={w.fall['id']}"), 200)[
            "version_no"
        ]
        is None
    )
    assert _events(app_engine, "program", w.cs)[-1].action == "categories_changed"
    math_dir, mh = w.director(app, sign_in_as, w.math)
    assert _post(math_dir, f"/api/v1/programs/{w.cs}/categories", {}, mh).status_code == 403


# --- CLOs, shared CLOs and confirmations (AC-08.1 – AC-08.4) --------------------------------


def test_ac_08_1_to_08_4_clos_shared_and_confirmations(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    cs_dir, h = w.director(app, sign_in_as, w.cs)
    math_dir, mh = w.director(app, sign_in_as, w.math)
    # AC-08.1: the owning unit's Director (CS is owned by Computing) maintains CLOs;
    # Mathematics can map to them but not modify them.
    clo = _clo(w, cs_dir, h, "CLO 2")
    assert _post(math_dir, f"/api/v1/courses/{w.course}/clos", {}, mh).status_code == 403
    assert _post(math_dir, f"/api/v1/clos/{clo}/changes", {}, mh).status_code == 403
    assert _ok(_get(math_dir, f"/api/v1/courses/{w.course}"), 200)["can_manage_clos"] is False
    cs_plo, math_plo = _plo(w, cs_dir, h, w.cs, "PLO 2"), _plo(w, math_dir, mh, w.math, "MATH 1")
    _ok(_map(w, cs_dir, h, w.cs, clo, cs_plo))
    _ok(_map(w, math_dir, mh, w.math, clo, math_plo))
    # AC-08.3: an optional CLO target applies in every program mapping the CLO.
    _ok(
        _post(
            cs_dir,
            f"/api/v1/clos/{clo}/targets",
            {"key": "mean_target", "value": "3.9", "effective_from_term_id": w.fall["id"]},
            h,
        )
    )
    t = _ok(_get(math_dir, f"/api/v1/clos/{clo}/targets?term={w.fall['id']}"), 200)
    assert t["targets"]["mean_target"] == {"value": "3.9000", "source": "clo"}

    # CS is the course's responsible program (D-121: its own mapping is not flagged). A
    # second Computing program, IT, maps the CLO too: same unit, still flagged (I3-002).
    detail = _ok(_get(w.admin, f"/api/v1/courses/{w.course}"), 200)
    _ok(
        w.admin.put(
            f"/api/v1/courses/{w.course}/responsible-program",
            json={"program_id": w.cs},
            headers={**w.h, "If-Match": str(detail["version"])},
            base_url=HTTPS,
        ),
        200,
    )
    it = _ok(
        _post(
            w.admin,
            "/api/v1/programs",
            {
                "code": f"IT{w.tag}",
                "name": "IT",
                "level": "undergraduate",
                "owning_unit_id": w.computing,
            },
            w.h,
        )
    )["id"]
    _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/curriculum/{it}",
            {"active": True, "requirement": "elective", "effective_from_term_id": w.fall["id"]},
            w.h,
        )
    )
    it_plo = _plo(w, w.admin, w.h, it, "IT 1")
    _ok(_map(w, w.admin, w.h, it, clo, it_plo))

    # AC-08.2: CS's owning unit revises CLO 2 from spring; MATH's and IT's mappings need
    # confirmation; the responsible program's does not.
    r = _ok(
        _post(
            cs_dir,
            f"/api/v1/clos/{clo}/changes",
            {
                "change_class": "revision",
                "code": "CLO 2",
                "description": "Revised synthetic text.",
                "effective_from_term_id": w.spring["id"],
                "comparable_to_previous": False,
            },
            h,
        )
    )
    assert len(r["flagged_mapping_ids"]) == 2
    it_spring = _ok(_get(w.admin, f"/api/v1/programs/{it}/map?term={w.spring['id']}"), 200)
    assert [m["confirmation"] for m in it_spring["mappings"]] == ["needs_confirmation"]
    fall_map = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/map?term={w.fall['id']}"), 200)
    spring_map = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/map?term={w.spring['id']}"), 200)
    assert [m["confirmation"] for m in fall_map["mappings"]] == ["confirmed"]
    assert [m["confirmation"] for m in spring_map["mappings"]] == ["needs_confirmation"]
    assert spring_map["gaps"]["plos_without_contributing_courses"] == [
        math_plo
    ]  # excluded until confirmed
    assert [
        m["confirmation"]
        for m in _ok(_get(cs_dir, f"/api/v1/programs/{w.cs}/map?term={w.spring['id']}"), 200)[
            "mappings"
        ]
    ] == ["confirmed"]
    # AC-08.4 (I-3 part): the revision is a new version; fall still reads the first.
    clos = {
        c["id"]: c
        for c in _ok(_get(cs_dir, f"/api/v1/courses/{w.course}/clos?term={w.fall['id']}"), 200)
    }
    assert clos[clo]["in_effect"]["version_no"] == 1 and len(clos[clo]["versions"]) == 2

    pending = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/confirmations"), 200)
    assert len(pending) == 1 and pending[0]["previous"]["description"] == "Synthetic CLO 2 text."
    assert pending[0]["revised"]["description"] == "Revised synthetic text."
    assert (
        _post(
            cs_dir,
            f"/api/v1/programs/{w.math}/confirmations/{pending[0]['mapping_id']}",
            {"confirm": True},
            h,
        ).status_code
        == 403
    )
    r = _post(
        math_dir,
        f"/api/v1/programs/{w.math}/confirmations/{pending[0]['mapping_id']}",
        {"confirm": True},
        mh,
    )
    assert r.status_code == 204
    assert _ok(_get(math_dir, f"/api/v1/programs/{w.math}/confirmations"), 200) == []
    spring_map = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/map?term={w.spring['id']}"), 200)
    assert [m["confirmation"] for m in spring_map["mappings"]] == ["confirmed"]
    with app_engine.connect() as conn:
        bound = conn.execute(
            text(
                "SELECT v.confirmed_clo_version_id, cv.version_no FROM clo_plo_mapping_version v"
                " JOIN clo_version cv ON cv.id = v.confirmed_clo_version_id"
                " WHERE v.mapping_id = :m ORDER BY v.version_no DESC LIMIT 1"
            ),
            {"m": pending[0]["mapping_id"]},
        ).one()
    assert bound.version_no == 2
    actions = [e.action for e in _events(app_engine, "clo_plo_mapping", pending[0]["mapping_id"])]
    assert actions == [
        "clo_mapping_changed",
        "clo_mapping_needs_confirmation",
        "clo_mapping_confirmed",
    ]


# --- Framework adoption and PLO→outcome mappings (AC-09.2 – AC-09.4) ------------------------


def test_ac_09_2_to_09_4_adoption_and_outcome_mappings(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    w = world
    agency = _ok(_post(w.admin, "/api/v1/frameworks/agencies", {"name": f"Agency {w.tag}"}, w.h))
    framework = _ok(
        _post(w.admin, "/api/v1/frameworks", {"agency_id": agency["id"], "name": "Computing"}, w.h)
    )
    long_text = ("Synthetic outcome " + "about analysis " * 20).strip()
    _ok(
        _post(
            w.admin,
            f"/api/v1/frameworks/{framework['id']}/versions",
            {
                "label": "2025",
                "effective_from_term_id": w.fall["id"],
                "outcomes": [
                    {"code": "SO 1", "text": long_text},
                    {"code": "SO 2", "text": "Design solutions."},
                ],
            },
            w.h,
        )
    )
    tree = _ok(_get(w.admin, "/api/v1/frameworks"), 200)
    outcomes = next(a for a in tree if a["id"] == agency["id"])["frameworks"][0]["versions"][0][
        "outcomes"
    ]
    ids = {o["code"]: o["id"] for o in outcomes}

    director, h = w.director(app, sign_in_as, w.cs)
    adopted = _ok(
        _post(
            director,
            f"/api/v1/programs/{w.cs}/plos/adopt",
            {"outcome_ids": list(ids.values()), "effective_from_term_id": w.fall["id"]},
            h,
        )
    )
    assert len(adopted["plo_ids"]) == 2
    plos = {
        p["in_effect"]["code"]: p
        for p in _ok(_get(director, f"/api/v1/programs/{w.cs}/plos?term={w.fall['id']}"), 200)
    }
    so1 = plos["SO 1"]
    assert so1["adopted_outcome_id"] == ids["SO 1"] and so1["in_effect"]["description"] == long_text
    assert so1["in_effect"]["title"].endswith("…") and len(so1["in_effect"]["title"]) <= 200
    assert (
        _post(
            director,
            f"/api/v1/programs/{w.cs}/plos/adopt",
            {"outcome_ids": [ids["SO 1"]], "effective_from_term_id": w.fall["id"]},
            h,
        ).status_code
        == 422
    )
    # Adopted outcome text can no longer be corrected in place (I-2, AC-09.2).
    r = w.admin.patch(
        f"/api/v1/frameworks/outcomes/{ids['SO 1']}",
        json={"text": "Changed"},
        headers=w.h,
        base_url=HTTPS,
    )
    assert r.status_code == 422

    # AC-09.4: a PLO maps to several outcomes and an outcome to several PLOs, effective-dated.
    extra = _plo(w, director, h, w.cs, "PLO X")
    link = lambda plo, out, active=True, term=w.fall["id"]: _post(  # noqa: E731
        director,
        f"/api/v1/programs/{w.cs}/outcome-mappings",
        {"plo_id": plo, "outcome_id": out, "active": active, "effective_from_term_id": term},
        h,
    )
    _ok(link(so1["id"], ids["SO 2"]))
    _ok(link(extra, ids["SO 1"]))
    fall = _ok(_get(director, f"/api/v1/programs/{w.cs}/map?term={w.fall['id']}"), 200)[
        "outcome_mappings"
    ]
    assert sorted((m["plo_id"], m["outcome_code"]) for m in fall) == sorted(
        [(so1["id"], "SO 1"), (so1["id"], "SO 2"), (plos["SO 2"]["id"], "SO 2"), (extra, "SO 1")]
    )
    _ok(link(extra, ids["SO 1"], active=False, term=w.spring["id"]))
    spring = _ok(_get(director, f"/api/v1/programs/{w.cs}/map?term={w.spring['id']}"), 200)[
        "outcome_mappings"
    ]
    assert (extra, "SO 1") not in [(m["plo_id"], m["outcome_code"]) for m in spring]
    assert (
        len(
            _ok(_get(director, f"/api/v1/programs/{w.cs}/map?term={w.fall['id']}"), 200)[
                "outcome_mappings"
            ]
        )
        == 4
    )


def test_ac_09_3_no_accreditation_organized_calculation(app: Flask) -> None:
    """CAL-011, RPT-008 are post-MVP: no endpoint calculates or reports by framework."""
    routes = [r.rule for r in app.url_map.iter_rules()]
    assert not [r for r in routes if "framework" in r and ("report" in r or "result" in r)]


# --- CLO→PLO mappings, the map and gap analysis (AC-10.1, AC-10.2, AC-10.5) -----------------


def test_ac_10_1_10_2_10_5_mappings_map_and_gaps(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    other_course = _ok(
        _post(
            director,
            "/api/v1/courses",
            {
                "subject": f"E{w.tag}"[:10],
                "number": "330",
                "title": "Systems",
                "credits": "3",
                "owning_unit_id": w.computing,
                "first_effective_term_id": w.fall["id"],
                "inclusions": [
                    {
                        "program_id": w.cs,
                        "effective_from_term_id": w.fall["id"],
                        "requirement": "elective",
                    }
                ],
            },
            h,
        )
    )["id"]
    c1, c2, c3 = (
        _clo(w, director, h, "CLO 1"),
        _clo(w, director, h, "CLO 2"),
        _clo(w, director, h, "CLO 1", other_course),
    )
    unmapped_clo = _clo(w, director, h, "CLO 3")
    p1, p2, p3 = (_plo(w, director, h, w.cs, f"PLO {i}") for i in (1, 2, 3))
    # AC-10.1: a CLO maps to several PLOs and a PLO has several CLOs.
    for clo, plo in ((c1, p1), (c2, p1), (c2, p2), (c3, p3)):
        _ok(_map(w, director, h, w.cs, clo, plo))
    assert _map(w, director, h, w.cs, c1, p1).status_code == 422  # nothing would change
    # Ending a course's inclusion from spring leaves PLO 3 without a contributing course.
    _ok(
        _post(
            director,
            f"/api/v1/courses/{other_course}/curriculum/{w.cs}",
            {"active": False, "requirement": "elective", "effective_from_term_id": w.spring["id"]},
            h,
        )
    )
    # A CLO of a course outside the curriculum cannot be newly mapped there.
    assert _map(w, director, h, w.cs, c3, p1, term=w.spring["id"]).status_code == 422
    p4 = _plo(w, director, h, w.cs, "PLO 4")

    fall = _ok(_get(director, f"/api/v1/programs/{w.cs}/map?term={w.fall['id']}"), 200)
    assert {c["id"] for c in fall["courses"]} == {w.course, other_course}
    assert fall["courses"][0]["requirement"] in ("required", "elective")
    assert {(m["clo_id"], m["plo_id"]) for m in fall["mappings"]} == {
        (c1, p1),
        (c2, p1),
        (c2, p2),
        (c3, p3),
    }
    gaps = fall["gaps"]
    assert gaps["unmapped_plos"] == [p4] and gaps["unmapped_clos"] == [unmapped_clo]
    assert gaps["plos_without_contributing_courses"] == []
    assert gaps["plos_with_several_paths"] == [
        {"plo_id": p1, "clo_ids": sorted([c1, c2]), "course_count": 1}
    ]
    spring = _ok(_get(director, f"/api/v1/programs/{w.cs}/map?term={w.spring['id']}"), 200)
    assert {c["id"] for c in spring["courses"]} == {w.course}
    assert spring["gaps"]["plos_without_contributing_courses"] == [p3]
    # Ending a mapping keeps its history (AC-10.1).
    _ok(_map(w, director, h, w.cs, c2, p2, active=False, term=w.spring["id"]))
    with app_engine.connect() as conn:
        versions = (
            conn.execute(
                text(
                    "SELECT v.active FROM clo_plo_mapping_version v"
                    " JOIN clo_plo_mapping m ON m.id = v.mapping_id"
                    " WHERE m.clo_id = :c AND m.plo_id = :p ORDER BY v.version_no"
                ),
                {"c": c2, "p": p2},
            )
            .scalars()
            .all()
        )
    assert versions == [1, 0]
    reader, rh = w.director(app, sign_in_as, w.cs, access="read")
    assert _map(w, reader, rh, w.cs, c1, p2).status_code == 403
    stranger = app.test_client()
    sign_in_as(stranger)
    assert _get(stranger, f"/api/v1/programs/{w.cs}/map?term={w.fall['id']}").status_code == 403


def test_ac_10_4_expected_evidence(
    world: World, app: Flask, sign_in_as: Any, app_engine: Engine
) -> None:
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    c1, c2 = _clo(w, director, h, "CLO 1"), _clo(w, director, h, "CLO 2")
    put = lambda body: director.put(  # noqa: E731
        f"/api/v1/programs/{w.cs}/expected-evidence", json=body, headers=h, base_url=HTTPS
    )
    assert _ok(put({"term_id": w.fall["id"], "clo_ids": [c1, c2]}), 200) == {
        "added": sorted([c1, c2]),
        "removed": [],
    }
    assert _ok(put({"term_id": w.fall["id"], "clo_ids": [c2]}), 200) == {
        "added": [],
        "removed": [c1],
    }
    assert _ok(
        _get(director, f"/api/v1/programs/{w.cs}/expected-evidence?term={w.fall['id']}"), 200
    ) == {"clo_ids": [c2]}
    period = _ok(
        _post(
            w.admin,
            "/api/v1/periods",
            {"code": f"P{w.tag}", "name": "Year", "term_ids": [w.fall["id"], w.spring["id"]]},
            w.h,
        )
    )
    _ok(put({"period_id": period["id"], "clo_ids": [c1]}), 200)
    assert _ok(
        _get(director, f"/api/v1/programs/{w.cs}/expected-evidence?period={period['id']}"), 200
    ) == {"clo_ids": [c1]}
    assert (
        put({"term_id": w.fall["id"], "period_id": period["id"], "clo_ids": []}).status_code == 422
    )
    # A CLO of a course outside the program's curriculum cannot be expected.
    other = _ok(
        _post(
            w.admin,
            "/api/v1/courses",
            {
                "subject": f"X{w.tag}"[:10],
                "number": "100",
                "title": "Other",
                "credits": "3",
                "owning_unit_id": w.mathematics,
                "first_effective_term_id": w.fall["id"],
            },
            w.h,
        )
    )["id"]
    outside = _clo(w, w.admin, w.h, "CLO 9", other)
    assert put({"term_id": w.fall["id"], "clo_ids": [c2, outside]}).status_code == 422
    assert [e.action for e in _events(app_engine, "program", w.cs)].count(
        "expected_evidence_changed"
    ) == 3


def test_curriculum_programs_lists_scope(world: World, app: Flask, sign_in_as: Any) -> None:
    w = world
    director, _ = w.director(app, sign_in_as, w.cs)
    mine = {
        p["id"]: p["can_manage"] for p in _ok(_get(director, "/api/v1/curriculum/programs"), 200)
    }
    assert mine == {w.cs: True}
    admin = {
        p["id"]: p["can_manage"] for p in _ok(_get(w.admin, "/api/v1/curriculum/programs"), 200)
    }
    assert admin[w.cs] and admin[w.math]
    stakeholder = app.test_client()
    sign_in_as(stakeholder, STAKEHOLDER)
    seen = {
        p["id"]: p["can_manage"] for p in _ok(_get(stakeholder, "/api/v1/curriculum/programs"), 200)
    }
    assert seen[w.cs] is False


def test_i3_001_d_120_program_grant_covers_clos_only_in_its_curriculum(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    """D-120: a program-scoped Director changes CLOs of courses its unit owns that are in
    its curriculum; a department-scoped Director covers every course the unit owns."""
    w = world
    cs_dir, h = w.director(app, sign_in_as, w.cs)

    def course(subject: str, unit: int, programs: list[int]) -> int:
        return _ok(
            _post(
                w.admin,
                "/api/v1/courses",
                {
                    "subject": f"{subject}{w.tag}"[:10],
                    "number": "500",
                    "title": "Synthetic",
                    "credits": "3",
                    "owning_unit_id": unit,
                    "first_effective_term_id": w.fall["id"],
                    "inclusions": [
                        {
                            "program_id": p,
                            "effective_from_term_id": w.fall["id"],
                            "requirement": "elective",
                        }
                        for p in programs
                    ],
                },
                w.h,
            )
        )["id"]

    outside = course("U", w.computing, [w.math])  # same unit, not in CS's curriculum
    foreign = course("V", w.mathematics, [w.cs])  # in CS's curriculum, other unit
    assert _post(cs_dir, f"/api/v1/courses/{outside}/clos", {}, h).status_code == 403
    assert _post(cs_dir, f"/api/v1/courses/{foreign}/clos", {}, h).status_code == 403
    assert _ok(_get(cs_dir, f"/api/v1/courses/{outside}"), 200)["can_manage_clos"] is False
    _clo(w, cs_dir, h, "CLO 1")  # CSC 201: Computing-owned and in CS's curriculum
    dept = app.test_client()
    _, dh = sign_in_as(
        dept, {"role": "director", "scope_type": "org_unit", "org_unit_id": w.computing}
    )
    _clo(w, dept, dh, "CLO 1", outside)
    assert _post(dept, f"/api/v1/courses/{foreign}/clos", {}, dh).status_code == 403


def test_i3_003_a_scheduled_end_does_not_hide_a_needed_confirmation(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    """REV-032 I3-003: mapped from fall, ended from summer; the CLO is revised from spring.
    Spring needs confirmation, fall is unchanged, summer stays ended; confirming resolves
    spring and keeps the scheduled end."""
    w = world
    math_dir, mh = w.director(app, sign_in_as, w.math)
    clo = _clo(w, w.admin, w.h, "CLO 4")
    plo = _plo(w, math_dir, mh, w.math, "MATH 4")
    _ok(_map(w, math_dir, mh, w.math, clo, plo))
    _ok(_map(w, math_dir, mh, w.math, clo, plo, active=False, term=w.summer["id"]))
    r = _ok(
        _post(
            w.admin,
            f"/api/v1/clos/{clo}/changes",
            {
                "change_class": "revision",
                "code": "CLO 4",
                "description": "Revised.",
                "effective_from_term_id": w.spring["id"],
                "comparable_to_previous": False,
            },
            w.h,
        )
    )
    assert len(r["flagged_mapping_ids"]) == 1

    def state(term: dict[str, Any]) -> list[str]:
        m = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/map?term={term['id']}"), 200)
        return [x["confirmation"] for x in m["mappings"] if x["clo_id"] == clo]

    assert (state(w.fall), state(w.spring), state(w.summer)) == (
        ["confirmed"],
        ["needs_confirmation"],
        [],
    )
    pending = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/confirmations"), 200)
    assert [(p["clo_id"], p["effective_from_code"]) for p in pending] == [(clo, w.spring["code"])]
    _post(
        math_dir,
        f"/api/v1/programs/{w.math}/confirmations/{pending[0]['mapping_id']}",
        {"confirm": True},
        mh,
    )
    assert (state(w.spring), state(w.summer)) == (["confirmed"], [])


def test_i3_003_a_later_scheduled_mapping_is_flagged_too(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    """A mapping ended from spring and mapped again from summer (bound to the old CLO
    version), with the CLO revised from spring: summer needs confirmation too, and
    confirming resolves every flag."""
    w = world
    math_dir, mh = w.director(app, sign_in_as, w.math)
    clo = _clo(w, w.admin, w.h, "CLO 5")
    plo = _plo(w, math_dir, mh, w.math, "MATH 5")
    _ok(_map(w, math_dir, mh, w.math, clo, plo))
    _ok(_map(w, math_dir, mh, w.math, clo, plo, active=False, term=w.spring["id"]))
    _ok(_map(w, math_dir, mh, w.math, clo, plo, term=w.summer["id"]))
    _ok(
        _post(
            w.admin,
            f"/api/v1/clos/{clo}/changes",
            {
                "change_class": "revision",
                "code": "CLO 5",
                "description": "Revised.",
                "effective_from_term_id": w.spring["id"],
                "comparable_to_previous": False,
            },
            w.h,
        )
    )

    def state(term: dict[str, Any]) -> list[str]:
        m = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/map?term={term['id']}"), 200)
        return [x["confirmation"] for x in m["mappings"] if x["clo_id"] == clo]

    assert (state(w.fall), state(w.spring), state(w.summer)) == (
        ["confirmed"],
        [],
        ["needs_confirmation"],
    )
    pending = _ok(_get(math_dir, f"/api/v1/programs/{w.math}/confirmations"), 200)
    assert [p["effective_from_code"] for p in pending] == [w.summer["code"]]
    _post(
        math_dir,
        f"/api/v1/programs/{w.math}/confirmations/{pending[0]['mapping_id']}",
        {"confirm": True},
        mh,
    )
    assert state(w.summer) == ["confirmed"]
    assert _ok(_get(math_dir, f"/api/v1/programs/{w.math}/confirmations"), 200) == []


def test_i3_004_expected_evidence_checks_the_term_curriculum(
    world: World, app: Flask, sign_in_as: Any
) -> None:
    """REV-032 I3-004: a CLO whose course left the curriculum before the term cannot be
    designated for it; for a period, one member term in which it is valid suffices."""
    w = world
    director, h = w.director(app, sign_in_as, w.cs)
    clo = _clo(w, director, h, "CLO 7")
    _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/curriculum/{w.cs}",
            {"active": False, "requirement": "required", "effective_from_term_id": w.spring["id"]},
            w.h,
        )
    )

    def put(body: dict[str, Any]) -> Any:
        return director.put(
            f"/api/v1/programs/{w.cs}/expected-evidence", json=body, headers=h, base_url=HTTPS
        )

    assert put({"term_id": w.spring["id"], "clo_ids": [clo]}).status_code == 422
    assert put({"term_id": w.fall["id"], "clo_ids": [clo]}).status_code == 200
    later = _ok(
        _post(
            w.admin,
            "/api/v1/periods",
            {"code": f"L{w.tag}", "name": "Later", "term_ids": [w.spring["id"], w.summer["id"]]},
            w.h,
        )
    )
    span = _ok(
        _post(
            w.admin,
            "/api/v1/periods",
            {"code": f"Y{w.tag}", "name": "Year", "term_ids": [w.fall["id"], w.spring["id"]]},
            w.h,
        )
    )
    assert put({"period_id": later["id"], "clo_ids": [clo]}).status_code == 422
    assert put({"period_id": span["id"], "clo_ids": [clo]}).status_code == 200
    # A CLO not yet in effect at the term is refused as well.
    future = _ok(
        _post(
            w.admin,
            f"/api/v1/courses/{w.course}/clos",
            {"code": "CLO 8", "description": "Later.", "effective_from_term_id": w.summer["id"]},
            w.h,
        )
    )["id"]
    assert put({"term_id": w.fall["id"], "clo_ids": [clo, future]}).status_code == 422
