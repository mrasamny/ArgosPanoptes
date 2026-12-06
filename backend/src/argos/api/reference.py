"""Frameworks, settings and the audit log (architecture §16: /frameworks, /settings, /audit;
US-09, BR-R11 – BR-R13, US-34)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from flask.typing import ResponseReturnValue
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.api.common import PageArgs, actor, engine, page, request_id
from argos.api.security import requires
from argos.audit import service as audit
from argos.curriculum import frameworks
from argos.settings import service as settings_service

blp = Blueprint(
    "reference", __name__, url_prefix="/api/v1", description="Frameworks, settings, audit"
)


# --- Frameworks ----------------------------------------------------------------------------


class OutcomeSchema(Schema):
    id = fields.Integer(required=True)
    code = fields.String(required=True)
    text = fields.String(required=True)
    adopted = fields.Boolean(required=True, metadata={"description": "A PLO has adopted it"})


class FrameworkVersionSchema(Schema):
    id = fields.Integer(required=True)
    label = fields.String(required=True)
    effective_from_term_id = fields.Integer(required=True)
    effective_from_code = fields.String(required=True)
    effective_to_term_id = fields.Integer(allow_none=True)
    effective_to_code = fields.String(allow_none=True)
    outcomes = fields.List(fields.Nested(OutcomeSchema), required=True)


class FrameworkSchema(Schema):
    id = fields.Integer(required=True)
    name = fields.String(required=True)
    versions = fields.List(fields.Nested(FrameworkVersionSchema), required=True)


class AgencySchema(Schema):
    id = fields.Integer(required=True)
    name = fields.String(required=True)
    frameworks = fields.List(fields.Nested(FrameworkSchema), required=True)


class AgencyCreate(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))


class FrameworkCreate(Schema):
    agency_id = fields.Integer(required=True)
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))


class OutcomeCreate(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    text = fields.String(required=True, validate=validate.Length(min=1, max=5000))


class OutcomeUpdate(Schema):
    text = fields.String(required=True, validate=validate.Length(min=1, max=5000))


class FrameworkVersionCreate(Schema):
    label = fields.String(required=True, validate=validate.Length(min=1, max=40))
    effective_from_term_id = fields.Integer(required=True)
    effective_to_term_id = fields.Integer(load_default=None, allow_none=True)
    outcomes = fields.List(fields.Nested(OutcomeCreate), load_default=list)


class Created(Schema):
    id = fields.Integer(required=True)


def _fctx() -> frameworks.Context:
    return frameworks.Context(actor(), request_id())


@blp.route("/frameworks", methods=["GET"])
@blp.response(200, AgencySchema(many=True))
@requires("framework.read")
def list_frameworks() -> list[dict[str, Any]]:
    """Agencies, their frameworks, versions and outcomes (AC-09.1)."""
    with engine().connect() as conn:
        return frameworks.tree(conn)


@blp.route("/frameworks/agencies", methods=["POST"])
@blp.arguments(AgencyCreate)
@blp.response(201, Created)
@requires("framework.manage")
def create_agency(body: dict[str, Any]) -> dict[str, int]:
    with engine().begin() as conn:
        return {"id": frameworks.create_agency(conn, _fctx(), body["name"])}


@blp.route("/frameworks", methods=["POST"])
@blp.arguments(FrameworkCreate)
@blp.response(201, Created)
@requires("framework.manage")
def create_framework(body: dict[str, Any]) -> dict[str, int]:
    with engine().begin() as conn:
        return {"id": frameworks.create_framework(conn, _fctx(), body["agency_id"], body["name"])}


@blp.route("/frameworks/<int:framework_id>/versions", methods=["POST"])
@blp.arguments(FrameworkVersionCreate)
@blp.response(201, Created)
@requires("framework.manage")
def create_version(body: dict[str, Any], framework_id: int) -> dict[str, int]:
    """A framework version with its outcomes and effective period (AC-09.1)."""
    with engine().begin() as conn:
        return {"id": frameworks.create_version(conn, _fctx(), framework_id=framework_id, **body)}


@blp.route("/frameworks/versions/<int:version_id>/outcomes", methods=["POST"])
@blp.arguments(OutcomeCreate)
@blp.response(201, Created)
@requires("framework.manage")
def add_outcome(body: dict[str, Any], version_id: int) -> dict[str, int]:
    with engine().begin() as conn:
        return {"id": frameworks.add_outcome(conn, _fctx(), version_id, body["code"], body["text"])}


@blp.route("/frameworks/outcomes/<int:outcome_id>", methods=["PATCH"])
@blp.arguments(OutcomeUpdate)
@blp.response(204)
@requires("framework.manage")
def update_outcome(body: dict[str, Any], outcome_id: int) -> ResponseReturnValue:
    """Correct an outcome's text while no PLO has adopted it."""
    with engine().begin() as conn:
        frameworks.update_outcome(conn, _fctx(), outcome_id, body["text"])
    return "", 204


# --- Settings ------------------------------------------------------------------------------


class SettingVersionSchema(Schema):
    version_no = fields.Integer(required=True)
    value = fields.String(required=True, metadata={"description": "Exact decimal"})
    effective_from_term_id = fields.Integer(allow_none=True)
    effective_from_code = fields.String(
        allow_none=True, metadata={"description": "Null: from the start (seeded default)"}
    )
    revision_no = fields.Integer(required=True)


class SettingSchema(Schema):
    key = fields.String(required=True)
    label = fields.String(required=True)
    default = fields.String(required=True, metadata={"description": "The seeded M-1.0 value"})
    versions = fields.List(fields.Nested(SettingVersionSchema), required=True)


class SettingsResponse(Schema):
    settings = fields.List(fields.Nested(SettingSchema), required=True)
    small_population_k = fields.Integer(
        required=True, metadata={"description": "Fixed at 5 (AC-15.5); not configurable"}
    )


class SettingChange(Schema):
    value = fields.String(required=True, validate=validate.Length(min=1, max=20))
    effective_from_term_id = fields.Integer(required=True)


class SettingChanged(Schema):
    revision_no = fields.Integer(required=True)


def _plain(value: Any) -> str:
    """A DECIMAL(9,4) shown without trailing zeros: 3.5000 → "3.5", 10.0000 → "10"."""
    text = format(value.normalize(), "f")
    return text


@blp.route("/settings", methods=["GET"])
@blp.response(200, SettingsResponse)
@requires("setting.read")
def list_settings() -> dict[str, Any]:
    """Institution-wide targets and thresholds with every version (BR-R11 – BR-R13)."""
    with engine().connect() as conn:
        versions = settings_service.versions(conn)
    out = []
    for key, (label, _low, _high) in settings_service.SETTINGS.items():
        mine = [v for v in versions if v.setting_key == key]
        out.append(
            {
                "key": key,
                "label": label,
                "default": _plain(mine[0].value),
                "versions": [
                    {
                        "version_no": v.version_no,
                        "value": _plain(v.value),
                        "effective_from_term_id": v.effective_from_term_id,
                        "effective_from_code": v.effective_from_code,
                        "revision_no": v.revision_no,
                    }
                    for v in mine
                ],
            }
        )
    return {"settings": out, "small_population_k": 5}


@blp.route("/settings/<string:key>", methods=["POST"])
@blp.arguments(SettingChange)
@blp.response(201, SettingChanged)
@requires("setting.manage")
def change_setting(body: dict[str, Any], key: str) -> dict[str, int]:
    """Record a new value effective from a term; audited with the value it replaces
    (AC-24.4, AC-25.5). Finalized results keep the values they were finalized with."""
    revision = settings_service.change(
        engine(),
        actor=actor(),
        request_id=request_id(),
        key=key,
        value=body["value"],
        effective_from_term_id=body["effective_from_term_id"],
    )
    return {"revision_no": revision}


# --- Audit log -----------------------------------------------------------------------------


class AuditArgs(PageArgs):
    occurred_from = fields.Date(load_default=None)
    occurred_to = fields.Date(load_default=None, metadata={"description": "Inclusive"})
    actor_user_id = fields.Integer(load_default=None)
    action = fields.String(load_default=None, validate=validate.Length(max=64))
    entity_type = fields.String(load_default=None, validate=validate.Length(max=64))
    entity_id = fields.String(load_default=None, validate=validate.Length(max=64))


class AuditEventSchema(Schema):
    id = fields.Integer(required=True)
    occurred_at = fields.DateTime(required=True)
    actor_kind = fields.String(required=True)
    actor_user_id = fields.Integer(allow_none=True)
    actor_name = fields.String(allow_none=True)
    auth_method = fields.String(allow_none=True)
    action = fields.String(required=True)
    entity_type = fields.String(required=True)
    entity_id = fields.String(required=True)
    reporting_unit_id = fields.Integer(allow_none=True)
    revision_no = fields.Integer(allow_none=True)
    previous_values = fields.Raw(allow_none=True)
    new_values = fields.Raw(allow_none=True)
    reason = fields.String(allow_none=True)
    request_id = fields.String(required=True)


class AuditPage(Schema):
    items = fields.List(fields.Nested(AuditEventSchema), required=True)
    total = fields.Integer(required=True)
    limit = fields.Integer(required=True)
    offset = fields.Integer(required=True)
    actions = fields.List(fields.String(), required=True)


@blp.route("/audit", methods=["GET"])
@blp.arguments(AuditArgs, location="query")
@blp.response(200, AuditPage)
@requires("audit.read")
def search_audit(args: dict[str, Any]) -> dict[str, Any]:
    """Search the audit log by date range, user, action and entity (AC-34.3)."""

    def day(d: Any) -> datetime | None:
        return None if d is None else datetime(d.year, d.month, d.day)

    end = day(args["occurred_to"])
    criteria = audit.AuditFilter(
        occurred_from=day(args["occurred_from"]),
        occurred_to=None if end is None else end + timedelta(days=1),
        actor_user_id=args["actor_user_id"],
        action=args["action"],
        entity_type=args["entity_type"],
        entity_id=args["entity_id"],
    )
    with engine().connect() as conn:
        events, total = audit.search(conn, criteria, limit=args["limit"], offset=args["offset"])
        known = audit.actions(conn)
    for event in events:
        event["occurred_at"] = event["occurred_at"].replace(tzinfo=UTC)
    return {**page(events, total, args["limit"], args["offset"]), "actions": known}
