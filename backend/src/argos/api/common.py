"""Shared helpers for the API views: settings, engine, the acting user, If-Match, paging."""

from __future__ import annotations

from typing import Any

from flask import current_app, g, request
from marshmallow import Schema, fields, validate
from sqlalchemy import Engine

from argos.audit import service as audit
from argos.config import Settings
from argos.errors import PreconditionRequired


def settings() -> Settings:
    return current_app.config["ARGOS_SETTINGS"]  # type: ignore[no-any-return]


def engine() -> Engine:
    return current_app.config["ARGOS_ENGINE"]  # type: ignore[no-any-return]


def actor() -> audit.Actor:
    principal = g.principal
    return audit.Actor("user", principal.user_id, principal.auth_method)


def request_id() -> str:
    return str(g.request_id)


def if_match() -> int:
    """The `version` the client last read, from If-Match (architecture §16). Missing: 428."""
    raw = (request.headers.get("If-Match") or "").strip().removeprefix("W/").strip('"')
    if not raw.isdigit():
        raise PreconditionRequired()
    return int(raw)


class PageArgs(Schema):
    limit = fields.Integer(load_default=50, validate=validate.Range(min=1, max=100))
    offset = fields.Integer(load_default=0, validate=validate.Range(min=0))


def page(items: list[Any], total: int, limit: int, offset: int) -> dict[str, Any]:
    return {"items": items, "total": total, "limit": limit, "offset": offset}


IF_MATCH_PARAM = {
    "in": "header",
    "name": "If-Match",
    "required": True,
    "schema": {"type": "string"},
    "description": "The record's `version` as last read; a stale value returns 412.",
}


class Created(Schema):
    """The id of a created record (shared, so the OpenAPI document has one schema)."""

    id = fields.Integer(required=True)


def protocol() -> Any:
    """The purge protocol (`ops.protocol.Protocol`), or None where it is not configured."""
    return current_app.config.get("ARGOS_PROTOCOL")
