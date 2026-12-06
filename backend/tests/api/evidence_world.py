"""The evidence test world: two sections of CSC 201 in fall, each with its own instructor
(AC-03.1). Shared by the evidence (I-5) and mapping (I-6) tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient

from tests.api.conftest import csrf, login
from tests.api.curriculum_world import World, _ok, _post


@dataclass
class Units:
    w: World
    one: int
    two: int
    section_one: int
    section_two: int
    teacher: FlaskClient
    h: dict[str, str]
    teacher_id: int
    other: FlaskClient
    other_h: dict[str, str]


def _teacher(app: Flask, make_user: Any) -> tuple[FlaskClient, dict[str, str], int]:
    uid, username = make_user()
    c = app.test_client()
    assert login(c, username).status_code == 200
    return c, csrf(c), uid


@pytest.fixture
def units(world: World, app: Flask, make_user: Any) -> Units:
    """CSC 201-01 and -02 in fall, each with its own instructor (AC-03.1)."""
    w = world
    teacher, h, teacher_id = _teacher(app, make_user)
    other, other_h, other_id = _teacher(app, make_user)
    ids = []
    for number, uid in (("01", teacher_id), ("02", other_id)):
        s = _ok(
            _post(
                w.admin,
                f"/api/v1/courses/{w.course}/sections",
                {"term_id": w.fall["id"], "section_number": number, "instructor_ids": [uid]},
                w.h,
            )
        )
        ids.append((s["reporting_unit_id"], s["id"]))
    return Units(
        w, ids[0][0], ids[1][0], ids[0][1], ids[1][1], teacher, h, teacher_id, other, other_h
    )
