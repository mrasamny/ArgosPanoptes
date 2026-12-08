"""I-9: findings (US-32) and the general export (US-33, R-06), with the requester's
visibility applied to both (AC-31.4). Synthetic data only."""

from __future__ import annotations

import csv
import io
import secrets
import zipfile
from typing import Any

from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, bindparam, text

from argos.findings import service as findings_service
from argos.reporting import export
from tests.api.curriculum_world import HTTPS, World, _get, _ok, _post
from tests.api.test_evidence import comp, instr
from tests.api.test_reports import Lab, _ac_15_4
from tests.api.test_workflow import _act, _cs_director, _finalize_report, _period, _person


def _write(c: FlaskClient, h: dict, **body: Any) -> Any:
    return c.post("/api/v1/findings", json=body, headers=h, base_url=HTTPS)


def _clo_of(lab: Lab, course: int) -> int:
    """The CLO this scenario created on the course (the newest)."""
    with lab.engine.connect() as conn:
        return int(
            conn.execute(
                text("SELECT MAX(id) FROM clo WHERE course_id = :c"), {"c": course}
            ).scalar_one()
        )


def _course_of(lab: Lab, unit: int) -> int:
    with lab.engine.connect() as conn:
        return int(
            conn.execute(
                text("SELECT course_id FROM reporting_unit WHERE id = :u"), {"u": unit}
            ).scalar_one()
        )


def _plo_id(w: World, code: str) -> int:
    report = _ok(
        _get(w.admin, f"/api/v1/reports/programs/{w.cs}?term={w.fall['id']}&basis=preliminary"),
        200,
    )
    return int(next(p["plo_id"] for p in report["plos"] if p["code"] == code))


def _listing(c: FlaskClient, path: str) -> Any:
    return _ok(_get(c, f"/api/v1/findings/{path}"), 200)


def _scenario(world: World, app: Flask, make_user: Any, app_engine: Engine) -> Any:
    lab = Lab(world, app, make_user, app_engine)
    units = _ac_15_4(lab)
    courses = {k: _course_of(lab, u) for k, u in units.items()}
    clos = {k: _clo_of(lab, c) for k, c in courses.items()}
    return lab, units, courses, clos


def _isolated(lab: Lab) -> tuple[int, int]:
    """CSC 410 (N 10, 3.50), alone under PLO 5: no viewer can have it hidden. Returns
    (course, CLO)."""
    course = lab.course("410")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, lab.plo("PLO 5"))
    unit = lab.section(course, "01")
    lab.evidence(unit, 10, instr("Exam", comp("Total", {"3.5": 10}, max_score="5")))
    lab.map(unit, "Exam", "Total", clo)
    return course, clo


# --- US-32: findings ---------------------------------------------------------------------------


def test_ac_32_1_who_records_findings_at_which_level(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """Instructors record findings per section and CLO; Directors with manage scope per
    course, CLO, PLO and program; read-only Directors, stakeholders and Administrators read
    them but do not write them (AC-32.1; architecture §7)."""
    w = world
    lab, units, courses, clos = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    plo = _plo_id(w, "PLO 2")
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, rh, _ = _cs_director(w, app, sign_in_as, access="read")
    math, mh, _ = _person(
        app,
        sign_in_as,
        {"role": "director", "access": "manage", "scope_type": "program", "program_id": w.math},
    )

    # The instructor: their section's CLO, nothing above it.
    section_clo = {"level": "section_clo", "unit_id": units["201"], "clo_id": clos["201"]}
    _ok(_write(lab.teacher, lab.h, **section_clo, basis="preliminary", body="Lab rubric helped."))
    course = {"level": "course", "course_id": courses["201"], "term_id": fall}
    plo_level = {"level": "plo", "plo_id": plo, "term_id": fall}
    for body in (course, plo_level):
        r = _write(lab.teacher, lab.h, **body, basis="preliminary", body="x")
        assert r.status_code == 403, r.get_json()
    listed = _listing(lab.teacher, f"units/{units['201']}")
    assert listed["can_write"] and [f["body"] for f in listed["findings"]] == ["Lab rubric helped."]
    assert listed["findings"][0]["mine"] and listed["findings"][0]["subject"].endswith("CLO 1")

    # The CS Director: course, CLO, PLO and program; not a section's CLO.
    for body in (
        course,
        {"level": "clo", "clo_id": clos["201"], "term_id": fall},
        plo_level,
        {"level": "program", "program_id": w.cs, "term_id": fall},
    ):
        _ok(_write(director, dh, **body, basis="official", body=f"On {body['level']}."))
    assert _write(director, dh, **section_clo, basis="official", body="x").status_code == 403

    # The Mathematics Director: CSC 201 is in Mathematics' curriculum, CS's PLO is not theirs.
    _ok(_write(math, mh, **course, basis="official", body="Shared course."))
    assert _write(math, mh, **plo_level, basis="official", body="x").status_code == 403

    # Read-only Director and Administrator: read, never write.
    for c, h in ((reader, rh), (w.admin, w.h)):
        assert _write(c, h, **plo_level, basis="official", body="x").status_code == 403
        listed = _listing(c, f"programs/{w.cs}?term={fall}")
        assert not listed["can_write"]
        assert {f["level"] for f in listed["findings"]} == {"plo", "program"}
    course_list = _listing(w.admin, f"courses/{courses['201']}?term={fall}&basis=official")
    assert sorted(f["body"] for f in course_list["findings"]) == [
        "On clo.",
        "On course.",
        "Shared course.",
    ]

    # What the finding is about must hold together; the text is required and bounded.
    for bad in (
        {**section_clo, "clo_id": clos["310"], "basis": "preliminary", "body": "x"},
        {**plo_level, "basis": "official", "body": "   "},
        {**plo_level, "basis": "official", "body": "x" * (findings_service.BODY_LIMIT + 1)},
        {**plo_level, "body": "no basis"},
    ):
        assert (
            _write(
                lab.teacher if bad["level"] == "section_clo" else director,
                lab.h if bad["level"] == "section_clo" else dh,
                **bad,
            ).status_code
            == 422
        )

    # Only the author changes a finding.
    mine = next(
        f
        for f in _listing(director, f"programs/{w.cs}?term={fall}")["findings"]
        if f["level"] == "plo"
    )
    r = math.patch(
        f"/api/v1/findings/{mine['id']}",
        json={"body": "Taken over."},
        headers={**mh, "If-Match": str(mine["version"])},
        base_url=HTTPS,
    )
    assert r.status_code == 403


def test_ac_32_2_a_finding_stays_linked_to_the_result_it_interprets(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A live finding records the basis and revision it read; a finding on a finalized report
    records the snapshot. Later evidence changes, a rewrite and a newer snapshot leave each
    link as it was (AC-32.2). The audit records the change, never the text (§5.11)."""
    w = world
    lab, units, _, _ = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    plo = _plo_id(w, "PLO 2")
    director, dh, _ = _cs_director(w, app, sign_in_as)

    live = _ok(
        _write(
            director, dh, level="plo", plo_id=plo, term_id=fall, basis="preliminary", body="Before."
        )
    )["id"]
    first = next(
        f
        for f in _listing(director, f"programs/{w.cs}?term={fall}&basis=preliminary")["findings"]
        if f["id"] == live
    )
    assert first["link"]["result_status"] == "preliminary" and first["link"]["snapshot_id"] is None

    # New evidence is a later revision; the finding keeps the revision it read.
    lab.evidence(
        units["310"],
        12,
        instr("Exam", comp("Total", {"3.5": 12}, max_score="5"), on_change="replace"),
    )
    for k in ("201", "310", "320"):
        _ok(_act(lab.teacher, lab.h, units[k], "submit"), 200)
        _ok(_act(director, dh, units[k], "finalize"), 200)
    period = _period(w)
    snap = _finalize_report(director, dh, w.cs, period)
    on_snapshot = _ok(
        _write(director, dh, level="plo", plo_id=plo, snapshot_id=snap["id"], body="Finalized.")
    )["id"]

    again = next(
        f
        for f in _listing(director, f"programs/{w.cs}?term={fall}&basis=preliminary")["findings"]
        if f["id"] == live
    )
    assert again["link"] == first["link"]
    snapped = _listing(director, f"snapshots/{snap['id']}")["findings"]
    assert [f["id"] for f in snapped] == [on_snapshot]
    assert snapped[0]["link"]["snapshot_id"] == snap["id"]
    assert snapped[0]["link"]["result_status"] == "finalized"
    assert snapped[0]["link"]["period"] == f"Fall {w.tag}"
    assert snapped[0]["period_id"] == period

    # A newer snapshot of the period starts with no findings; the older keeps its own.
    _ok(_act(director, dh, units["310"], "reopen", {"reason": "Rescored."}), 200)
    _ok(_act(lab.teacher, lab.h, units["310"], "submit"), 200)
    _ok(_act(director, dh, units["310"], "finalize"), 200)
    newer = _finalize_report(director, dh, w.cs, period)
    assert _listing(director, f"snapshots/{newer['id']}")["findings"] == []
    assert [f["id"] for f in _listing(director, f"snapshots/{snap['id']}")["findings"]] == [
        on_snapshot
    ]

    # Rewriting changes the text, not the link; a stale version is refused.
    patch = lambda version, body: director.patch(  # noqa: E731
        f"/api/v1/findings/{live}",
        json={"body": body},
        headers={**dh, "If-Match": str(version)},
        base_url=HTTPS,
    )
    rewritten = _ok(patch(first["version"], "After."), 200)
    assert rewritten["body"] == "After." and rewritten["link"] == first["link"]
    assert patch(first["version"], "Stale.").status_code == 412

    # A finding on a PLO that is not in the finalized report is refused.
    other = lab.plo("PLO 9")
    r = _write(director, dh, level="plo", plo_id=other, snapshot_id=snap["id"], body="x")
    assert r.status_code == 422

    with app_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT action, previous_values, new_values FROM audit_event"
                " WHERE entity_type = 'finding' AND entity_id IN (:a, :b) ORDER BY id"
            ),
            {"a": str(live), "b": str(on_snapshot)},
        ).all()
    assert [r.action for r in rows] == ["finding_created", "finding_created", "finding_rewritten"]
    blob = " ".join(f"{r.previous_values} {r.new_values}" for r in rows)
    for body in ("Before.", "After.", "Finalized."):
        assert body not in blob


def test_d_105_flagged_findings_are_listed_and_cleared_by_rewriting(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A finding the purge flagged (I-10 sets it; written here directly) shows the fixed
    notice, comes first in the author's list and on their task list, and is cleared by
    rewriting it (D-103 – D-105; UI design §5, §12)."""
    w = world
    _scenario(world, app, make_user, app_engine)
    director, dh, _ = _cs_director(w, app, sign_in_as)
    plo = _plo_id(w, "PLO 2")
    fid = _ok(
        _write(
            director,
            dh,
            level="plo",
            plo_id=plo,
            term_id=w.fall["id"],
            basis="preliminary",
            body="Quoted N=4.",
        )
    )["id"]
    _ok(
        _write(
            director,
            dh,
            level="program",
            program_id=w.cs,
            term_id=w.fall["id"],
            basis="preliminary",
            body="Fine.",
        )
    )
    with app_engine.begin() as conn:
        conn.execute(
            text("UPDATE finding SET needs_review = TRUE, body = :b WHERE id = :f"),
            {"b": findings_service.CLEARED_NOTICE, "f": fid},
        )
    mine = _ok(_get(director, "/api/v1/findings/mine"), 200)
    assert mine[0]["id"] == fid and mine[0]["needs_review"]
    assert mine[0]["body"] == findings_service.CLEARED_NOTICE
    task = next(
        t for t in _ok(_get(director, "/api/v1/tasks"), 200) if t["kind"] == "findings_review"
    )
    assert task["count"] == 1 and task["link"] == "/findings"

    _ok(
        director.patch(
            f"/api/v1/findings/{fid}",
            json={"body": "Rewritten without the statistic."},
            headers={**dh, "If-Match": str(mine[0]["version"])},
            base_url=HTTPS,
        ),
        200,
    )
    assert not any(
        t["kind"] == "findings_review" for t in _ok(_get(director, "/api/v1/tasks"), 200)
    )
    assert not _ok(_get(director, "/api/v1/findings/mine"), 200)[0]["needs_review"]


def test_br_r09_findings_on_a_result_hidden_from_the_viewer_are_hidden_too(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """For a restricted viewer, CSC 320 (N 4) and CSC 310 (its complement) are suppressed
    (AC-31.1). A finding can quote the result it interprets, so their findings are not
    listed for that viewer. Nor are CSC 201's: it shares PLO 2 with CSC 320, so a viewer with
    full detail of CSC 310 would have it hidden as the complement (D-135). CSC 410, alone
    under PLO 5, can be hidden from no one, so its findings are listed. Full-detail viewers
    see them all."""
    w = world
    lab, _, courses, clos = _scenario(world, app, make_user, app_engine)
    courses["410"], clos["410"] = _isolated(lab)
    fall = w.fall["id"]
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, _, _ = _cs_director(w, app, sign_in_as, access="read")
    for k in ("201", "310", "320", "410"):
        _ok(
            _write(
                director,
                dh,
                level="clo",
                clo_id=clos[k],
                term_id=fall,
                basis="preliminary",
                body=f"On {k}.",
            )
        )
        _ok(
            _write(
                director,
                dh,
                level="course",
                course_id=courses[k],
                term_id=fall,
                basis="preliminary",
                body=f"Course {k}.",
            )
        )
    q = f"?term={fall}&basis=preliminary"
    for k in ("310", "320"):
        listed = _listing(reader, f"courses/{courses[k]}{q}")
        assert listed == {"can_write": False, "findings": []}
    for k in ("201", "310", "320", "410"):
        assert len(_listing(director, f"courses/{courses[k]}{q}")["findings"]) == 2
    assert _listing(reader, f"courses/{courses['201']}{q}")["findings"] == []
    listed = _listing(reader, f"courses/{courses['410']}{q}")["findings"]
    assert sorted(f["body"] for f in listed) == ["Course 410.", "On 410."]
    assert {f["full_detail_only"] for f in listed} == {False}


# --- US-33: the general export -----------------------------------------------------------------


def _unzip(response: Any) -> dict[str, str]:
    assert response.status_code == 200, response.get_data(as_text=True)
    assert response.mimetype == "application/zip"
    with zipfile.ZipFile(io.BytesIO(response.get_data())) as z:
        return {name.split("/", 1)[1]: z.read(name).decode("utf-8-sig") for name in z.namelist()}


def _rows(files: dict[str, str], name: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(files[name])))


def test_ac_33_1_33_2_33_3_31_4_the_preliminary_package(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A Director's package for the period's current preliminary results: the Markdown report
    and five CSV files, labelled preliminary and, since it shows CSC 320 (N 4), for
    restricted distribution, in every file; findings included; formulas neutralized."""
    w = world
    lab, _, _, clos = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    plo = _plo_id(w, "PLO 2")
    director, dh, _ = _cs_director(w, app, sign_in_as)
    _ok(
        _write(
            director,
            dh,
            level="plo",
            plo_id=plo,
            term_id=fall,
            basis="preliminary",
            body='=HYPERLINK("http://x")',
        )
    )
    _ok(
        _write(
            director,
            dh,
            level="program",
            program_id=w.cs,
            term_id=fall,
            basis="preliminary",
            body="# Not a heading\n| not | a table |",
        )
    )
    _ok(
        _write(
            director,
            dh,
            level="clo",
            clo_id=clos["320"],
            term_id=fall,
            basis="preliminary",
            body="Small course note.",
        )
    )
    period = _period(w)

    summary = _ok(_get(director, f"/api/v1/exports/programs/{w.cs}/summary?period={period}"), 200)
    assert summary["preliminary"] and summary["small_population"]
    assert summary["filename"].endswith(".zip") and "preliminary" in summary["filename"]
    files = _unzip(_get(director, f"/api/v1/exports/programs/{w.cs}?period={period}"))
    assert (
        sorted(files)
        == sorted(summary["files"])
        == [
            "contributions.csv",
            "course_clo_results.csv",
            "distributions.csv",
            "findings.csv",
            "plo_results.csv",
            "report.md",
        ]
    )
    md = files["report.md"]
    assert export.PRELIMINARY_LABEL in md and export.RESTRICTED_LABEL in md
    for heading in (
        "## Methodology",
        "## Eligibility and exclusions",
        "## PLO 2",
        "## Statistical limitations",
        "## Findings",
    ):
        assert heading in md
    assert "3.68 of 5" in md and "Indicators (rule-based, not findings)" in md
    assert "> # Not a heading" in md and "\n# Not a heading" not in md

    for name in sorted(n for n in files if n.endswith(".csv")):
        rows = _rows(files, name)
        assert rows, name
        assert {r["report_status"] for r in rows} == {"Preliminary"}, name
        assert {r["distribution"] for r in rows} == {export.RESTRICTED_LABEL}, name
    plo_row = next(r for r in _rows(files, "plo_results.csv") if r["plo"] == "PLO 2")
    assert (plo_row["attainment"], plo_row["observations"]) == ("3.68", "56")
    clo_rows = {r["course"]: r for r in _rows(files, "course_clo_results.csv")}
    small = next(r for c, r in clo_rows.items() if c.endswith("320"))
    assert (small["attainment"], small["observations"], small["small_population"]) == (
        "2.50",
        "4",
        "yes",
    )
    assert (
        sum(int(r["frequency"]) for r in _rows(files, "distributions.csv") if r["plo"] == "PLO 2")
        == 56
    )
    assert any(
        r["kind"] == "instrument" and r["instrument"] == "Exam"
        for r in _rows(files, "contributions.csv")
    )
    texts = [r["text"] for r in _rows(files, "findings.csv")]
    assert '\'=HYPERLINK("http://x")' in texts and "Small course note." in texts

    # Instructors have no program reports, so no export (architecture §7).
    assert _get(lab.teacher, f"/api/v1/exports/programs/{w.cs}?period={period}").status_code == 403


def test_ac_31_4_a_restricted_viewers_package_hides_what_their_report_hides(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """The read-only Director's package: CSC 320 and CSC 310 suppressed, no section or
    instrument detail, findings on results that could be hidden left out, and no
    restricted-distribution label since it shows no small-population detail (AC-31.1, AC-31.4;
    UI design §13)."""
    w = world
    lab, _, _, clos = _scenario(world, app, make_user, app_engine)
    _, clos["410"] = _isolated(lab)
    fall = w.fall["id"]
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, _, _ = _cs_director(w, app, sign_in_as, access="read")
    for k in ("201", "320", "410"):
        _ok(
            _write(
                director,
                dh,
                level="clo",
                clo_id=clos[k],
                term_id=fall,
                basis="preliminary",
                body=f"Note on {k}.",
            )
        )
    period = _period(w)
    summary = _ok(_get(reader, f"/api/v1/exports/programs/{w.cs}/summary?period={period}"), 200)
    assert summary["preliminary"] and not summary["small_population"]
    files = _unzip(_get(reader, f"/api/v1/exports/programs/{w.cs}?period={period}"))
    assert export.RESTRICTED_LABEL not in files["report.md"]
    clo_rows = {r["course"]: r for r in _rows(files, "course_clo_results.csv")}
    for k in ("310", "320"):
        row = next(r for c, r in clo_rows.items() if c.endswith(k))
        assert (
            row["status"] == "suppressed" and row["attainment"] == "" and row["observations"] == ""
        )
    assert not any(r["kind"] == "instrument" for r in _rows(files, "contributions.csv"))
    assert "Exam" not in files["contributions.csv"] and "Exam" not in files["report.md"]
    # CSC 201 shares PLO 2 with CSC 320, so its finding is for full-detail viewers (D-135).
    assert [r["text"] for r in _rows(files, "findings.csv")] == ["Note on 410."]
    plo_row = next(r for r in _rows(files, "plo_results.csv") if r["plo"] == "PLO 2")
    assert (plo_row["attainment"], plo_row["observations"]) == ("3.68", "56")  # AC-31.1


def test_ac_33_1_the_finalized_package_and_its_findings(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """From a finalized report: labelled finalized, with its date and the findings recorded
    on it; another program's snapshot is not exportable under this program."""
    w = world
    lab, units, _, _ = _scenario(world, app, make_user, app_engine)
    director, dh, _ = _cs_director(w, app, sign_in_as)
    for k in ("201", "310", "320"):
        _ok(_act(lab.teacher, lab.h, units[k], "submit"), 200)
        _ok(_act(director, dh, units[k], "finalize"), 200)
    period = _period(w)
    snap = _finalize_report(director, dh, w.cs, period)
    plo = _plo_id(w, "PLO 2")
    _ok(
        _write(
            director,
            dh,
            level="plo",
            plo_id=plo,
            snapshot_id=snap["id"],
            body="On the finalized report.",
        )
    )
    _ok(
        _write(
            director,
            dh,
            level="plo",
            plo_id=plo,
            term_id=w.fall["id"],
            basis="official",
            body="On the live report.",
        )
    )

    summary = _ok(
        _get(director, f"/api/v1/exports/programs/{w.cs}/summary?snapshot={snap['id']}"), 200
    )
    assert not summary["preliminary"] and "finalized" in summary["filename"]
    files = _unzip(_get(director, f"/api/v1/exports/programs/{w.cs}?snapshot={snap['id']}"))
    assert export.PRELIMINARY_LABEL not in files["report.md"]
    assert "Finalized report of" in files["report.md"]
    assert {r["report_status"] for r in _rows(files, "plo_results.csv")} == {"Finalized"}
    assert [r["text"] for r in _rows(files, "findings.csv")] == ["On the finalized report."]
    assert _get(
        director, f"/api/v1/exports/programs/{w.math}?snapshot={snap['id']}"
    ).status_code in (403, 404)
    assert _get(director, f"/api/v1/exports/programs/{w.cs}").status_code == 422


def test_ac_33_3_formula_neutralization() -> None:
    """Every cell beginning with =, +, -, @, a tab or a carriage return is neutralized."""
    for start in ("=", "+", "-", "@", "\t", "\r"):
        assert export.neutralize(f"{start}1+2") == f"'{start}1+2"
    assert export.neutralize("3.68") == "3.68"
    assert export.neutralize(None) == ""
    assert export.neutralize(True) == "yes"


# --- REV-043 -----------------------------------------------------------------------------------


def _finalize_all(lab: Lab, director: FlaskClient, dh: dict, units: dict[str, Any]) -> None:
    for k in ("201", "310", "320"):
        _ok(_act(lab.teacher, lab.h, units[k], "submit"), 200)
        _ok(_act(director, dh, units[k], "finalize"), 200)


def test_i9_001_a_finding_is_never_read_on_another_basis(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """Official CSC 320 (N 4) is suppressed for the restricted viewer. After it is reopened and
    corrected to N 6, its preliminary result is shown. An official finding quoting 2.50 must
    reach that viewer neither through the preliminary list, the official list, nor an export."""
    w = world
    lab, units, courses, clos = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, _, _ = _cs_director(w, app, sign_in_as, access="read")
    _finalize_all(lab, director, dh, units)
    quoted = "Official mean 2.50 over 4 observations."
    _ok(
        _write(
            director,
            dh,
            level="clo",
            clo_id=clos["320"],
            term_id=fall,
            basis="official",
            body=quoted,
        )
    )
    _ok(_act(director, dh, units["320"], "reopen", {"reason": "Late enrolments."}), 200)
    lab.evidence(
        units["320"],
        6,
        instr("Exam", comp("Total", {"2.5": 6}, max_score="5"), on_change="replace"),
    )
    preliminary = _ok(
        _get(reader, f"/api/v1/reports/courses/{courses['320']}?term={fall}&basis=preliminary"), 200
    )
    assert preliminary["clos"][0]["card"]["attainment_display"] == "2.50"  # shown: N 6
    for basis in ("preliminary", "official"):
        listed = _listing(reader, f"courses/{courses['320']}?term={fall}&basis={basis}")
        assert listed["findings"] == [], basis
    # The Director, entitled to full detail, still reads it on the official report.
    official = _listing(director, f"courses/{courses['320']}?term={fall}&basis=official")
    assert [f["body"] for f in official["findings"]] == [quoted]
    files = _unzip(_get(reader, f"/api/v1/exports/programs/{w.cs}?period={_period(w)}"))
    assert quoted not in files["findings.csv"] and quoted not in files["report.md"]


def test_i9_002_a_finding_names_the_report_version_and_scope_it_read(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """An official finding records the revision the official report read at (the latest
    finalization), not a later curriculum revision; findings on a report with and without
    sessions are told apart (AC-32.2)."""
    w = world
    lab, units, courses, _ = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    director, dh, _ = _cs_director(w, app, sign_in_as)
    _finalize_all(lab, director, dh, units)
    with app_engine.connect() as conn:
        finalized = int(
            conn.execute(
                text(
                    "SELECT MAX(finalized_revision_no) FROM unit_assessment"
                    " WHERE reporting_unit_id IN :u"
                ).bindparams(bindparam("u", expanding=True)),
                {"u": [units[k] for k in ("201", "310", "320")]},
            ).scalar_one()
        )
    lab.plo("PLO 8")  # a later curriculum revision
    plo = _plo_id(w, "PLO 2")
    _ok(
        _write(
            director, dh, level="plo", plo_id=plo, term_id=fall, basis="official", body="Official."
        )
    )
    [f] = _listing(director, f"programs/{w.cs}?term={fall}&basis=official")["findings"]
    assert f["link"]["as_of_revision_no"] == finalized
    assert f["link"]["result_status"] == "finalized" and f["link"]["with_sessions"] is False

    course = {"level": "course", "course_id": courses["201"], "term_id": fall, "basis": "official"}
    _ok(_write(director, dh, **course, sessions=False, body="Without sessions."))
    _ok(_write(director, dh, **course, sessions=True, body="With sessions."))
    for sessions, body in (("false", "Without sessions."), ("true", "With sessions.")):
        listed = _listing(
            director, f"courses/{courses['201']}?term={fall}&sessions={sessions}&basis=official"
        )
        assert [x["body"] for x in listed["findings"]] == [body]
        assert listed["findings"][0]["link"]["with_sessions"] is (sessions == "true")
    # A preliminary finding reads the current revision.
    _ok(
        _write(
            director, dh, level="plo", plo_id=plo, term_id=fall, basis="preliminary", body="Now."
        )
    )
    [p] = _listing(director, f"programs/{w.cs}?term={fall}&basis=preliminary")["findings"]
    assert p["link"]["as_of_revision_no"] > finalized


def test_i9_003_a_finalized_package_holds_findings_on_its_own_official_results(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """D-134: a finalized package includes course and CLO findings written on the same
    official course results it contains, and leaves out preliminary findings and findings on
    official results finalized later."""
    w = world
    lab, units, _, clos = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    director, dh, _ = _cs_director(w, app, sign_in_as)
    _finalize_all(lab, director, dh, units)
    snap = _finalize_report(director, dh, w.cs, _period(w))
    url = f"/api/v1/exports/programs/{w.cs}?snapshot={snap['id']}"
    assert _rows(_unzip(_get(director, url)), "findings.csv") == []

    _ok(
        _write(
            director,
            dh,
            level="clo",
            clo_id=clos["201"],
            term_id=fall,
            basis="official",
            body="Same results.",
        )
    )
    _ok(
        _write(
            director,
            dh,
            level="clo",
            clo_id=clos["201"],
            term_id=fall,
            basis="preliminary",
            body="Preliminary.",
        )
    )
    _ok(_act(director, dh, units["310"], "reopen", {"reason": "Rescored."}), 200)
    _ok(_act(lab.teacher, lab.h, units["310"], "submit"), 200)
    _ok(_act(director, dh, units["310"], "finalize"), 200)
    _ok(
        _write(
            director,
            dh,
            level="clo",
            clo_id=clos["310"],
            term_id=fall,
            basis="official",
            body="Refinalized later.",
        )
    )

    files = _unzip(_get(director, url))
    rows = _rows(files, "findings.csv")
    assert [r["text"] for r in rows] == ["Same results."]
    assert rows[0]["linked_to"].startswith("official results for")
    assert (
        "Findings written on the same official course results this report contains."
        in files["report.md"]
    )


def test_i9_004_a_finding_on_a_result_once_hidden_stays_hidden_after_refinalization(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """D-135: an official finding quotes CSC 320's mean when it is N 4 and suppressed for the
    restricted viewer. CSC 320 is corrected to N 6 with a new mean and refinalized, so its
    official result is now shown to that viewer; the finding still is not."""
    w = world
    lab, units, courses, clos = _scenario(world, app, make_user, app_engine)
    fall = w.fall["id"]
    director, dh, _ = _cs_director(w, app, sign_in_as)
    reader, _, _ = _cs_director(w, app, sign_in_as, access="read")
    _finalize_all(lab, director, dh, units)
    quoted = "Mean 2.50 over 4 observations."
    _ok(
        _write(
            director,
            dh,
            level="clo",
            clo_id=clos["320"],
            term_id=fall,
            basis="official",
            body=quoted,
        )
    )
    _ok(_act(director, dh, units["320"], "reopen", {"reason": "Late enrolments."}), 200)
    lab.evidence(
        units["320"],
        6,
        instr("Exam", comp("Total", {"3.5": 6}, max_score="5"), on_change="replace"),
    )
    _ok(_act(lab.teacher, lab.h, units["320"], "submit"), 200)
    _ok(_act(director, dh, units["320"], "finalize"), 200)
    q = f"courses/{courses['320']}?term={fall}&basis=official"
    shown = _ok(_get(reader, f"/api/v1/reports/{q}"), 200)
    assert shown["clos"][0]["card"]["attainment_display"] == "3.50"  # now visible
    assert _listing(reader, q)["findings"] == []
    [f] = _listing(director, q)["findings"]
    assert f["body"] == quoted and f["full_detail_only"] is True


def test_i9_005_no_course_findings_for_a_period_with_only_some_sessions(
    world: World, app: Flask, make_user: Any, sign_in_as: Any, app_engine: Engine
) -> None:
    """A live course report covers the term with none or all of its sessions. A snapshot of a
    period with only one of two sessions has no matching course report, so a finding on the
    all-sessions course report is not in its package, even when the latest finalization
    revisions coincide."""
    w = world
    lab = Lab(world, app, make_user, app_engine)
    fall = w.fall["id"]
    sessions = [
        _ok(
            _post(
                w.admin,
                "/api/v1/terms",
                {
                    "parent_term_id": fall,
                    "code": f"S{secrets.token_hex(3)}",
                    "name": name,
                    "academic_year": "2025-2026",
                    "start_date": start,
                    "end_date": end,
                },
                w.h,
            )
        )["id"]
        for name, start, end in (
            ("Fall I", "2025-08-25", "2025-10-17"),
            ("Fall II", "2025-10-20", "2025-12-12"),
        )
    ]
    course = lab.course("201")
    clo = lab.clo("CLO 1", course)
    lab.link(clo, lab.plo("PLO 1"))
    director, dh, _ = _cs_director(w, app, sign_in_as)
    # The omitted session's section is finalized first, the included one last.
    for number, term in (("82", sessions[1]), ("81", sessions[0])):
        unit = lab.section(course, number, term)
        lab.evidence(unit, 10, instr("Exam", comp("Total", {"4": 10}, max_score="5")))
        lab.map(unit, "Exam", "Total", clo)
        _ok(_act(lab.teacher, lab.h, unit, "submit"), 200)
        _ok(_act(director, dh, unit, "finalize"), 200)
    _ok(
        _write(
            director,
            dh,
            level="course",
            course_id=course,
            term_id=fall,
            sessions=True,
            basis="official",
            body="All sessions.",
        )
    )
    snap = _finalize_report(director, dh, w.cs, _period(w, [sessions[0]]))
    files = _unzip(_get(director, f"/api/v1/exports/programs/{w.cs}?snapshot={snap['id']}"))
    assert _rows(files, "findings.csv") == []
