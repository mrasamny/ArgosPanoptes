"""Administrator user management (AC-01.1, AC-01.3 – AC-01.6, AC-02.6, AC-02.9, AC-02.11,
AC-03.5; AC-34.1 for every action). Synthetic accounts only."""

from __future__ import annotations

from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from argos.access.model import Principal, ProgramPosition, RoleGrant
from argos.access.scope import covers
from argos.audit import service as audit
from tests.api.conftest import ADMIN, PASSWORD, csrf, login

HTTPS = "https://localhost"
pytestmark = pytest.mark.db


def _events(engine: Engine, user_id: int) -> list[audit.AuditEvent]:
    with engine.connect() as conn:
        return audit.events_for(conn, "user_account", user_id)


def _version(client: FlaskClient, user_id: int) -> str:
    return str(client.get(f"/api/v1/users/{user_id}", base_url=HTTPS).get_json()["version"])


def _org(engine: Engine) -> tuple[int, int, int, int]:
    """A college, a department under it, and two programs: one in the department, one not."""
    import secrets

    t = secrets.token_hex(3)
    with engine.begin() as conn:
        college = conn.execute(
            text("INSERT INTO org_unit (unit_type, code, name) VALUES ('college', :c, 'College')"),
            {"c": f"C{t}"},
        ).lastrowid
        dept = conn.execute(
            text(
                "INSERT INTO org_unit (unit_type, code, name, parent_id)"
                " VALUES ('department', :c, 'Dept', :p)"
            ),
            {"c": f"D{t}", "p": college},
        ).lastrowid
        other = conn.execute(
            text(
                "INSERT INTO org_unit (unit_type, code, name, parent_id)"
                " VALUES ('department', :c, 'Other', :p)"
            ),
            {"c": f"O{t}", "p": college},
        ).lastrowid
        cs = conn.execute(
            text(
                "INSERT INTO program (code, name, level, owning_unit_id)"
                " VALUES (:c, 'BS Computer Science', 'undergraduate', :o)"
            ),
            {"c": f"CS{t}", "o": dept},
        ).lastrowid
        math = conn.execute(
            text(
                "INSERT INTO program (code, name, level, owning_unit_id)"
                " VALUES (:c, 'BS Mathematics', 'undergraduate', :o)"
            ),
            {"c": f"MA{t}", "o": other},
        ).lastrowid
    return int(college), int(dept), int(cs), int(math)


def test_ac_01_1_create_a_director_scoped_to_one_program(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine, app: Flask
) -> None:
    admin_id, headers = sign_in_as(client, ADMIN)
    _, _, cs, math = _org(app_engine)
    r = client.post(
        "/api/v1/users",
        json={"username": f"klee-{cs}", "display_name": "Dr. K. Lee", "email": "klee@example.test"},
        headers=headers,
        base_url=HTTPS,
    )
    assert r.status_code == 201
    created = r.get_json()
    uid, one_time = created["id"], created["one_time_password"]
    assert created["must_change_password"] is True and len(one_time) >= 12
    r = client.post(
        f"/api/v1/users/{uid}/roles",
        json={"role": "director", "access": "manage", "scope_type": "program", "program_id": cs},
        headers=headers,
        base_url=HTTPS,
    )
    assert r.status_code == 201
    assert [(a["role"], a["program_id"]) for a in r.get_json()["roles"]] == [("director", cs)]

    # The new Director must change the one-time password first (AC-02.6), then holds
    # manage scope over CS only.
    other = app.test_client()
    other.environ_base["wsgi.url_scheme"] = "https"
    body = login(other, f"klee-{cs}", one_time).get_json()
    assert body["must_change_password"] is True
    with app_engine.connect() as conn:
        from argos.access.service import grants_for

        grants = grants_for(conn, uid)
    principal = Principal(uid, "local", False, False, grants)
    with app_engine.connect() as conn:
        from argos.org.service import program_position_units

        cs_pos = ProgramPosition(cs, program_position_units(conn, cs))
        math_pos = ProgramPosition(math, program_position_units(conn, math))
    assert covers(principal, cs_pos, "director", "manage")
    assert not covers(principal, math_pos, "director", "manage")
    actions = [e.action for e in _events(app_engine, uid)]
    assert actions[:2] == ["user_created", "role_assigned"]
    created_event = _events(app_engine, uid)[0]
    assert created_event.actor_user_id == admin_id
    assert created_event.new_values["password"] == {"changed": True}  # never the password


def test_ac_03_5_department_scope_covers_a_program_added_later(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    _, dept, cs, _ = _org(app_engine)
    principal = Principal(
        1, "local", False, False, (RoleGrant("director", "manage", "org_unit", org_unit_id=dept),)
    )
    r = client.post(
        "/api/v1/programs",
        json={"code": f"IT{cs}", "name": "BS IT", "level": "undergraduate", "owning_unit_id": dept},
        headers=headers,
        base_url=HTTPS,
    )
    new_program = r.get_json()["id"]
    with app_engine.connect() as conn:
        from argos.org.service import program_position_units

        later = ProgramPosition(new_program, program_position_units(conn, new_program))
    assert covers(principal, later, "director", "manage")


def test_ac_01_3_director_and_instructor_permissions_both_apply(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine
) -> None:
    uid, _ = sign_in_as(client, {"role": "director"})
    from tests.db import seed

    with app_engine.begin() as conn:
        chain = seed.chain(conn)
        conn.execute(
            text(
                "INSERT INTO section_instructor (section_id, user_id, assigned_at)"
                " VALUES (:s, :u, UTC_TIMESTAMP(6))"
            ),
            {"s": chain.section_id, "u": uid},
        )
    session = client.get("/api/v1/auth/session", base_url=HTTPS).get_json()
    assert session["is_instructor"] is True
    assert [r["role"] for r in session["roles"]] == ["director"]
    assert {"assessments", "curriculum", "sections"} <= set(session["navigation"])


def test_ac_01_4_deactivation_ends_sessions_and_refuses_sign_in(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine, app: Flask, make_user: Any
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, username = make_user()
    victim = app.test_client()
    victim.environ_base["wsgi.url_scheme"] = "https"
    assert login(victim, username).status_code == 200
    r = client.post(
        f"/api/v1/users/{uid}/deactivate",
        headers={**headers, "If-Match": _version(client, uid)},
        base_url=HTTPS,
    )
    assert r.status_code == 200 and r.get_json()["sessions_ended"] == 1
    assert victim.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401
    assert login(victim, username).status_code == 401
    event = next(e for e in _events(app_engine, uid) if e.action == "user_deactivated")
    assert event.previous_values == {"status": "active"}


def test_ac_01_5_there_is_no_self_registration(app: Flask) -> None:
    paths = {r.rule for r in app.url_map.iter_rules()}
    public_writes = [
        r.rule
        for r in app.url_map.iter_rules()
        if getattr(app.view_functions[r.endpoint], "_argos_public", False)
        and (r.methods or set()) & {"POST", "PUT", "PATCH"}
    ]
    assert public_writes == ["/api/v1/auth/login"]
    assert not any("register" in p or "signup" in p for p in paths)


def test_ac_01_6_detail_and_role_changes_apply_next_request_and_are_audited(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine, app: Flask, make_user: Any
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, username = make_user()
    user = app.test_client()
    user.environ_base["wsgi.url_scheme"] = "https"
    login(user, username)
    assert user.get("/api/v1/programs", base_url=HTTPS).status_code == 403
    r = client.patch(
        f"/api/v1/users/{uid}",
        json={"display_name": "Renamed User"},
        headers={**headers, "If-Match": _version(client, uid)},
        base_url=HTTPS,
    )
    assert r.status_code == 200 and r.get_json()["display_name"] == "Renamed User"
    r = client.post(
        f"/api/v1/users/{uid}/roles",
        json={"role": "stakeholder", "access": "read", "scope_type": "institution"},
        headers=headers,
        base_url=HTTPS,
    )
    assignment = r.get_json()["roles"][0]["id"]
    assert user.get("/api/v1/programs", base_url=HTTPS).status_code == 200  # next request
    client.delete(f"/api/v1/users/{uid}/roles/{assignment}", headers=headers, base_url=HTTPS)
    assert user.get("/api/v1/programs", base_url=HTTPS).status_code == 403
    events = {e.action: e for e in _events(app_engine, uid)}
    assert events["user_updated"].previous_values == {"display_name": "Synthetic User"}
    assert events["user_updated"].new_values == {"display_name": "Renamed User"}
    assert events["role_assigned"].new_values["role"] == "stakeholder"
    assert events["role_removed"].previous_values["role"] == "stakeholder"


def test_updates_need_the_current_version(
    client: FlaskClient, sign_in_as: Any, make_user: Any
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, _ = make_user()
    body = {"display_name": "X"}
    assert (
        client.patch(f"/api/v1/users/{uid}", json=body, headers=headers, base_url=HTTPS).status_code
        == 428
    )
    stale = str(int(_version(client, uid)) + 5)
    assert (
        client.patch(
            f"/api/v1/users/{uid}",
            json=body,
            headers={**headers, "If-Match": stale},
            base_url=HTTPS,
        ).status_code
        == 412
    )


def test_ac_02_6_reset_issues_a_one_time_password_that_must_be_changed(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine, app: Flask, make_user: Any
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, username = make_user()
    old = app.test_client()
    old.environ_base["wsgi.url_scheme"] = "https"
    login(old, username)
    r = client.post(f"/api/v1/users/{uid}/password-reset", headers=headers, base_url=HTTPS)
    one_time = r.get_json()["one_time_password"]
    assert old.get("/api/v1/auth/session", base_url=HTTPS).status_code == 401  # sessions end
    assert login(old, username, PASSWORD).status_code == 401
    user = app.test_client()
    user.environ_base["wsgi.url_scheme"] = "https"
    body = login(user, username, one_time).get_json()
    assert body["must_change_password"] is True
    assert user.get("/api/v1/terms", base_url=HTTPS).status_code == 403  # only the change
    r = user.post(
        "/api/v1/auth/password",
        json={"current_password": one_time, "new_password": "A-new-synthetic-passphrase"},
        headers={"X-CSRF-Token": body["csrf_token"]},
        base_url=HTTPS,
    )
    assert r.status_code == 200 and r.get_json()["must_change_password"] is False
    event = next(e for e in _events(app_engine, uid) if e.action == "password_reset")
    assert event.previous_values == {"password": {"changed": True}}


@pytest.mark.parametrize("method", ["local", "oidc"])
def test_ac_02_9_and_02_10_disabling_one_method_ends_only_its_sessions(
    method: str,
    client: FlaskClient,
    sign_in_as: Any,
    app_engine: Engine,
    app: Flask,
    make_user: Any,
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, username = make_user()
    user = app.test_client()
    user.environ_base["wsgi.url_scheme"] = "https"
    login(user, username)
    with app_engine.begin() as conn:  # an OIDC session for the same user
        from datetime import timedelta

        from argos.identity import sessions
        from argos.identity.clock import utcnow

        sessions.create(conn, uid, "oidc", False, utcnow(), timedelta(hours=1), b"s" * 48)
    r = client.post(
        f"/api/v1/users/{uid}/sign-in-methods",
        json={"method": method, "enabled": False},
        headers={**headers, "If-Match": _version(client, uid)},
        base_url=HTTPS,
    )
    assert r.status_code == 200 and r.get_json()["sessions_ended"] == 1
    with app_engine.connect() as conn:
        remaining = (
            conn.execute(
                text("SELECT auth_method FROM user_session WHERE user_id = :u"), {"u": uid}
            )
            .scalars()
            .all()
        )
    assert remaining == ["oidc" if method == "local" else "local"]
    if method == "local":
        assert login(user, username).status_code == 401
    else:
        assert login(user, username).status_code == 200  # local still works
    event = next(e for e in _events(app_engine, uid) if e.action == f"{method}_login_disabled")
    assert event.new_values["sessions_ended"] == 1


def test_ac_02_11_link_and_unlink_an_identity(
    client: FlaskClient, sign_in_as: Any, app_engine: Engine, make_user: Any
) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, _ = make_user()
    r = client.post(
        f"/api/v1/users/{uid}/identities",
        json={"issuer": "https://idp.test/", "subject": f"subject-{uid}"},
        headers=headers,
        base_url=HTTPS,
    )
    assert r.status_code == 201
    identity_id = r.get_json()["identities"][0]["id"]
    dup = client.post(
        f"/api/v1/users/{uid}/identities",
        json={"issuer": "https://idp.test/", "subject": f"subject-{uid}"},
        headers=headers,
        base_url=HTTPS,
    )
    assert dup.status_code == 409
    r = client.delete(
        f"/api/v1/users/{uid}/identities/{identity_id}", headers=headers, base_url=HTTPS
    )
    assert r.status_code == 200 and r.get_json()["identities"] == []
    actions = [e.action for e in _events(app_engine, uid)]
    assert "oidc_identity_linked" in actions and "oidc_identity_unlinked" in actions


def test_lockout_guards(client: FlaskClient, sign_in_as: Any, app_engine: Engine) -> None:
    admin_id, headers = sign_in_as(client, ADMIN)
    r = client.post(
        f"/api/v1/users/{admin_id}/deactivate",
        headers={**headers, "If-Match": _version(client, admin_id)},
        base_url=HTTPS,
    )
    assert r.status_code == 422
    roles = client.get(f"/api/v1/users/{admin_id}", base_url=HTTPS).get_json()["roles"]
    r = client.delete(
        f"/api/v1/users/{admin_id}/roles/{roles[0]['id']}", headers=headers, base_url=HTTPS
    )
    assert r.status_code == 422


def test_role_rules_are_checked(client: FlaskClient, sign_in_as: Any, make_user: Any) -> None:
    _, headers = sign_in_as(client, ADMIN)
    uid, _ = make_user()
    for body in (
        {"role": "administrator", "access": "manage", "scope_type": "program", "program_id": 1},
        {"role": "stakeholder", "access": "manage", "scope_type": "institution"},
        {"role": "director", "access": "manage", "scope_type": "program"},
        {"role": "director", "access": "manage", "scope_type": "org_unit", "org_unit_id": 10**9},
    ):
        r = client.post(f"/api/v1/users/{uid}/roles", json=body, headers=headers, base_url=HTTPS)
        assert r.status_code == 422, body


def test_user_list_search(client: FlaskClient, sign_in_as: Any, make_user: Any) -> None:
    _, _headers = sign_in_as(client, ADMIN)
    _, username = make_user()
    r = client.get(f"/api/v1/users?search={username}", base_url=HTTPS).get_json()
    assert [u["username"] for u in r["items"]] == [username] and r["total"] == 1
    assert csrf(client)
