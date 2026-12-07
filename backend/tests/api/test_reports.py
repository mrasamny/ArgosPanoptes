"""I-7: resolution across sections, courses and programs; section, course and program reports;
the visibility filter (BR-R09). Each scenario is an SRS worked example with hand-computed
expected values. Synthetic data only."""

from __future__ import annotations

import secrets
from fractions import Fraction
from typing import Any

from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from tests.api.curriculum_world import HTTPS, World, _clo, _get, _map, _ok, _plo, _post
from tests.api.evidence_world import _teacher
from tests.api.test_evidence import _commit, comp, instr, payload


class Lab:
    """Courses, sections, evidence and mappings for one scenario, built through the API."""

    def __init__(self, w: World, app: Flask, make_user: Any, engine: Engine) -> None:
        self.w, self.app, self.make_user, self.engine = w, app, make_user, engine
        self.teacher, self.h, self.teacher_id = _teacher(app, make_user)

    def course(
        self, number: str, programs: tuple[int, ...] | None = None, responsible: int | None = None
    ) -> int:
        w = self.w
        if number == "201":
            course = w.course
        else:
            course = _ok(
                _post(
                    w.admin,
                    "/api/v1/courses",
                    {
                        "subject": f"C{w.tag}"[:10],
                        "number": number,
                        "title": f"Course {number}",
                        "credits": "3",
                        "owning_unit_id": w.computing,
                        "first_effective_term_id": w.fall["id"],
                        "inclusions": [
                            {
                                "program_id": p,
                                "effective_from_term_id": w.fall["id"],
                                "requirement": "required",
                            }
                            for p in (programs or (w.cs,))
                        ],
                    },
                    w.h,
                )
            )["id"]
        current = _ok(_get(w.admin, f"/api/v1/courses/{course}"), 200)
        if current.get("responsible_program_id") is None:
            _ok(
                w.admin.put(
                    f"/api/v1/courses/{course}/responsible-program",
                    json={"program_id": responsible or w.cs},
                    headers={**w.h, "If-Match": str(current["version"])},
                    base_url=HTTPS,
                ),
                200,
            )
        return int(course)

    def section(self, course: int, number: str, term: int | None = None) -> int:
        return int(
            _ok(
                _post(
                    self.w.admin,
                    f"/api/v1/courses/{course}/sections",
                    {
                        "term_id": term or self.w.fall["id"],
                        "section_number": number,
                        "instructor_ids": [self.teacher_id],
                    },
                    self.w.h,
                )
            )["reporting_unit_id"]
        )

    def evidence(self, unit: int, count: int, *instruments: dict[str, Any]) -> None:
        _ok(_commit(self.teacher, unit, payload(count, *instruments), self.h), 200)

    def map(
        self, unit: int, instrument: str, component: str, clo: int, mode: str | None = None
    ) -> None:
        grid = _ok(_get(self.teacher, f"/api/v1/units/{unit}/mappings"), 200)
        inst = next(i for i in grid["instruments"] if i["name"] == instrument)
        if mode and inst["selection_mode"] != mode:
            _ok(
                self.teacher.put(
                    f"/api/v1/units/{unit}/instruments/{inst['id']}/mode",
                    json={"selection_mode": mode, "confirm": True},
                    headers=self.h,
                    base_url=HTTPS,
                ),
                200,
            )
        cid = next(c["id"] for c in inst["components"] if c["title"] == component)
        _ok(
            self.teacher.put(
                f"/api/v1/units/{unit}/mappings",
                json={"component_id": cid, "clo_id": clo, "mapped": True},
                headers=self.h,
                base_url=HTTPS,
            ),
            200,
        )

    def finalize(self, *units: int) -> None:
        """Stand-in for I-8's finalization: the latest cycle is finalized at the current
        revision (the as-of point official results read, BR-R05)."""
        with self.engine.begin() as conn:
            for u in units:
                conn.execute(
                    text(
                        "UPDATE unit_assessment SET status = 'finalized', finalized_revision_no ="
                        " (SELECT last_revision_no FROM revision_clock WHERE id = 1)"
                        " WHERE reporting_unit_id = :u"
                    ),
                    {"u": u},
                )

    def clo(self, code: str, course: int) -> int:
        return _clo(self.w, self.w.admin, self.w.h, code, course=course)

    def plo(self, code: str, program: int | None = None) -> int:
        return _plo(self.w, self.w.admin, self.w.h, program or self.w.cs, code)

    def link(self, clo: int, plo: int, program: int | None = None) -> None:
        _ok(_map(self.w, self.w.admin, self.w.h, program or self.w.cs, clo, plo))


def _report(c: FlaskClient, kind: str, ident: int, term: int, **q: Any) -> Any:
    query = "&".join(f"{k}={str(v).lower()}" for k, v in q.items())
    return _get(c, f"/api/v1/reports/{kind}/{ident}?term={term}&{query}")


def _plo_named(report: dict[str, Any], code: str) -> dict[str, Any]:
    return next(p for p in report["plos"] if p["code"] == code)


def _ac_15_4(lab: Lab) -> dict[str, Any]:
    """CSC 201 (N 40, mean 4.00), CSC 310 (N 12, 3.00), CSC 320 (N 4, 2.50), CSC 499
    withheld; one CLO each, mapped to PLO 2."""
    plo = lab.plo("PLO 2")
    units = {}
    for number, freqs in (("201", {"4": 40}), ("310", {"3": 12}), ("320", {"2.5": 4})):
        course = lab.course(number)
        clo = lab.clo("CLO 1", course)
        lab.link(clo, plo)
        unit = lab.section(course, "01")
        lab.evidence(
            unit, max(sum(freqs.values()), 5), instr("Exam", comp("Total", freqs, max_score="5"))
        )
        lab.map(unit, "Exam", "Total", clo)
        units[number] = unit
    capstone = lab.course("499")
    lab.link(lab.clo("CLO 1", capstone), plo)
    units["499"] = lab.section(capstone, "01")
    _ok(
        _post(
            lab.teacher,
            f"/api/v1/units/{units['499']}/withheld",
            {"instrument_names": ["Capstone"]},
            lab.h,
        )
    )
    return units


def test_ac_15_4_31_1_31_2_and_22_3_official_results_and_suppression(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    units = _ac_15_4(lab)
    fall = w.fall["id"]

    # AC-22.3 / AC-29.1: nothing is finalized, so the official result is "not assessed"; the
    # preliminary result already shows the values, labelled.
    official = _ok(_report(w.admin, "programs", w.cs, fall, basis="official"), 200)
    assert official["basis"] == "official"
    assert _plo_named(official, "PLO 2")["card"]["status"] == "not_assessed"
    preliminary = _ok(_report(w.admin, "programs", w.cs, fall, basis="preliminary"), 200)
    assert _plo_named(preliminary, "PLO 2")["card"]["attainment"] == "103/28"

    lab.finalize(units["201"], units["310"], units["320"])
    report = _ok(_report(w.admin, "programs", w.cs, fall, basis="official"), 200)
    plo = _plo_named(report, "PLO 2")
    card = plo["card"]
    # AC-15.4: (160 + 36 + 10) / 56 = 206/56 = 103/28, shown 3.68; one section withheld.
    assert (card["attainment"], card["attainment_display"], card["n"]) == ("103/28", "3.68", 56)
    assert (plo["sections"], plo["withheld_sections"], card["datasets"]) == (3, 1, 3)
    assert report["limitations"].startswith("Results describe assessment observations, not")
    states = {u["label"].split(" ")[1]: u["state"] for u in report["units"]}
    assert states == {
        "201-01": "evidence",
        "310-01": "evidence",
        "320-01": "evidence",
        "499-01": "withheld",
    }
    # AC-31.2: a full-detail viewer sees CSC 320 (2.50, N 4) with a small-population badge.
    trace = {t["course"].split(" ")[1]: t for t in plo["trace"]}
    assert (
        trace["320"]["attainment_display"],
        trace["320"]["n"],
        trace["320"]["small_population"],
    ) == (
        "2.50",
        4,
        True,
    )
    assert trace["201"]["sections"][0]["instruments"][0]["datasets"][0]["n"] == 40
    assert card["evidence_version_ids"] and len(card["evidence_version_ids"]) == 3

    # AC-31.1: a restricted viewer (read-only Director) sees CSC 320 suppressed, CSC 310
    # suppressed as its complement, CSC 201 shown, and the PLO total 3.68 (N 56).
    reader, _ = w.director(app, sign_in_as, w.cs, access="read")
    restricted = _ok(_report(reader, "programs", w.cs, fall, basis="official"), 200)
    rplo = _plo_named(restricted, "PLO 2")
    assert (rplo["card"]["attainment_display"], rplo["card"]["n"]) == ("3.68", 56)
    courses = {c["course"].split(" ")[1]: c for c in rplo["card"]["contribution"]["courses"]}
    assert courses["320"]["suppressed"] == "Suppressed (fewer than 5 observations)"
    assert courses["310"]["suppressed"] == "Suppressed to protect a small group"
    assert (courses["320"]["n"], courses["310"]["n"], courses["201"]["n"]) == (None, None, 40)
    nodes = {t["course"].split(" ")[1]: t for t in rplo["trace"]}
    assert nodes["320"]["attainment"] is None and nodes["310"]["attainment"] is None
    assert nodes["201"]["attainment_display"] == "4.00"
    # No section or instrument detail, and no section identifiers (AC-03.2; UI design §11.4).
    assert all(t["sections"] == [] and t["restricted"] for t in rplo["trace"])
    assert rplo["card"]["contribution"]["instruments"] == []
    assert rplo["card"]["evidence_version_ids"] is None
    assert restricted["units"] == []
    assert {c["course_id"]: c["withheld"] for c in restricted["unit_counts"]}[
        next(c["course_id"] for c in rplo["trace"] if c["course"].endswith("499"))
    ] == 1
    body = str(restricted)
    assert "201-01" not in body and "320-01" not in body and "Exam" not in body

    # REV-039 / D-129: the same Director may open each course's report. CSC 310, hidden as
    # the complement in the program report, is hidden in its course report too; CSC 320 is
    # hidden; CSC 201 is shown. So (206 − 160)/(56 − 40) = 46/16 = 2.88 is all that can be
    # derived for CSC 310 and CSC 320 together, never CSC 320 alone.
    by_number = {
        n: _ok(_report(reader, "courses", c, fall, basis="official"), 200)
        for n, c in (
            ("201", trace["201"]["course_id"]),
            ("310", trace["310"]["course_id"]),
            ("320", trace["320"]["course_id"]),
        )
    }
    cards = {n: r["clos"][0]["card"] for n, r in by_number.items()}
    assert (cards["201"]["attainment"], cards["201"]["n"]) == ("4", 40)
    assert (cards["310"]["attainment"], cards["310"]["suppressed"]) == (
        None,
        "Suppressed to protect a small group",
    )
    assert (cards["320"]["attainment"], cards["320"]["suppressed"]) == (
        None,
        "Suppressed (fewer than 5 observations)",
    )
    # The Administrator's course report of CSC 310 is unaffected.
    admin_310 = _ok(_report(w.admin, "courses", trace["310"]["course_id"], fall), 200)
    assert admin_310["clos"][0]["card"]["attainment"] == "3"

    # REV-040 (I7-005): discontinuing the program afterwards must not undo D-129. Its report
    # stays readable, so CSC 310 stays hidden in its course report; otherwise
    # (206 − 160 − 36)/(56 − 40 − 12) = 2.50 would reveal CSC 320.
    version = next(p for p in _ok(_get(w.admin, "/api/v1/programs"), 200) if p["id"] == w.cs)[
        "version"
    ]
    r = w.admin.patch(
        f"/api/v1/programs/{w.cs}",
        json={"status": "discontinued"},
        headers={**w.h, "If-Match": str(version)},
        base_url=HTTPS,
    )
    assert _ok(r, 200)["status"] == "discontinued"
    after = _ok(_report(reader, "programs", w.cs, fall, basis="official"), 200)
    assert (
        _plo_named(after, "PLO 2")["card"]["attainment_display"],
        _plo_named(after, "PLO 2")["card"]["n"],
    ) == ("3.68", 56)
    for n, suppressed in (
        ("310", "Suppressed to protect a small group"),
        ("320", "Suppressed (fewer than 5 observations)"),
    ):
        card = _ok(_report(reader, "courses", trace[n]["course_id"], fall, basis="official"), 200)[
            "clos"
        ][0]["card"]
        assert (card["attainment"], card.get("suppressed")) == (None, suppressed)


def test_ac_05_2_sessions(world: World, app: Flask, make_user: Any, app_engine: Engine) -> None:
    """R-04: CSC 201-01 (N 30, T 120) in Fall; -80 (N 15, T 45) and -81 (N 12, T 42) in its
    sessions. With sessions: 207/57 (3.63); without: 120/30 (4.00)."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    sessions = [
        _ok(
            _post(
                w.admin,
                "/api/v1/terms",
                {
                    "parent_term_id": w.fall["id"],
                    "code": f"S{secrets.token_hex(3)}",
                    "name": name,
                    "academic_year": "2025-2026",
                    "start_date": "2025-08-25",
                    "end_date": "2025-10-17",
                },
                w.h,
            )
        )["id"]
        for name in ("Fall I", "Fall II")
    ]
    course = lab.course("201")
    plo = lab.plo("PLO 1")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, plo)
    units = []
    for number, term, freqs in (
        ("01", w.fall["id"], {"4": 30}),
        ("80", sessions[0], {"3": 15}),
        ("81", sessions[1], {"3.5": 12}),
    ):
        unit = lab.section(course, number, term)
        lab.evidence(unit, sum(freqs.values()), instr("Exam", comp("Total", freqs, max_score="5")))
        lab.map(unit, "Exam", "Total", clo)
        units.append(unit)
    lab.finalize(*units)
    with_sessions = _ok(_report(w.admin, "programs", w.cs, w.fall["id"], sessions=True), 200)
    card = _plo_named(with_sessions, "PLO 1")["card"]
    assert (card["n"], card["attainment"], card["attainment_display"]) == (57, "69/19", "3.63")
    without = _ok(_report(w.admin, "programs", w.cs, w.fall["id"], sessions=False), 200)
    card = _plo_named(without, "PLO 1")["card"]
    assert (card["n"], card["attainment"], card["attainment_display"]) == (30, "4", "4.00")
    # A session is not a report scope on its own (choose its term).
    assert _report(w.admin, "programs", w.cs, sessions[0]).status_code == 422


def test_ac_22_1_and_18_4_a_dataset_counts_once(
    world: World, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    """Q1 (N 20, mean 4.00) → CLO 1 and CLO 2; Q2 (N 20, mean 3.00) → CLO 2; both CLOs → PLO 1.
    PLO 1 = (80 + 60)/40 = 3.50, not 220/60 = 3.67."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    plo = lab.plo("PLO 1")
    one, two = lab.clo("CLO 1", course), lab.clo("CLO 2", course)
    lab.link(one, plo)
    lab.link(two, plo)
    unit = lab.section(course, "01")
    lab.evidence(
        unit,
        20,
        instr(
            "Quiz",
            comp("Q1", {"4": 20}, max_score="5", level="item"),
            comp("Q2", {"3": 20}, max_score="5", level="item"),
        ),
    )
    lab.map(unit, "Quiz", "Q1", one)
    lab.map(unit, "Quiz", "Q1", two)
    lab.map(unit, "Quiz", "Q2", two)
    lab.finalize(unit)
    card = _plo_named(_ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200), "PLO 1")["card"]
    assert (card["attainment"], card["n"], card["datasets"]) == ("7/2", 40, 2)
    # AC-25.3: contributing CLOs are listed, without shares.
    assert sorted(card["contribution"]["clos"]) == sorted(
        [f"C{w.tag}"[:10] + " 201 CLO 1", f"C{w.tag}"[:10] + " 201 CLO 2"]
    )
    # AC-21.2 at section level, and AC-29.5: the section report per CLO.
    section = _ok(_get(lab.teacher, f"/api/v1/reports/units/{unit}?basis=official"), 200)
    by_code = {c["code"]: c["card"] for c in section["clos"]}
    assert (by_code["CLO 1"]["attainment"], by_code["CLO 2"]["attainment"]) == ("4", "7/2")


def _r01(lab: Lab, mode: str, group_graded: bool = False) -> dict[str, Any]:
    """R-01: 30 exam takers, exam mean 4.50 (10 questions, each 1.8 of 2), mapped to CLO 1 of
    CSC 201; a group-graded capstone (N 30, mean 2.00) in CSC 499 mapped to CLO 2; both →
    PLO 1."""
    w = lab.w
    plo = lab.plo("PLO 1")
    exam_course, capstone_course = lab.course("201"), lab.course("499")
    one, two = lab.clo("CLO 1", exam_course), lab.clo("CLO 2", capstone_course)
    lab.link(one, plo)
    lab.link(two, plo)
    exam = lab.section(exam_course, "01")
    lab.evidence(
        exam,
        30,
        instr(
            "Midterm",
            comp("Total", {"18": 30}, max_score="20"),
            *(comp(f"Q{i}", {"1.8": 30}, max_score="2", level="item") for i in range(1, 11)),
        ),
    )
    if mode == "items":
        for i in range(1, 11):
            lab.map(exam, "Midterm", f"Q{i}", one, mode="items")
    else:
        lab.map(exam, "Midterm", "Total", one)
    capstone = lab.section(capstone_course, "01")
    lab.evidence(
        capstone,
        30,
        instr("Capstone", comp("Score", {"2": 30}, max_score="5"), group_graded=group_graded),
    )
    lab.map(capstone, "Capstone", "Score", two)
    lab.finalize(exam, capstone)
    return _plo_named(_ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200), "PLO 1")


def test_ac_24_1_18_5_25_1_25_2_25_4_items_mode(
    world: World, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    plo = _r01(lab, "items", group_graded=True)
    card = plo["card"]
    # Official 1410/330 = 4.27; diagnostic (4.50 + 2.00)/2 = 3.25; difference 1.02, flagged.
    assert (card["attainment"], card["attainment_display"], card["n"]) == ("47/11", "4.27", 330)
    diag = card["diagnostic"]
    cfg = card["configuration"]
    # The flags follow the thresholds the result records (institution settings that other
    # tests may change); with the defaults (0.50, 50%, 60%) every one of them is raised.
    assert (diag["value"], diag["value_display"], diag["difference_display"], diag["flagged"]) == (
        "13/4",
        "3.25",
        "1.02",
        Fraction(45, 44) >= Fraction(cfg["diagnostic_difference_threshold"]),
    )
    assert card["coverage"] == {
        "assessed": 2,
        "mapped": 2,
        "expected_assessed": None,
        "expected": None,
    }
    assert card["status"] == "calculated"
    contrib = card["contribution"]
    shares = {i["name"]: i for i in contrib["instruments"]}
    # AC-18.5 / AC-25.1 / AC-25.2: mode, mapped items, observations and share; warnings.
    mid = shares["Midterm"]
    assert (mid["selection_mode"], mid["components"], mid["n"], mid["share"], mid["warning"]) == (
        "items",
        10,
        300,
        "90.91%",
        Fraction(300, 330) * 100 >= Fraction(cfg["instrument_share_threshold"]),
    )
    assert (shares["Capstone"]["group_graded"], shares["Capstone"]["share"]) == (True, "9.09%")
    courses = {c["course"].split(" ")[1]: c for c in contrib["courses"]}
    assert (courses["201"]["share"], courses["201"]["warning"]) == (
        "90.91%",
        Fraction(300, 330) * 100 >= Fraction(cfg["course_share_threshold"]),
    )
    assert card["configuration"]["methodology_version"]


def test_ac_18_5_total_mode(world: World, app: Flask, make_user: Any, app_engine: Engine) -> None:
    lab = Lab(world, app, make_user, app_engine)
    card = _r01(lab, "total")["card"]
    # Total mode: 195/60 = 3.25; exam share 30/60.
    assert (card["attainment"], card["attainment_display"], card["n"]) == ("13/4", "3.25", 60)
    mid = next(i for i in card["contribution"]["instruments"] if i["name"] == "Midterm")
    assert (mid["selection_mode"], mid["components"], mid["n"], mid["share"]) == (
        "total",
        1,
        30,
        "50.00%",
    )


def test_ac_22_2_30_3_shared_course_and_coverage(
    world: World, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    """CSC 201 is in CS and Mathematics: each program reaches the same evidence through its
    own mapping. Coverage, expected evidence (AC-10.4, AC-23.2) and the map (AC-10.3)."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    one, two = lab.clo("CLO 1", course), lab.clo("CLO 2", course)
    cs_plo, math_plo = lab.plo("PLO 1"), lab.plo("MATH 1", w.math)
    lab.link(one, cs_plo)
    lab.link(two, cs_plo)
    lab.link(one, math_plo, w.math)
    _ok(
        w.admin.put(
            f"/api/v1/programs/{w.cs}/expected-evidence",
            json={"term_id": w.fall["id"], "clo_ids": [one, two]},
            headers=w.h,
            base_url=HTTPS,
        ),
        200,
    )
    unit = lab.section(course, "01")
    never = lab.section(course, "02")
    lab.evidence(unit, 10, instr("Exam", comp("Total", {"4": 10}, max_score="5")))
    lab.map(unit, "Exam", "Total", one)
    lab.finalize(unit)
    cs = _ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200)
    math = _ok(_report(w.admin, "programs", w.math, w.fall["id"]), 200)
    cs_card, math_card = _plo_named(cs, "PLO 1")["card"], _plo_named(math, "MATH 1")["card"]
    assert cs_card["evidence_version_ids"] == math_card["evidence_version_ids"]
    assert (cs_card["attainment"], math_card["attainment"]) == ("4", "4")
    # AC-23.1, AC-23.2: CLO 2 has no evidence, so coverage is incomplete: 1 of 2 mapped, 1 of 2
    # expected.
    assert cs_card["status"] == "incomplete_coverage"
    assert cs_card["coverage"] == {
        "assessed": 1,
        "mapped": 2,
        "expected_assessed": 1,
        "expected": 2,
    }
    # AC-30.3, AC-06.3: shared-course evidence and contributing courses.
    with app_engine.connect() as conn:
        math_code = conn.execute(
            text("SELECT code FROM program WHERE id = :p"), {"p": w.math}
        ).scalar_one()
    assert cs["contributing_courses"] == [
        {"course_id": course, "course": f"C{w.tag}"[:10] + " 201", "shared_with": [math_code]}
    ]
    assert _plo_named(cs, "PLO 1")["trace"][0]["shared_with"] == [math_code]
    # AC-10.3: addressed in the curriculum versus evidence collected.
    cells = {(c["clo_id"], c["plo_id"]): c for c in cs["coverage_map"]}
    assert (
        cells[(one, cs_plo)]["evidence_collected"]
        and not cells[(two, cs_plo)]["evidence_collected"]
    )
    assert cells[(two, cs_plo)]["addressed"] and cells[(two, cs_plo)]["expected"]
    # AC-23.3: withheld and never imported are listed separately.
    assert {u["unit_id"]: u["state"] for u in cs["units"]}[never] == "never_imported"
    assert "Results from different programs" in cs["caution"]


def test_ac_21_3_29_4_29_6_03_2_course_report(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """Course CLO pools sections' T and N (never averaging means); sections used different
    instruments; what each viewer sees."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    a, b, c = lab.section(course, "01"), lab.section(course, "02"), lab.section(course, "03")
    lab.evidence(
        a,
        30,
        instr("Midterm", comp("Total", {"5": 10, "4": 20}, max_score="5")),
        instr("Lab", comp("Total", {"3": 5}, max_score="5")),
    )
    lab.map(a, "Midterm", "Total", clo)
    lab.map(a, "Lab", "Total", clo)
    lab.evidence(b, 10, instr("Project", comp("Total", {"2": 10}, max_score="5")))
    lab.map(b, "Project", "Total", clo)
    lab.evidence(c, 5, instr("Project", comp("Total", {"1": 4}, max_score="5")))
    lab.map(c, "Project", "Total", clo)
    lab.finalize(a, b, c)
    full = _ok(_report(w.admin, "courses", course, w.fall["id"]), 200)
    card = full["clos"][0]["card"]
    # (50 + 80 + 15 + 20 + 4) / 49 = 169/49 (3.45): pooled, not the mean of section means.
    assert (card["attainment"], card["n"]) == ("169/49", 49)
    assert full["note"] == "Sections used different instruments; results are not like-for-like."
    assert [
        (u["label"].split(" ")[1], [i["name"] for i in u["instruments"]]) for u in full["units"]
    ] == [
        ("201-01", ["Lab", "Midterm"]),
        ("201-02", ["Project"]),
        ("201-03", ["Project"]),
    ]
    small = next(u for u in full["clos"][0]["units"] if u["n"] == 4)
    assert small["small_population"] is True

    # AC-03.2: a Director of another program including the course sees course-level
    # aggregates only.
    math_dir, _ = w.director(app, sign_in_as, w.math)
    restricted = _ok(_report(math_dir, "courses", course, w.fall["id"]), 200)
    assert restricted["viewer"] == "restricted"
    assert restricted["units"] == [] and restricted["clos"][0]["units"] == []
    assert restricted["clos"][0]["card"]["attainment"] == "169/49"
    assert restricted["clos"][0]["card"]["contribution"]["instruments"] == []
    assert "201-0" not in str(restricted)

    # AC-29.4: the instructor of section 02 only sees the course aggregate, their section and
    # anonymized other sections, with the N 4 section suppressed and its complement too.
    other, _, other_id = _teacher(app, make_user)
    section_b = next(
        s
        for s in _ok(_get(w.admin, f"/api/v1/sections?term={w.fall['id']}"), 200)
        if s["reporting_unit_id"] == b
    )
    _ok(
        _post(
            w.admin, f"/api/v1/sections/{section_b['id']}/instructors", {"user_id": other_id}, w.h
        ),
        200,
    )
    mine = _ok(_report(other, "courses", course, w.fall["id"]), 200)
    assert mine["viewer"] == "instructor"
    assert [u["unit_id"] for u in mine["units"]] == [b]
    rows = mine["clos"][0]["units"]
    assert rows[0]["unit_id"] == b
    anonymous = rows[1:]
    assert all(r["label"] == "Another section" and r["unit_id"] is None for r in anonymous)
    assert sorted(r.get("suppressed", "") for r in anonymous) == [
        "Suppressed (fewer than 5 observations)",
        "Suppressed to protect a small group",
    ]


def test_report_access(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    unit = lab.section(course, "01")
    stranger, _, _ = _teacher(app, make_user)
    # Instructors have no program reports (architecture §7); a stranger has no course report.
    assert _report(lab.teacher, "programs", w.cs, w.fall["id"]).status_code == 403
    assert _report(stranger, "courses", course, w.fall["id"]).status_code == 403
    assert _get(stranger, f"/api/v1/reports/units/{unit}").status_code == 403
    assert _report(lab.teacher, "courses", course, w.fall["id"]).status_code == 200
    scope = _ok(_get(lab.teacher, f"/api/v1/reports/scope?term={w.fall['id']}"), 200)
    assert scope["programs"] == [] and [c["id"] for c in scope["courses"]] == [course]
    assert [u["id"] for u in scope["units"]] == [unit]


def test_ac_09_3_plo_reports_carry_framework_outcome_codes(
    world: World, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    lab = Lab(world, app, make_user, app_engine)
    w = world
    agency = _ok(_post(w.admin, "/api/v1/frameworks/agencies", {"name": f"Agency {w.tag}"}, w.h))
    framework = _ok(
        _post(w.admin, "/api/v1/frameworks", {"agency_id": agency["id"], "name": "Computing"}, w.h)
    )
    _ok(
        _post(
            w.admin,
            f"/api/v1/frameworks/{framework['id']}/versions",
            {
                "label": "2025",
                "effective_from_term_id": w.fall["id"],
                "outcomes": [{"code": "SO 2", "text": "Design solutions."}],
            },
            w.h,
        )
    )
    tree = _ok(_get(w.admin, "/api/v1/frameworks"), 200)
    outcome = next(a for a in tree if a["id"] == agency["id"])["frameworks"][0]["versions"][0][
        "outcomes"
    ][0]["id"]
    plo = lab.plo("PLO 2")
    _ok(
        _post(
            w.admin,
            f"/api/v1/programs/{w.cs}/outcome-mappings",
            {
                "plo_id": plo,
                "outcome_id": outcome,
                "active": True,
                "effective_from_term_id": w.fall["id"],
            },
            w.h,
        )
    )
    report = _ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200)
    assert _plo_named(report, "PLO 2")["outcome_codes"] == ["SO 2"]
    # No ABET-organized calculation exists (AC-09.3): only the code is carried.
    assert _plo_named(report, "PLO 2")["card"]["status"] == "not_assessed"


def _discontinue(lab: Lab, kind: str, ident: int) -> None:
    _ok(
        _post(
            lab.w.admin,
            f"/api/v1/{kind}/{ident}/changes",
            {"change_class": "discontinuation", "effective_from_term_id": lab.w.fall["id"]},
            lab.w.h,
        )
    )


def test_i7_001_the_diagnostic_never_reveals_a_suppressed_clo(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """REV-037 I7-001. A CS Director is full-detail for CSC 201 (responsible: CS) and
    restricted for CSC 330 (responsible: Mathematics, in both curricula). CSC 330's CLO has 4
    observations: with no other restricted CLO to hide with it, the diagnostic (4.00 + 2.00)/2
    would reveal it, so the diagnostic is withheld too. When two restricted CLOs are hidden,
    only their combined mean could be derived, and the diagnostic stays."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    plo = lab.plo("PLO 1")
    own = lab.course("201")
    shared = lab.course("330", programs=(w.cs, w.math), responsible=w.math)
    for course, freqs in ((own, {"4": 10}), (shared, {"2": 4})):
        clo = lab.clo("CLO 1", course)
        lab.link(clo, plo)
        unit = lab.section(course, "01")
        lab.evidence(unit, 10, instr("Exam", comp("Total", freqs, max_score="5")))
        lab.map(unit, "Exam", "Total", clo)
        lab.finalize(unit)
    full = _plo_named(_ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200), "PLO 1")
    assert full["card"]["diagnostic"]["value_display"] == "3.00"
    director, _ = w.director(app, sign_in_as, w.cs)
    plo_view = _plo_named(_ok(_report(director, "programs", w.cs, w.fall["id"]), 200), "PLO 1")
    diag = plo_view["card"]["diagnostic"]
    assert (diag["value"], diag["value_display"], diag["difference_display"], diag["flagged"]) == (
        None,
        None,
        None,
        None,
    )
    rows = {r["clo"].split(" ")[1]: r for r in diag["clos"]}
    assert (rows["201"]["attainment_display"], rows["330"]["attainment_display"]) == ("4.00", None)
    node = next(t for t in plo_view["trace"] if t["course"].endswith("330"))
    assert (node["attainment"], node["suppressed"]) == (
        None,
        "Suppressed (fewer than 5 observations)",
    )
    # The PLO total and pooled distribution stay visible (AC-31.1); that a viewer full-detail
    # for every other course can subtract them is the accepted D-128 limitation.

    # Two hidden restricted CLOs (one small, one its complement): the diagnostic remains, and
    # neither row can be recovered from it alone.
    second = lab.clo("CLO 2", shared)
    lab.link(second, plo)
    unit = lab.section(shared, "02")
    lab.evidence(unit, 10, instr("Lab", comp("Total", {"3": 10}, max_score="5")))
    lab.map(unit, "Lab", "Total", second)
    lab.finalize(unit)
    plo_view = _plo_named(_ok(_report(director, "programs", w.cs, w.fall["id"]), 200), "PLO 1")
    diag = plo_view["card"]["diagnostic"]
    hidden = [r for r in diag["clos"] if r.get("suppressed")]
    assert len(hidden) == 2 and all(r["attainment_display"] is None for r in hidden)
    assert diag["value_display"] == "3.00"

    # REV-038: the same Director may also read the course report. It hides the same two CLOs
    # (the N 4 one, and its complement), so 3 × 3.00 − 4.00 − (the other CLO) cannot be
    # solved: only their combined mean, 2.50, is derivable.
    course_view = _ok(_report(director, "courses", shared, w.fall["id"]), 200)
    assert course_view["viewer"] == "restricted"
    cards = {c["code"]: c["card"] for c in course_view["clos"]}
    assert (cards["CLO 1"]["suppressed"], cards["CLO 2"]["suppressed"]) == (
        "Suppressed (fewer than 5 observations)",
        "Suppressed to protect a small group",
    )
    assert all(c["attainment"] is None and c["n"] is None for c in cards.values())
    nodes = [t for t in plo_view["trace"] if t["course"].endswith("330")]
    assert len(nodes) == 2 and all(t["attainment"] is None for t in nodes)
    visible = [r["attainment_display"] for r in diag["clos"] if r["attainment_display"] is not None]
    assert visible == ["4.00"]


def test_i7_002_the_diagnostic_uses_only_evidence_that_reaches_the_plo(
    world: World, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    """REV-037 I7-002. Section 02 (mean 1.00) is finalized before CLO 1 is mapped to PLO 1, so
    it does not reach PLO 1; section 01 (mean 5.00) is finalized after. Official attainment,
    the diagnostic and coverage all use section 01 only."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    plo = lab.plo("PLO 1")
    clo = lab.clo("CLO 1", course)
    early, late = lab.section(course, "02"), lab.section(course, "01")
    lab.evidence(early, 10, instr("Exam", comp("Total", {"1": 10}, max_score="5")))
    lab.map(early, "Exam", "Total", clo)
    lab.finalize(early)
    lab.link(clo, plo)
    lab.evidence(late, 10, instr("Exam", comp("Total", {"5": 10}, max_score="5")))
    lab.map(late, "Exam", "Total", clo)
    lab.finalize(late)
    report = _ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200)
    card = _plo_named(report, "PLO 1")["card"]
    assert (card["attainment"], card["n"]) == ("5", 10)
    assert (card["diagnostic"]["value"], card["diagnostic"]["difference_display"]) == ("5", "0.00")
    assert card["diagnostic"]["clos"][0]["n"] == 10
    assert card["coverage"]["assessed"] == card["coverage"]["mapped"] == 1


def test_i7_003_a_later_discontinuation_does_not_change_an_official_report(
    world: World, app: Flask, make_user: Any, app_engine: Engine
) -> None:
    """REV-037 I7-003. After finalization, the CLO and the PLO are discontinued from the same
    term: the official section, course and program reports keep the finalized result."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    course = lab.course("201")
    plo = lab.plo("PLO 1")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, plo)
    unit = lab.section(course, "01")
    lab.evidence(unit, 10, instr("Exam", comp("Total", {"4": 10}, max_score="5")))
    lab.map(unit, "Exam", "Total", clo)
    lab.finalize(unit)

    def results() -> tuple[Any, Any, Any]:
        section = _ok(_get(w.admin, f"/api/v1/reports/units/{unit}?basis=official"), 200)
        course_report = _ok(_report(w.admin, "courses", course, w.fall["id"]), 200)
        program = _ok(_report(w.admin, "programs", w.cs, w.fall["id"]), 200)
        return (
            [(c["code"], c["card"]["attainment"]) for c in section["clos"]],
            [(c["code"], c["card"]["attainment"]) for c in course_report["clos"]],
            [(p["code"], p["card"]["attainment"]) for p in program["plos"]],
        )

    before = results()
    assert before == ([("CLO 1", "4")], [("CLO 1", "4")], [("PLO 1", "4")])
    _discontinue(lab, "clos", clo)
    _discontinue(lab, "plos", plo)
    assert results() == before
    # The preliminary view follows the curriculum as it is now.
    prelim = _ok(_report(w.admin, "courses", course, w.fall["id"], basis="preliminary"), 200)
    assert prelim["clos"] == []


def test_i7_001_course_and_program_hide_the_same_clos(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """REV-038 I7-001. The restricted course has a small CLO mapped to the PLO and a larger CLO
    that is not. The course report hides both (complement); in the program report the small
    CLO is the only unknown row, so the diagnostic is withheld."""
    lab = Lab(world, app, make_user, app_engine)
    w = world
    plo = lab.plo("PLO 1")
    own = lab.course("201")
    shared = lab.course("330", programs=(w.cs, w.math), responsible=w.math)
    first = lab.clo("CLO 1", own)
    lab.link(first, plo)
    own_unit = lab.section(own, "01")
    lab.evidence(own_unit, 10, instr("Exam", comp("Total", {"4": 10}, max_score="5")))
    lab.map(own_unit, "Exam", "Total", first)
    small, other = lab.clo("CLO 1", shared), lab.clo("CLO 2", shared)
    lab.link(small, plo)
    unit = lab.section(shared, "01")
    lab.evidence(
        unit,
        10,
        instr("Quiz", comp("Total", {"2": 4}, max_score="5")),
        instr("Lab", comp("Total", {"3": 10}, max_score="5")),
    )
    lab.map(unit, "Quiz", "Total", small)
    lab.map(unit, "Lab", "Total", other)
    lab.finalize(own_unit, unit)
    director, _ = w.director(app, sign_in_as, w.cs)
    course_view = _ok(_report(director, "courses", shared, w.fall["id"]), 200)
    assert {c["code"]: c["card"]["suppressed"] for c in course_view["clos"]} == {
        "CLO 1": "Suppressed (fewer than 5 observations)",
        "CLO 2": "Suppressed to protect a small group",
    }
    diag = _plo_named(_ok(_report(director, "programs", w.cs, w.fall["id"]), 200), "PLO 1")["card"][
        "diagnostic"
    ]
    assert diag["value"] is None and diag["suppressed"] == "Suppressed to protect a small group"


def test_d_129_consistent_suppression_cascades_across_programs() -> None:
    """D-129: a course hidden in one program's PLO is hidden in every report, and a PLO left
    with exactly one hidden restricted course hides its smallest other one, until stable."""
    from argos.reporting import visibility

    def program(*plos: dict[int, int]) -> dict[str, Any]:
        return {
            "plos": [
                {
                    "card": {
                        "contribution": {
                            "courses": [{"course_id": c, "n": n} for c, n in plo.items()]
                        }
                    }
                }
                for plo in plos
            ]
        }

    viewer = visibility.Viewer(full_courses=frozenset({9}))
    # Program A: X (4) is small, so Y (12) is its complement. Program B: Y, now hidden, is
    # alone there, so W (20) is hidden too; the full-detail course 9 is never a candidate.
    x, y, z, w = 1, 2, 3, 4
    hidden = visibility.consistent_hidden(
        [program({x: 4, y: 12, z: 40}), program({y: 12, w: 20, 9: 3})], viewer
    )
    assert hidden == {
        x: visibility.SUPPRESSED,
        y: visibility.COMPLEMENTARY,
        w: visibility.COMPLEMENTARY,
    }
    assert visibility.consistent_hidden([program({z: 40, w: 20})], viewer) == {}
