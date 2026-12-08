"""Organization, terms, periods, frameworks, settings and the audit log (AC-04.1, AC-04.2
part, AC-04.4, AC-05.1, AC-05.3 – AC-05.5, AC-09.1, AC-24.4 part, AC-25.5, AC-34.3), and the
I-2 rows of the permission matrix (AC-03.3, AC-03.4). Synthetic data only."""

from __future__ import annotations

import re
import secrets
from fractions import Fraction
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine

from argos.audit import service as audit
from argos.engine import Configuration, outcome_result
from argos.settings import service as settings_service
from tests.api.conftest import ADMIN, STAKEHOLDER
from tests.engine.helpers import nt, src

HTTPS = "https://localhost"
pytestmark = pytest.mark.db


def _seq() -> int:
    return secrets.randbelow(10**8) + 10**6


def _post(client: FlaskClient, path: str, body: dict[str, Any], headers: dict[str, str]) -> Any:
    return client.post(path, json=body, headers=headers, base_url=HTTPS)


def _events(engine: Engine, etype: str, eid: Any) -> list[audit.AuditEvent]:
    with engine.connect() as conn:
        return audit.events_for(conn, etype, eid)


def _term(client: FlaskClient, headers: dict[str, str], seq: int | None = None, **kw: Any) -> Any:
    t = secrets.token_hex(3)
    body = {
        "code": f"FA{t}",
        "name": f"Fall {t}",
        "term_type": "fall",
        "academic_year": "2025-2026",
        "start_date": "2025-08-25",
        "end_date": "2025-12-12",
        "sequence": seq if seq is not None else _seq(),
        "submission_deadline": "2025-12-15",
        **kw,
    }
    return _post(client, "/api/v1/terms", body, headers)


# --- Organization --------------------------------------------------------------------------


def test_ac_04_4_and_04_1_colleges_departments_and_programs(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, h = sign_in_as(client, ADMIN)
    t = secrets.token_hex(3)
    college = _post(
        client,
        "/api/v1/org-units",
        {"unit_type": "college", "code": f"CST{t}", "name": "College of Science"},
        h,
    )
    assert college.status_code == 201
    cid = college.get_json()["id"]
    orphan = _post(
        client,
        "/api/v1/org-units",
        {"unit_type": "department", "code": f"X{t}", "name": "No college"},
        h,
    )
    assert orphan.status_code == 422
    dept = _post(
        client,
        "/api/v1/org-units",
        {
            "unit_type": "department",
            "code": f"CIS{t}",
            "name": "Computer Science",
            "parent_id": cid,
        },
        h,
    )
    assert dept.status_code == 201 and dept.get_json()["parent_id"] == cid
    did = dept.get_json()["id"]
    nested = _post(
        client,
        "/api/v1/org-units",
        {
            "unit_type": "department",
            "code": f"N{t}",
            "name": "Under a department",
            "parent_id": did,
        },
        h,
    )
    assert nested.status_code == 422
    program = _post(
        client,
        "/api/v1/programs",
        {
            "code": f"BSCS{t}",
            "name": "BS Computer Science",
            "level": "undergraduate",
            "owning_unit_id": did,
        },
        h,
    )
    assert program.status_code == 201
    body = program.get_json()
    assert (body["level"], body["owning_unit_id"], body["status"]) == (
        "undergraduate",
        did,
        "active",
    )
    duplicate = _post(
        client,
        "/api/v1/programs",
        {"code": f"BSCS{t}", "name": "Again", "level": "graduate", "owning_unit_id": did},
        h,
    )
    assert duplicate.status_code == 409
    assert _events(app_engine, "program", body["id"])[0].action == "program_created"


def test_ac_04_2_rename_and_discontinue_keep_their_history(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, h = sign_in_as(client, ADMIN)
    t = secrets.token_hex(3)
    cid = _post(
        client, "/api/v1/org-units", {"unit_type": "college", "code": f"C{t}", "name": "College"}, h
    ).get_json()["id"]
    p = _post(
        client,
        "/api/v1/programs",
        {"code": f"P{t}", "name": "BS Computing", "level": "undergraduate", "owning_unit_id": cid},
        h,
    ).get_json()
    r = client.patch(
        f"/api/v1/programs/{p['id']}",
        json={"name": "BS Computer Science"},
        headers={**h, "If-Match": str(p["version"])},
        base_url=HTTPS,
    )
    assert r.status_code == 200
    r = client.patch(
        f"/api/v1/programs/{p['id']}",
        json={"status": "discontinued"},
        headers={**h, "If-Match": str(r.get_json()["version"])},
        base_url=HTTPS,
    )
    assert r.get_json()["status"] == "discontinued"
    history = [
        (e.action, e.previous_values, e.new_values) for e in _events(app_engine, "program", p["id"])
    ]
    assert history[1:] == [
        ("program_renamed", {"name": "BS Computing"}, {"name": "BS Computer Science"}),
        ("program_discontinued", {"status": "active"}, {"status": "discontinued"}),
    ]


# --- Terms, sessions and periods -----------------------------------------------------------


def test_ac_05_1_sessions_inherit_the_term_sequence_and_its_versions(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, h = sign_in_as(client, ADMIN)
    seq = _seq()
    fall = _term(client, h, seq).get_json()
    sessions = []
    for name in ("Fall Accelerated I", "Fall Accelerated II"):
        r = _post(
            client,
            "/api/v1/terms",
            {
                "parent_term_id": fall["id"],
                "code": f"S{secrets.token_hex(3)}",
                "name": name,
                "academic_year": "2025-2026",
                "start_date": "2025-08-25",
                "end_date": "2025-10-17",
            },
            h,
        )
        assert r.status_code == 201
        sessions.append(r.get_json())
    assert [(s["sequence"], s["effective_sequence"]) for s in sessions] == [(None, seq)] * 2
    # A setting effective from Fall applies to its sessions too.
    settings_service.change(
        app_engine,
        actor=audit.SYSTEM,
        request_id="t",
        key="mean_target",
        value="3.75",
        effective_from_term_id=fall["id"],
    )
    with app_engine.connect() as conn:
        for s in sessions:
            assert settings_service.resolve(conn, s["id"])["mean_target"].value == Fraction(15, 4)
        assert settings_service.resolve(conn, fall["id"]) == settings_service.resolve(
            conn, sessions[0]["id"]
        )


def test_ac_05_3_a_session_cannot_have_sessions(client: FlaskClient, sign_in_as: Any) -> None:
    _, h = sign_in_as(client, ADMIN)
    fall = _term(client, h).get_json()
    session = _post(
        client,
        "/api/v1/terms",
        {
            "parent_term_id": fall["id"],
            "code": f"S{secrets.token_hex(3)}",
            "name": "Session",
            "academic_year": "2025-2026",
            "start_date": "2025-08-25",
            "end_date": "2025-10-17",
        },
        h,
    ).get_json()
    r = _post(
        client,
        "/api/v1/terms",
        {
            "parent_term_id": session["id"],
            "code": f"S{secrets.token_hex(3)}",
            "name": "Nested",
            "academic_year": "2025-2026",
            "start_date": "2025-08-25",
            "end_date": "2025-09-17",
        },
        h,
    )
    assert r.status_code == 422


def test_ac_05_4_a_planned_term_sequence_can_be_corrected(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    """REV-031 I2-002: the sequence of a planned term is editable, with the version check."""
    _, h = sign_in_as(client, ADMIN)
    term = _term(client, h).get_json()
    corrected = _seq()
    r = client.patch(
        f"/api/v1/terms/{term['id']}",
        json={"sequence": corrected},
        headers={**h, "If-Match": str(term["version"])},
        base_url=HTTPS,
    )
    assert r.status_code == 200 and r.get_json()["sequence"] == corrected
    stale = client.patch(
        f"/api/v1/terms/{term['id']}",
        json={"sequence": _seq()},
        headers={**h, "If-Match": str(term["version"])},
        base_url=HTTPS,
    )
    assert stale.status_code == 412
    event = _events(app_engine, "term", term["id"])[-1]
    assert event.action == "term_updated"
    assert event.new_values == {"sequence": corrected}


def test_ac_05_4_term_lifecycle_is_audited_and_ordered_by_sequence(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, h = sign_in_as(client, ADMIN)
    base = _seq()
    # Created out of date order; listed by sequence, never by date or code.
    later = _term(
        client,
        h,
        base + 1,
        code=f"AA{secrets.token_hex(2)}",
        start_date="2024-01-01",
        end_date="2024-05-01",
    ).get_json()
    earlier = _term(
        client,
        h,
        base,
        code=f"ZZ{secrets.token_hex(2)}",
        start_date="2026-01-01",
        end_date="2026-05-01",
        submission_deadline=None,
    ).get_json()
    ids = [t["id"] for t in client.get("/api/v1/terms", base_url=HTTPS).get_json()]
    assert ids.index(earlier["id"]) < ids.index(later["id"])

    version = earlier["version"]
    for action, status in (("activate", "active"), ("close", "closed"), ("reopen", "active")):
        r = _post(
            client,
            f"/api/v1/terms/{earlier['id']}/status",
            {"action": action},
            {**h, "If-Match": str(version)},
        )
        assert r.status_code == 200 and r.get_json()["status"] == status
        version = r.get_json()["version"]
    # The sequence is fixed once the term is no longer planned.
    r = client.patch(
        f"/api/v1/terms/{earlier['id']}",
        json={"sequence": base + 99},
        headers={**h, "If-Match": str(version)},
        base_url=HTTPS,
    )
    assert r.status_code == 422
    r = client.patch(
        f"/api/v1/terms/{earlier['id']}",
        json={"name": "Renamed"},
        headers={**h, "If-Match": str(version)},
        base_url=HTTPS,
    )
    assert r.status_code == 200
    actions = [e.action for e in _events(app_engine, "term", earlier["id"])]
    assert actions == [
        "term_created",
        "term_activated",
        "term_closed",
        "term_reopened",
        "term_updated",
    ]


def test_ac_05_5_a_term_records_its_attributes(client: FlaskClient, sign_in_as: Any) -> None:
    _, h = sign_in_as(client, ADMIN)
    body = _term(client, h, start_date="2025-08-25", end_date="2025-12-12").get_json()
    assert {
        k: body[k]
        for k in (
            "term_type",
            "academic_year",
            "start_date",
            "end_date",
            "status",
            "submission_deadline",
        )
    } == {
        "term_type": "fall",
        "academic_year": "2025-2026",
        "start_date": "2025-08-25",
        "end_date": "2025-12-12",
        "status": "planned",
        "submission_deadline": "2025-12-15",
    }
    # Dates may overlap another term's.
    assert _term(client, h, start_date="2025-08-25", end_date="2025-12-12").status_code == 201
    assert _term(client, h, academic_year="2025-2027").status_code == 422
    assert _term(client, h, start_date="2025-12-12", end_date="2025-08-25").status_code == 422


def test_periods_list_terms_and_sessions_explicitly(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, h = sign_in_as(client, ADMIN)
    fall = _term(client, h).get_json()
    session = _post(
        client,
        "/api/v1/terms",
        {
            "parent_term_id": fall["id"],
            "code": f"S{secrets.token_hex(3)}",
            "name": "Session",
            "academic_year": "2025-2026",
            "start_date": "2025-08-25",
            "end_date": "2025-10-17",
        },
        h,
    ).get_json()
    t = secrets.token_hex(3)
    with_sessions = _post(
        client,
        "/api/v1/periods",
        {
            "code": f"W{t}",
            "name": "Fall including sessions",
            "term_ids": [fall["id"], session["id"]],
        },
        h,
    )
    assert with_sessions.status_code == 201
    p = with_sessions.get_json()
    assert p["term_ids"] == sorted([fall["id"], session["id"]])
    r = client.patch(
        f"/api/v1/periods/{p['id']}",
        json={"term_ids": [fall["id"]]},
        headers={**h, "If-Match": str(p["version"])},
        base_url=HTTPS,
    )
    assert r.get_json()["term_ids"] == [fall["id"]]
    event = _events(app_engine, "period", p["id"])[-1]
    assert event.new_values["term_ids"] == [fall["id"]]


# --- Frameworks ----------------------------------------------------------------------------


def test_ac_09_1_agency_framework_version_and_outcomes(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, h = sign_in_as(client, ADMIN)
    start = _term(client, h).get_json()
    t = secrets.token_hex(3)
    agency = _post(client, "/api/v1/frameworks/agencies", {"name": f"ABET {t}"}, h).get_json()
    framework = _post(
        client, "/api/v1/frameworks", {"agency_id": agency["id"], "name": "Computing (CAC)"}, h
    ).get_json()
    r = _post(
        client,
        f"/api/v1/frameworks/{framework['id']}/versions",
        {
            "label": "2025-26",
            "effective_from_term_id": start["id"],
            "outcomes": [
                {"code": "1", "text": "Synthetic outcome one."},
                {"code": "2", "text": "Synthetic outcome two."},
            ],
        },
        h,
    )
    assert r.status_code == 201
    tree = client.get("/api/v1/frameworks", base_url=HTTPS).get_json()
    mine = next(a for a in tree if a["id"] == agency["id"])
    version = mine["frameworks"][0]["versions"][0]
    assert version["label"] == "2025-26" and version["effective_from_code"] == start["code"]
    assert [o["code"] for o in version["outcomes"]] == ["1", "2"]
    dup = _post(
        client,
        f"/api/v1/frameworks/{framework['id']}/versions",
        {"label": "2025-26", "effective_from_term_id": start["id"], "outcomes": []},
        h,
    )
    assert dup.status_code == 409
    event = _events(app_engine, "framework_version", version["id"])[0]
    assert event.new_values["outcome_codes"] == ["1", "2"]


def test_da_05_a_recorded_version_never_gains_an_outcome(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    """REV-031 I2-001: a changed outcome set is a new framework version; the recorded
    version keeps the outcomes it was recorded (and adopted) with."""
    _, h = sign_in_as(client, ADMIN)
    start = _term(client, h).get_json()
    t = secrets.token_hex(3)
    agency = _post(client, "/api/v1/frameworks/agencies", {"name": f"Agency {t}"}, h).get_json()
    framework = _post(
        client, "/api/v1/frameworks", {"agency_id": agency["id"], "name": "Synthetic"}, h
    ).get_json()
    versions = f"/api/v1/frameworks/{framework['id']}/versions"
    one = [{"code": "1", "text": "Synthetic outcome one."}]
    first = _post(
        client, versions, {"label": "v1", "effective_from_term_id": start["id"], "outcomes": one}, h
    ).get_json()

    added = _post(
        client,
        f"/api/v1/frameworks/versions/{first['id']}/outcomes",
        {"code": "2", "text": "Synthetic outcome two."},
        h,
    )
    assert added.status_code in (404, 405)

    two = [*one, {"code": "2", "text": "Synthetic outcome two."}]
    second = _post(
        client, versions, {"label": "v2", "effective_from_term_id": start["id"], "outcomes": two}, h
    )
    assert second.status_code == 201

    tree = client.get("/api/v1/frameworks", base_url=HTTPS).get_json()
    mine = next(a for a in tree if a["id"] == agency["id"])
    recorded = mine["frameworks"][0]["versions"]
    codes = {v["label"]: [o["code"] for o in v["outcomes"]] for v in recorded}
    assert codes == {"v1": ["1"], "v2": ["1", "2"]}
    assert [e.action for e in _events(app_engine, "framework_version", first["id"])] == [
        "framework_version_created"
    ]


# --- Settings ------------------------------------------------------------------------------


def test_ac_25_5_and_24_4_threshold_changes_are_audited_and_never_change_attainment(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    admin_id, h = sign_in_as(client, ADMIN)
    term = _term(client, h).get_json()
    r = _post(
        client,
        "/api/v1/settings/instrument_share_threshold",
        {"value": "95", "effective_from_term_id": term["id"]},
        h,
    )
    assert r.status_code == 201
    revision = r.get_json()["revision_no"]
    events = _events(app_engine, "setting", "instrument_share_threshold")
    last = events[-1]
    assert (last.action, last.actor_user_id) == ("setting_changed", admin_id)
    assert (
        last.new_values["value"] == "95"
        and last.new_values["effective_from_term"] == (term["code"])
    )
    assert last.previous_values["value"] == "50.0000"

    # The AC-25.2 example: the exam is 90.9% of observations. Flagged at 50, not at 95;
    # official attainment is unchanged either way.
    datasets = [nt("exam", 50, 200, src("Exam", "Q1")), nt("lab", 5, 15, src("Lab", "L1"))]
    with app_engine.connect() as conn:
        before = settings_service.engine_values(
            settings_service.resolve(conn, term["id"], revision - 1)
        )
        after = settings_service.engine_values(settings_service.resolve(conn, term["id"]))
    at_50 = outcome_result(datasets, Configuration.of(**before))
    at_95 = outcome_result(datasets, Configuration.of(**after))
    assert at_50.contribution is not None and at_95.contribution is not None
    assert [i.warning for i in at_50.contribution.instruments] == [True, False]
    assert [i.warning for i in at_95.contribution.instruments] == [False, False]
    assert at_50.attainment == at_95.attainment == Fraction(215, 55)

    listing = client.get("/api/v1/settings", base_url=HTTPS).get_json()
    assert listing["small_population_k"] == 5
    share = next(s for s in listing["settings"] if s["key"] == "instrument_share_threshold")
    assert share["default"] == "50"
    assert share["versions"][-1]["value"] == "95"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("mean_target", "5.5"),
        ("percentage_target", "101"),
        ("low_n_threshold", "0"),
        ("low_n_threshold", "2.5"),
        ("mean_target", "3.12345"),
        ("mean_target", "abc"),
    ],
)
def test_setting_values_are_range_checked(
    key: str, value: str, client: FlaskClient, sign_in_as: Any
) -> None:
    _, h = sign_in_as(client, ADMIN)
    term = _term(client, h).get_json()
    r = _post(
        client, f"/api/v1/settings/{key}", {"value": value, "effective_from_term_id": term["id"]}, h
    )
    assert r.status_code == 422


def test_a_setting_cannot_take_effect_from_a_session(client: FlaskClient, sign_in_as: Any) -> None:
    _, h = sign_in_as(client, ADMIN)
    fall = _term(client, h).get_json()
    session = _post(
        client,
        "/api/v1/terms",
        {
            "parent_term_id": fall["id"],
            "code": f"S{secrets.token_hex(3)}",
            "name": "Session",
            "academic_year": "2025-2026",
            "start_date": "2025-08-25",
            "end_date": "2025-10-17",
        },
        h,
    ).get_json()
    r = _post(
        client,
        "/api/v1/settings/mean_target",
        {"value": "3.6", "effective_from_term_id": session["id"]},
        h,
    )
    assert r.status_code == 422


# --- Audit log -----------------------------------------------------------------------------


def test_ac_34_3_administrators_search_the_audit_log(client: FlaskClient, sign_in_as: Any) -> None:
    admin_id, h = sign_in_as(client, ADMIN)
    term = _term(client, h).get_json()
    r = client.get(f"/api/v1/audit?entity_type=term&entity_id={term['id']}", base_url=HTTPS)
    assert r.status_code == 200
    body = r.get_json()
    assert body["total"] == 1 and body["items"][0]["action"] == "term_created"
    assert body["items"][0]["actor_user_id"] == admin_id
    assert "term_created" in body["actions"]
    by_user = client.get(
        f"/api/v1/audit?actor_user_id={admin_id}&action=term_created&limit=5", base_url=HTTPS
    ).get_json()
    assert by_user["items"] and all(e["action"] == "term_created" for e in by_user["items"])
    today = client.get(
        "/api/v1/audit?occurred_from=2000-01-01&occurred_to=2000-01-02", base_url=HTTPS
    ).get_json()
    assert today["total"] == 0


# --- The I-2 rows of the permission matrix (architecture §7; AC-03.3, AC-03.4) ---------------

READS = {
    "/api/v1/users": {"admin"},
    "/api/v1/audit": {"admin"},
    "/api/v1/org-units": {"admin", "director", "director_read", "stakeholder"},
    "/api/v1/programs": {"admin", "director", "director_read", "stakeholder"},
    "/api/v1/frameworks": {"admin", "director", "director_read", "stakeholder"},
    "/api/v1/settings": {"admin", "director", "director_read", "stakeholder"},
    "/api/v1/terms": {"admin", "director", "director_read", "stakeholder", "instructor"},
    "/api/v1/periods": {"admin", "director", "director_read", "stakeholder", "instructor"},
}

PERSONAS: dict[str, tuple[dict[str, Any], ...]] = {
    "admin": (ADMIN,),
    "director": ({"role": "director"},),
    "director_read": ({"role": "director", "access": "read"},),
    "stakeholder": (STAKEHOLDER,),
    "instructor": (),
}


@pytest.mark.parametrize("persona", sorted(PERSONAS))
def test_read_matrix(persona: str, client: FlaskClient, sign_in_as: Any) -> None:
    sign_in_as(client, *PERSONAS[persona])
    for path, allowed in READS.items():
        status = client.get(path, base_url=HTTPS).status_code
        assert (status == 200) is (persona in allowed), (persona, path, status)


@pytest.mark.parametrize("persona", ["director", "director_read", "stakeholder", "instructor"])
def test_ac_03_3_only_administrators_change_administration_data(
    persona: str, app: Flask, client: FlaskClient, sign_in_as: Any
) -> None:
    """Every state-changing administration endpoint refuses non-Administrators, including
    the read-only stakeholder (AC-03.3)."""
    _, h = sign_in_as(client, *PERSONAS[persona])
    checked = 0
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api/v1/") or rule.rule.startswith("/api/v1/auth"):
            continue
        if rule.endpoint.startswith(("curriculum.", "sections.", "workflow.", "findings.")):
            continue  # Directors manage curriculum and sections, review, and record findings
            # (I-3, I-4, I-8, I-9); instructors record findings on their sections (I-9)
        if rule.endpoint == "reports.finalize_program_report":
            continue  # Directors finalize their program's report (I-8)
        for method in sorted((rule.methods or set()) & {"POST", "PATCH", "PUT", "DELETE"}):
            path = re.sub(r"<(?:int:|string:)?\w+>", "1", rule.rule)
            r = client.open(
                path, method=method, json={}, headers={**h, "If-Match": "1"}, base_url=HTTPS
            )
            assert r.status_code == 403, (persona, method, rule.rule, r.status_code)
            checked += 1
    assert checked >= 20
