"""Deny by default and the decision function (AC-03.4; AC-03.1, part; ADR-008)."""

from __future__ import annotations

import re

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_smorest import Blueprint
from sqlalchemy import Connection

from argos.access.model import Principal, RoleGrant
from argos.access.policy import authorize, known_actions
from argos.api.security import check_declarations
from argos.sections.service import position
from tests.db import seed

HTTPS = "https://localhost"


@pytest.mark.db
def test_every_operation_declares_a_known_action(app: Flask) -> None:
    check_declarations(app)  # also runs at startup
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith("/api/"):
            view = app.view_functions[rule.endpoint]
            declared = getattr(view, "_argos_action", None)
            assert getattr(view, "_argos_public", False) or declared in known_actions()


def test_an_undeclared_operation_fails_the_check() -> None:
    app = Flask("probe")
    blp = Blueprint("probe", __name__, url_prefix="/api/v1")

    @blp.route("/leak")
    def leak() -> str:
        return "data"

    app.register_blueprint(blp)
    with pytest.raises(RuntimeError, match="without a declared action"):
        check_declarations(app)


@pytest.mark.db
def test_unauthenticated_requests_are_refused_everywhere_but_public(
    app: Flask, client: FlaskClient
) -> None:
    """The I-0 slice of the role x scope x access matrix (NFR-TST-003): anonymous access."""
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api/"):
            continue
        view = app.view_functions[rule.endpoint]
        for method in sorted((rule.methods or set()) - {"HEAD", "OPTIONS"}):
            path = re.sub(r"<(?:int:|string:)?\w+>", "1", rule.rule)
            r = client.open(path, method=method, base_url=HTTPS, json={})
            if getattr(view, "_argos_public", False):
                assert r.status_code != 403, rule.rule
            else:
                assert r.status_code == 401, (method, rule.rule, r.status_code)
                assert r.mimetype == "application/problem+json"


def test_unknown_action_is_denied() -> None:
    p = Principal(1, "local", True, False, (RoleGrant("administrator", "manage", "institution"),))
    assert not authorize(p, "no.such.action")
    assert not authorize(None, "session.read")


def _principal(user_id: int, *grants: RoleGrant, mfa: bool = False) -> Principal:
    return Principal(user_id, "local", mfa, False, grants)


@pytest.mark.db
def test_instructor_of_one_section_cannot_reach_another(conn: Connection) -> None:
    """AC-03.1 (decision part): the instructor of CSC 201-01 is refused CSC 201-02."""
    a = seed.chain(conn)
    instructor = seed.user(conn)
    sec_02 = seed.insert(
        conn,
        "INSERT INTO section (course_id, term_id, section_number) VALUES (:c, :t, '02')",
        {"c": a.course_id, "t": a.term_id},
    )
    conn.execute(
        seed.text(
            "INSERT INTO section_instructor (section_id, user_id, assigned_at) "
            "VALUES (:s, :u, UTC_TIMESTAMP(6))"
        ),
        {"s": a.section_id, "u": instructor},
    )
    p = _principal(instructor)
    assert authorize(p, "section.evidence.view", position(conn, a.section_id))
    assert not authorize(p, "section.evidence.view", position(conn, sec_02))
    assert not authorize(p, "section.evidence.view", position(conn, 999_999_999))


@pytest.mark.db
def test_director_scope_follows_the_responsible_program(conn: Connection) -> None:
    a = seed.chain(conn)
    b = seed.chain(conn)
    conn.execute(
        seed.text("UPDATE course SET responsible_program_id = :p WHERE id = :c"),
        {"p": a.program_id, "c": a.course_id},
    )
    resource = position(conn, a.section_id)
    program_dir = _principal(1, RoleGrant("director", "manage", "program", program_id=a.program_id))
    dept_dir = _principal(
        2, RoleGrant("director", "manage", "org_unit", org_unit_id=a.department_id)
    )
    college_dir = _principal(
        3, RoleGrant("director", "manage", "org_unit", org_unit_id=a.college_id)
    )
    read_only = _principal(4, RoleGrant("director", "read", "program", program_id=a.program_id))
    other = _principal(5, RoleGrant("director", "manage", "program", program_id=b.program_id))
    assert authorize(program_dir, "section.evidence.view", resource)
    assert authorize(dept_dir, "section.evidence.view", resource)
    assert authorize(college_dir, "section.evidence.view", resource)
    assert not authorize(read_only, "section.evidence.view", resource)
    assert not authorize(other, "section.evidence.view", resource)
    # Pending assignment: no Director is a full-detail viewer (AC-06.5).
    conn.execute(
        seed.text("UPDATE course SET responsible_program_id = NULL WHERE id = :c"),
        {"c": a.course_id},
    )
    assert not authorize(program_dir, "section.evidence.view", position(conn, a.section_id))


@pytest.mark.db
def test_program_added_to_department_later_is_covered(conn: Connection) -> None:
    """AC-03.5: scope is evaluated at access time."""
    a = seed.chain(conn)
    dept_dir = _principal(
        2, RoleGrant("director", "manage", "org_unit", org_unit_id=a.department_id)
    )
    later = seed.insert(
        conn,
        "INSERT INTO program (code, name, level, owning_unit_id) VALUES "
        "(:c, 'Later program', 'graduate', :u)",
        {"c": f"L{seed.tag()}", "u": a.department_id},
    )
    conn.execute(
        seed.text("INSERT INTO program_course (program_id, course_id) VALUES (:p, :c)"),
        {"p": later, "c": a.course_id},
    )
    conn.execute(
        seed.text("UPDATE course SET responsible_program_id = :p WHERE id = :c"),
        {"p": later, "c": a.course_id},
    )
    assert authorize(dept_dir, "section.evidence.view", position(conn, a.section_id))


def test_administrator_fails_closed_without_mfa() -> None:
    """Until TOTP and the OIDC claim check exist (I-2), no session satisfies MFA, so
    Administrator rights are not granted (AC-02.4, AC-02.12)."""
    from argos.access.model import ProgramPosition, SectionResource

    resource = SectionResource(1, 1, frozenset(), ProgramPosition(1, frozenset({1})))
    admin = RoleGrant("administrator", "manage", "institution")
    assert not authorize(_principal(9, admin), "section.evidence.view", resource)
    assert authorize(_principal(9, admin, mfa=True), "section.evidence.view", resource)
