"""Terms, sessions and periods (architecture §16: /terms, /periods; US-05)."""

from __future__ import annotations

from typing import Any

from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.api.common import IF_MATCH_PARAM, actor, engine, if_match, request_id
from argos.api.security import requires
from argos.errors import NotFound
from argos.terms import service as terms

blp = Blueprint("terms", __name__, url_prefix="/api/v1", description="Terms, sessions, periods")


class TermSchema(Schema):
    id = fields.Integer(required=True)
    parent_term_id = fields.Integer(allow_none=True)
    code = fields.String(required=True)
    name = fields.String(required=True)
    term_type = fields.String(required=True)
    academic_year = fields.String(required=True)
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    sequence = fields.Integer(allow_none=True, metadata={"description": "Null for a session"})
    effective_sequence = fields.Integer(
        required=True, metadata={"description": "A session's is its parent term's (AC-05.1)"}
    )
    status = fields.String(required=True)
    submission_deadline = fields.Date(allow_none=True)
    version = fields.Integer(required=True)


class TermCreate(Schema):
    parent_term_id = fields.Integer(
        load_default=None, allow_none=True, metadata={"description": "Set to create a session"}
    )
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    term_type = fields.String(
        load_default="session", validate=validate.OneOf([*terms.TERM_TYPES, "session"])
    )
    academic_year = fields.String(required=True, validate=validate.Length(equal=9))
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    sequence = fields.Integer(load_default=None, allow_none=True)
    submission_deadline = fields.Date(load_default=None, allow_none=True)


class TermUpdate(Schema):
    code = fields.String(validate=validate.Length(min=1, max=20))
    name = fields.String(validate=validate.Length(min=1, max=100))
    academic_year = fields.String(validate=validate.Length(equal=9))
    start_date = fields.Date()
    end_date = fields.Date()
    sequence = fields.Integer(allow_none=True)
    submission_deadline = fields.Date(allow_none=True)


class TermTransition(Schema):
    action = fields.String(required=True, validate=validate.OneOf(["activate", "close", "reopen"]))


class PeriodSchema(Schema):
    id = fields.Integer(required=True)
    code = fields.String(required=True)
    name = fields.String(required=True)
    term_ids = fields.List(fields.Integer(), required=True)
    version = fields.Integer(required=True)


class PeriodCreate(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    term_ids = fields.List(fields.Integer(), required=True, validate=validate.Length(min=1))


class PeriodUpdate(Schema):
    code = fields.String(validate=validate.Length(min=1, max=30))
    name = fields.String(validate=validate.Length(min=1, max=100))
    term_ids = fields.List(fields.Integer(), validate=validate.Length(min=1))


def _ctx() -> terms.Context:
    return terms.Context(actor(), request_id())


def _term(conn: Any, term_id: int) -> dict[str, Any]:
    row = terms.get_term(conn, term_id)
    if row is None:
        raise NotFound("term does not exist")
    return {**row, "version": row["row_version"]}


def _period(conn: Any, period_id: int) -> dict[str, Any]:
    for p in terms.list_periods(conn):
        if p["id"] == period_id:
            return {**p, "version": p["row_version"]}
    raise NotFound("period does not exist")


@blp.route("/terms", methods=["GET"])
@blp.response(200, TermSchema(many=True))
@requires("term.read")
def list_terms() -> list[dict[str, Any]]:
    """Terms in sequence order, each followed by its sessions (BR-R06)."""
    with engine().connect() as conn:
        return [{**t, "version": t["row_version"]} for t in terms.list_terms(conn)]


@blp.route("/terms", methods=["POST"])
@blp.arguments(TermCreate)
@blp.response(201, TermSchema)
@requires("term.manage")
def create_term(body: dict[str, Any]) -> dict[str, Any]:
    """Create a term, or a session of a term (AC-05.1, AC-05.3, AC-05.5)."""
    with engine().begin() as conn:
        term_id = terms.create_term(conn, _ctx(), **body)
        return _term(conn, term_id)


@blp.route("/terms/<int:term_id>", methods=["PATCH"])
@blp.arguments(TermUpdate)
@blp.response(200, TermSchema)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("term.manage")
def update_term(body: dict[str, Any], term_id: int) -> dict[str, Any]:
    with engine().begin() as conn:
        terms.update_term(conn, _ctx(), term_id, if_match(), body)
        return _term(conn, term_id)


@blp.route("/terms/<int:term_id>/status", methods=["POST"])
@blp.arguments(TermTransition)
@blp.response(200, TermSchema)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("term.manage")
def change_status(body: dict[str, Any], term_id: int) -> dict[str, Any]:
    """Activate, close or reopen (AC-05.4)."""
    with engine().begin() as conn:
        terms.transition(conn, _ctx(), term_id, if_match(), body["action"])
        return _term(conn, term_id)


@blp.route("/periods", methods=["GET"])
@blp.response(200, PeriodSchema(many=True))
@requires("term.read")
def list_periods() -> list[dict[str, Any]]:
    with engine().connect() as conn:
        return [{**p, "version": p["row_version"]} for p in terms.list_periods(conn)]


@blp.route("/periods", methods=["POST"])
@blp.arguments(PeriodCreate)
@blp.response(201, PeriodSchema)
@requires("term.manage")
def create_period(body: dict[str, Any]) -> dict[str, Any]:
    """A named set of terms and sessions, listed explicitly (AC-05.2)."""
    with engine().begin() as conn:
        period_id = terms.create_period(conn, _ctx(), **body)
        return _period(conn, period_id)


@blp.route("/periods/<int:period_id>", methods=["PATCH"])
@blp.arguments(PeriodUpdate)
@blp.response(200, PeriodSchema)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("term.manage")
def update_period(body: dict[str, Any], period_id: int) -> dict[str, Any]:
    with engine().begin() as conn:
        terms.update_period(conn, _ctx(), period_id, if_match(), body)
        return _period(conn, period_id)
