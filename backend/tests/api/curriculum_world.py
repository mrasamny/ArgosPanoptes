"""The shared synthetic curriculum used by the curriculum and section tests: a college with
two departments, two programs, three consecutive terms and one shared course."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine

from argos.audit import service as audit

ADMIN = {"role": "administrator"}  # as tests.api.conftest.ADMIN (no import cycle)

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
