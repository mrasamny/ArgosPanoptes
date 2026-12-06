"""Colleges, departments and programs (architecture §16: /org-units, /programs; US-04)."""

from __future__ import annotations

from typing import Any

from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.api.common import IF_MATCH_PARAM, actor, engine, if_match, request_id
from argos.api.security import requires
from argos.errors import NotFound
from argos.org import service as org

blp = Blueprint(
    "org", __name__, url_prefix="/api/v1", description="Colleges, departments, programs"
)


class OrgUnitSchema(Schema):
    id = fields.Integer(required=True)
    unit_type = fields.String(required=True)
    code = fields.String(required=True)
    name = fields.String(required=True)
    parent_id = fields.Integer(allow_none=True)
    status = fields.String(required=True)
    version = fields.Integer(required=True)


class OrgUnitCreate(Schema):
    unit_type = fields.String(required=True, validate=validate.OneOf(org.UNIT_TYPES))
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    parent_id = fields.Integer(load_default=None, allow_none=True)


class OrgUnitUpdate(Schema):
    code = fields.String(validate=validate.Length(min=1, max=20))
    name = fields.String(validate=validate.Length(min=1, max=200))
    status = fields.String(validate=validate.OneOf(["active", "inactive"]))


class ProgramSchema(Schema):
    id = fields.Integer(required=True)
    code = fields.String(required=True)
    name = fields.String(required=True)
    level = fields.String(required=True)
    owning_unit_id = fields.Integer(required=True)
    owning_unit_name = fields.String(required=True)
    status = fields.String(required=True)
    version = fields.Integer(required=True)


class ProgramCreate(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    level = fields.String(required=True, validate=validate.OneOf(org.LEVELS))
    owning_unit_id = fields.Integer(required=True)


class ProgramUpdate(Schema):
    code = fields.String(validate=validate.Length(min=1, max=20))
    name = fields.String(validate=validate.Length(min=1, max=200))
    level = fields.String(validate=validate.OneOf(org.LEVELS))
    status = fields.String(validate=validate.OneOf(["active", "discontinued"]))


def _versioned(row: dict[str, Any] | None, what: str) -> dict[str, Any]:
    if row is None:
        raise NotFound(f"{what} does not exist")
    return {**row, "version": row["row_version"]}


def _ctx() -> org.Context:
    return org.Context(actor(), request_id())


@blp.route("/org-units", methods=["GET"])
@blp.response(200, OrgUnitSchema(many=True))
@requires("org.read")
def list_units() -> list[dict[str, Any]]:
    """Colleges and departments; a department's `parent_id` is its college."""
    with engine().connect() as conn:
        return [_versioned(u, "unit") for u in org.list_units(conn)]


@blp.route("/org-units", methods=["POST"])
@blp.arguments(OrgUnitCreate)
@blp.response(201, OrgUnitSchema)
@requires("org.manage")
def create_unit(body: dict[str, Any]) -> dict[str, Any]:
    """Create a college, or a department under a college (AC-04.4)."""
    with engine().begin() as conn:
        unit_id = org.create_unit(conn, _ctx(), **body)
        return _versioned(org.get_unit(conn, unit_id), "unit")


@blp.route("/org-units/<int:unit_id>", methods=["PATCH"])
@blp.arguments(OrgUnitUpdate)
@blp.response(200, OrgUnitSchema)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("org.manage")
def update_unit(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    with engine().begin() as conn:
        org.update_unit(conn, _ctx(), unit_id, if_match(), body)
        return _versioned(org.get_unit(conn, unit_id), "unit")


@blp.route("/programs", methods=["GET"])
@blp.response(200, ProgramSchema(many=True))
@requires("org.read")
def list_programs() -> list[dict[str, Any]]:
    with engine().connect() as conn:
        return [_versioned(p, "program") for p in org.list_programs(conn)]


@blp.route("/programs", methods=["POST"])
@blp.arguments(ProgramCreate)
@blp.response(201, ProgramSchema)
@requires("org.manage")
def create_program(body: dict[str, Any]) -> dict[str, Any]:
    """Create a program with a unique code, a level and one owning unit (AC-04.1)."""
    with engine().begin() as conn:
        program_id = org.create_program(conn, _ctx(), **body)
        return _versioned(org.get_program(conn, program_id), "program")


@blp.route("/programs/<int:program_id>", methods=["PATCH"])
@blp.arguments(ProgramUpdate)
@blp.response(200, ProgramSchema)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("org.manage")
def update_program(body: dict[str, Any], program_id: int) -> dict[str, Any]:
    """Rename, change level or code, discontinue or reactivate; audited. Finalized reports
    keep the name and state recorded at finalization (AC-04.2)."""
    with engine().begin() as conn:
        org.update_program(conn, _ctx(), program_id, if_match(), body)
        return _versioned(org.get_program(conn, program_id), "program")
