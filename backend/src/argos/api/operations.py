"""Corrections that remove evidence (BR-R08; UI design §6.9, §7.5) and system status
(UI design §10.8): `/units/{id}/corrections`, `/admin/system` (architecture §9.1, §16)."""

from __future__ import annotations

from typing import Any

from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.api.common import actor, engine, protocol, request_id
from argos.api.evidence import Correction, _unit
from argos.api.security import requires
from argos.ops import purge, status

blp = Blueprint(
    "operations",
    __name__,
    url_prefix="/api/v1",
    description="Corrections that remove evidence, and system status",
)


class CorrectionInput(Schema):
    instrument_names = fields.List(
        fields.String(validate=validate.Length(min=1, max=200)),
        required=True,
        validate=validate.Length(min=1, max=50),
        metadata={"description": "The instruments named in the correction (AC-15.1)"},
    )
    confirmation = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100),
        metadata={"description": "The section's name, typed by the user (UI design §6.9)"},
    )


class PendingCorrection(Schema):
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    term_name = fields.String(required=True)
    requested_by = fields.Integer(required=True)
    requested_at = fields.DateTime(required=True)
    state = fields.String(required=True)
    alert = fields.Boolean(required=True)


class Receipt(Schema):
    seq = fields.Integer(required=True)
    signed_at = fields.DateTime(required=True)
    accepted_at = fields.DateTime(allow_none=True, required=True)
    last_backup = fields.String(allow_none=True, required=True)


class Rejected(Schema):
    at = fields.String(required=True)
    reason = fields.String(required=True)


class LedgerState(Schema):
    records = fields.Integer(required=True)
    head = fields.Integer(required=True)
    mirror_complete = fields.Boolean(required=True)
    error = fields.String(allow_none=True, required=True)


class Startup(Schema):
    at = fields.String(required=True)
    open = fields.Boolean(required=True)
    reason = fields.String(allow_none=True, required=True)
    restore = fields.Boolean(required=True)
    purges_completed = fields.Integer(required=True)
    purges_waiting = fields.Integer(required=True)


class Backups(Schema):
    count = fields.Integer(required=True)
    latest = fields.String(allow_none=True, required=True)
    latest_at = fields.DateTime(allow_none=True, required=True)


class SystemStatus(Schema):
    configured = fields.Boolean(required=True)
    mode = fields.String(
        allow_none=True, required=True, metadata={"description": "pull or local_only"}
    )
    receipt = fields.Nested(Receipt, allow_none=True, required=True)
    receipt_rejected = fields.Nested(Rejected, allow_none=True, required=True)
    ledger = fields.Nested(LedgerState, allow_none=True, required=True)
    corrections = fields.List(fields.Nested(PendingCorrection), required=True)
    startup = fields.Nested(Startup, allow_none=True, required=True)
    backups = fields.Nested(Backups, allow_none=True, required=True)
    alerts = fields.List(fields.String(), required=True)


@blp.route("/units/<int:unit_id>/corrections", methods=["POST"])
@blp.arguments(CorrectionInput)
@blp.response(201, Correction)
@requires("unit.evidence.import", load=_unit)
def request_correction(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Confirm a correction showing fewer than 5 eligible students on a section with saved
    evidence: all of its evidence, in every version, is removed once the correction is
    recorded (BR-R08; architecture §9.1). The response gives the correction's state."""
    return purge.request(
        engine(),
        protocol(),
        purge.Context(actor(), request_id()),
        unit_id,
        body["instrument_names"],
        body["confirmation"],
    )


@blp.route("/admin/system", methods=["GET"])
@blp.response(200, SystemStatus)
@requires("system.status.read")
def system_status() -> dict[str, Any]:
    """Backups, the purge ledger and corrections not yet recorded (UI design §10.8)."""
    with engine().connect() as conn:
        return status.system(conn, protocol())
