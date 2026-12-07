"""Mapping, the validation checklist and the section preview API (architecture §16; US-18 –
US-20; I-6).

Every operation resolves the reporting unit's position from the path and is decided before
the body is parsed, so a caller refused for another section learns nothing (AC-03.1).
Copying also requires that the caller may view the source section in full detail.
"""

from __future__ import annotations

from typing import Any

from flask import g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.access.policy import authorize
from argos.api.common import actor, engine, request_id
from argos.api.security import requires
from argos.errors import Forbidden
from argos.evidence import service as evidence
from argos.mapping import service as mapping
from argos.reporting import section as section_report
from argos.sections import service as sections

blp = Blueprint(
    "mapping",
    __name__,
    url_prefix="/api/v1",
    description="Component→CLO mappings, the validation checklist and the section preview",
)


def _unit(unit_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.unit_position(conn, unit_id)


def _ctx() -> evidence.Context:
    return evidence.Context(actor(), request_id())


# --- Schemas ----------------------------------------------------------------------------------


class Clo(Schema):
    clo_id = fields.Integer(required=True)
    code = fields.String(required=True)
    description = fields.String(required=True)


class MappedComponent(Schema):
    id = fields.Integer(required=True)
    key = fields.String(required=True)
    title = fields.String(required=True)
    level = fields.String(required=True, metadata={"description": "'total' or 'item'"})
    component_type = fields.String(required=True)
    max_score = fields.String(allow_none=True, required=True)
    clo_ids = fields.List(fields.Integer(), required=True)
    review_clo_ids = fields.List(
        fields.Integer(),
        required=True,
        metadata={
            "description": "CLOs whose mapping predates a change of the component's maximum"
            " or minimum and has not been reviewed since (architecture §9)"
        },
    )


class MappedInstrument(Schema):
    id = fields.Integer(required=True)
    key = fields.String(required=True)
    name = fields.String(required=True)
    evidence_type = fields.String(required=True)
    group_graded = fields.Boolean(required=True)
    selection_mode = fields.String(required=True, metadata={"description": "'total' or 'items'"})
    version_no = fields.Integer(required=True)
    components = fields.List(fields.Nested(MappedComponent), required=True)


class CloCoverage(Schema):
    clo_id = fields.Integer(required=True)
    mapped = fields.Boolean(required=True)


class UnitMappings(Schema):
    clos = fields.List(fields.Nested(Clo), required=True)
    other_clos = fields.List(
        fields.Nested(Clo),
        required=True,
        metadata={
            "description": "CLOs not active at the unit's term that still have an active"
            " mapping here: shown so it can be removed; they count in no result"
        },
    )
    instruments = fields.List(fields.Nested(MappedInstrument), required=True)
    coverage = fields.List(fields.Nested(CloCoverage), required=True)


class MappingInput(Schema):
    class Meta:
        unknown = "raise"

    component_id = fields.Integer(required=True, strict=True)
    clo_id = fields.Integer(required=True, strict=True)
    mapped = fields.Boolean(required=True, strict=True)


class MappingResult(Schema):
    changed = fields.Boolean(required=True)
    mapped = fields.Boolean(required=True)


class ModeInput(Schema):
    class Meta:
        unknown = "raise"

    selection_mode = fields.String(required=True, validate=validate.OneOf(mapping.MODES))
    confirm = fields.Boolean(
        required=True,
        strict=True,
        metadata={"description": "Must be true: the instrument's mappings are removed"},
    )


class ModeResult(Schema):
    changed = fields.Boolean(required=True)
    selection_mode = fields.String(required=True)
    removed = fields.Integer(required=True, metadata={"description": "Mappings removed"})


class CopySource(Schema):
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    mappings = fields.Integer(required=True)


class CopyInput(Schema):
    class Meta:
        unknown = "raise"

    source_unit_id = fields.Integer(required=True, strict=True)
    apply = fields.Boolean(
        required=True,
        strict=True,
        metadata={"description": "False: report what would happen; true: apply it"},
    )


class CopyAdd(Schema):
    component = fields.String(required=True)
    clo_code = fields.String(required=True)


class CopyInstrument(Schema):
    name = fields.String(required=True)
    matched = fields.Boolean(required=True)
    selection_mode = fields.String(required=True)
    mode_change = fields.Boolean(required=True)
    add = fields.List(fields.Nested(CopyAdd), required=True)
    already = fields.Integer(required=True)
    unmatched = fields.List(fields.String(), required=True)
    conflicts = fields.List(fields.String(), required=True)


class CopyResult(Schema):
    applied = fields.Boolean(required=True)
    source_mappings = fields.Integer(required=True)
    added = fields.Integer(required=True)
    instruments = fields.List(fields.Nested(CopyInstrument), required=True)


class ChecklistItem(Schema):
    code = fields.String(required=True)
    severity = fields.String(
        required=True, metadata={"description": "'blocking', 'warning' or 'information'"}
    )
    step = fields.String(required=True, metadata={"description": "The step that fixes it"})
    message = fields.String(required=True)


class CloStatistics(Schema):
    median = fields.String(required=True)
    q1 = fields.String(required=True)
    q3 = fields.String(required=True)
    sd = fields.String(required=True)
    minimum = fields.String(required=True)
    maximum = fields.String(required=True)


class PreviewTargets(Schema):
    mean_target = fields.String(required=True)
    mean_met = fields.Boolean(required=True)
    observation_threshold = fields.String(required=True)
    at_or_above_share = fields.String(required=True)
    percentage_target = fields.String(required=True)
    percentage_met = fields.Boolean(required=True)


class CategoryCount(Schema):
    label = fields.String(required=True)
    count = fields.Integer(required=True)
    share = fields.String(required=True)


class NormalizedCount(Schema):
    value = fields.String(required=True)
    count = fields.Integer(required=True)


class InstrumentContribution(Schema):
    instrument = fields.String(required=True)
    selection_mode = fields.String(allow_none=True, required=True)
    components = fields.Integer(required=True)
    n = fields.Integer(required=True)
    share = fields.String(allow_none=True, required=True)
    warning = fields.Boolean(required=True)
    group_graded = fields.Boolean(required=True)


class CloResult(Schema):
    clo_id = fields.Integer(required=True)
    code = fields.String(required=True)
    description = fields.String(required=True)
    status = fields.String(required=True)
    attainment = fields.String(
        allow_none=True, required=True, metadata={"description": "Exact rational, e.g. 177/45"}
    )
    attainment_display = fields.String(allow_none=True, required=True)
    n = fields.Integer(required=True, metadata={"description": "Observations, not students"})
    datasets = fields.Integer(required=True)
    low_n = fields.Boolean(required=True)
    statistics = fields.Nested(CloStatistics, allow_none=True, required=True)
    targets = fields.Nested(PreviewTargets, allow_none=True, required=True)
    categories = fields.List(fields.Nested(CategoryCount), required=True)
    distribution = fields.List(fields.Nested(NormalizedCount), required=True)
    contribution = fields.List(fields.Nested(InstrumentContribution), required=True)
    methodology_version = fields.String(required=True)


class SectionPreview(Schema):
    preliminary = fields.Boolean(required=True)
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    clos = fields.List(fields.Nested(CloResult), required=True)


# --- Routes -----------------------------------------------------------------------------------


@blp.route("/units/<int:unit_id>/mappings", methods=["GET"])
@blp.response(200, UnitMappings)
@requires("section.evidence.view", load=_unit)
def get_mappings(unit_id: int) -> dict[str, Any]:
    """Step 2: the course's CLOs in effect at the unit's term, and each instrument's mode,
    components and current mappings (UI design §6.5)."""
    with engine().connect() as conn:
        return mapping.unit_mappings(conn, unit_id)


@blp.route("/units/<int:unit_id>/mappings", methods=["PUT"])
@blp.arguments(MappingInput)
@blp.response(200, MappingResult)
@requires("unit.mapping.edit", load=_unit)
def put_mapping(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Map or unmap one component to one CLO. Refused when the instrument's selection mode
    does not allow the component, with the mode named (AC-18.1; BR-R03). Audited."""
    return mapping.set_mapping(
        engine(), _ctx(), unit_id, body["component_id"], body["clo_id"], body["mapped"]
    )


class ReviewInput(Schema):
    class Meta:
        unknown = "raise"

    component_id = fields.Integer(required=True, strict=True)
    clo_id = fields.Integer(required=True, strict=True)


@blp.route("/units/<int:unit_id>/mappings/review", methods=["POST"])
@blp.arguments(ReviewInput)
@blp.response(200, MappingResult)
@requires("unit.mapping.edit", load=_unit)
def review_mapping(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Keep one mapping after its component's maximum or minimum changed: recorded as a new
    version, which clears that mapping's review flag only (architecture §9). Audited."""
    return mapping.review_mapping(engine(), _ctx(), unit_id, body["component_id"], body["clo_id"])


@blp.route("/units/<int:unit_id>/instruments/<int:instrument_id>/mode", methods=["PUT"])
@blp.arguments(ModeInput)
@blp.response(200, ModeResult)
@requires("unit.mapping.edit", load=_unit)
def put_mode(body: dict[str, Any], unit_id: int, instrument_id: int) -> dict[str, Any]:
    """Change the instrument's selection mode (AC-18.2): `confirm` must be true, because the
    instrument's mappings are removed. A new instrument version; audited."""
    return mapping.set_mode(
        engine(), _ctx(), unit_id, instrument_id, body["selection_mode"], confirm=body["confirm"]
    )


@blp.route("/units/<int:unit_id>/mappings/sources", methods=["GET"])
@blp.response(200, CopySource(many=True))
@requires("unit.mapping.edit", load=_unit)
def get_copy_sources(unit_id: int) -> list[dict[str, Any]]:
    """The course's other sections and groups in the same term that the caller may view,
    with their number of mappings (US-19; AC-19.2: no cross-term reuse)."""
    out = []
    with engine().connect() as conn:
        for item in mapping.copy_sources(conn, unit_id):
            position = sections.unit_position(conn, item["unit_id"])
            if authorize(g.principal, "section.evidence.view", position):
                label = evidence.get_unit(conn, item["unit_id"])["label"]
                out.append({**item, "label": label})
    return out


@blp.route("/units/<int:unit_id>/mappings/copy", methods=["POST"])
@blp.arguments(CopyInput)
@blp.response(200, CopyResult)
@requires("unit.mapping.edit", load=_unit)
def copy_mappings(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Copy another section's mappings (AC-19.1): with `apply` false, report what would be
    added, what is unmatched and what conflicts with BR-R03; with `apply` true, apply it.
    Existing mappings are kept. Audited."""
    source = body["source_unit_id"]
    with engine().connect() as conn:
        position = sections.unit_position(conn, source)
        if position is None or not authorize(g.principal, "section.evidence.view", position):
            raise Forbidden("You do not have permission for this action.")
        if not body["apply"]:
            return {"applied": False, **mapping.preview_copy(conn, unit_id, source)}
    return {"applied": True, **mapping.copy(engine(), _ctx(), unit_id, source)}


@blp.route("/units/<int:unit_id>/checklist", methods=["GET"])
@blp.response(200, ChecklistItem(many=True))
@requires("section.evidence.view", load=_unit)
def get_checklist(unit_id: int) -> list[dict[str, Any]]:
    """The validation checklist (UI design §6.6). Only "no evidence" blocks submission."""
    with engine().connect() as conn:
        return mapping.checklist(conn, unit_id)


@blp.route("/units/<int:unit_id>/preview", methods=["GET"])
@blp.response(200, SectionPreview)
@requires("section.evidence.view", load=_unit)
def get_preview(unit_id: int) -> dict[str, Any]:
    """Preliminary section CLO results from the I-1 engine: attainment, N, distribution and
    contribution by instrument, labelled preliminary (AC-20.1)."""
    with engine().connect() as conn:
        return section_report.section_preview(conn, unit_id)
