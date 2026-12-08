"""Evidence API (architecture §8.2, §16; US-12 – US-17; I-5).

There is **no file-upload endpoint** (AC-13.11): files are read in the browser, and only
the anonymous evidence payload reaches the server. The payload schema refuses unknown
fields rather than ignoring them, so nothing can be smuggled in an extra field.

Request bodies of these endpoints are never logged (AC-13.7): the access log records the
route template, status and duration only (`api/logging.py`), and error bodies never echo
the request (`api/errors.py`).

Every operation resolves the reporting unit's position from the path and is decided before
the body is parsed, so a caller refused for another section learns nothing (AC-03.1).
"""

from __future__ import annotations

from typing import Any

from flask import g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.access.policy import authorize
from argos.api.common import actor, engine, protocol, request_id
from argos.api.errors import ApiError
from argos.api.sections import Person
from argos.api.security import requires
from argos.errors import Invalid
from argos.evidence import payload as pl
from argos.evidence import service as evidence
from argos.ops import purge
from argos.sections import service as sections

blp = Blueprint(
    "evidence", __name__, url_prefix="/api/v1", description="Instruments and anonymous evidence"
)


def _unit(unit_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.unit_position(conn, unit_id)


def _ctx() -> evidence.Context:
    return evidence.Context(actor(), request_id())


def _fp(included: bool, description: str = "") -> dict[str, Any]:
    """Field metadata: whether the field enters the fingerprint (architecture §9)."""
    text = ("Fingerprinted. " if included else "Not fingerprinted. ") + description
    return {"fingerprint": included, "description": text.strip()}


# --- The anonymous evidence payload (schema version 1) --------------------------------------

_SCORE = validate.Length(min=1, max=20)


class FrequencyInput(Schema):
    score = fields.String(
        required=True, validate=_SCORE, metadata=_fp(True, "A raw score, as an exact decimal")
    )
    count = fields.Integer(
        required=True,
        strict=True,
        validate=validate.Range(min=1, max=100_000),
        metadata=_fp(True, "How many observations had this score"),
    )


class ExclusionInput(Schema):
    reason = fields.String(
        required=True,
        validate=validate.OneOf(pl.EXCLUSION_REASONS),
        metadata=_fp(True, "BR-R02 reason"),
    )
    count = fields.Integer(
        required=True, strict=True, validate=validate.Range(min=1, max=100_000), metadata=_fp(True)
    )


class ComponentInput(Schema):
    key = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100),
        metadata=_fp(True, "The component's identity within its instrument"),
    )
    title = fields.String(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=200),
        metadata=_fp(False, "A label; it must not contain statistics or student information"),
    )
    level = fields.String(
        required=True, validate=validate.OneOf(tuple(pl.LEVEL_TYPES)), metadata=_fp(True)
    )
    component_type = fields.String(
        required=True,
        validate=validate.OneOf(("score", "question", "rubric_total", "rubric_criterion")),
        metadata=_fp(True),
    )
    max_score = fields.String(required=True, validate=_SCORE, metadata=_fp(True))
    min_score = fields.String(
        load_default="0", validate=_SCORE, metadata=_fp(True, "Above 0 only for rubrics")
    )
    frequencies = fields.List(
        fields.Nested(FrequencyInput),
        required=True,
        validate=validate.Length(max=5000),
        metadata=_fp(True, "A set: order carries no meaning (AC-13.3)"),
    )
    exclusions = fields.List(
        fields.Nested(ExclusionInput),
        load_default=list,
        validate=validate.Length(max=len(pl.EXCLUSION_REASONS)),
        metadata=_fp(True),
    )
    capped_count = fields.Integer(
        required=True, strict=True, validate=validate.Range(min=0), metadata=_fp(True)
    )
    floored_count = fields.Integer(
        required=True, strict=True, validate=validate.Range(min=0), metadata=_fp(True)
    )


class InstrumentInput(Schema):
    key = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100),
        metadata=_fp(True, "The instrument's identity in the unit (a user-confirmed key)"),
    )
    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=200),
        metadata=_fp(False, "A label; it must not contain statistics or student information"),
    )
    instrument_type = fields.String(
        required=True, validate=validate.OneOf(pl.INSTRUMENT_TYPES), metadata=_fp(False)
    )
    assessment_date = fields.Date(load_default=None, allow_none=True, metadata=_fp(False))
    evidence_type = fields.String(
        required=True, validate=validate.OneOf(pl.EVIDENCE_TYPES), metadata=_fp(True)
    )
    group_graded = fields.Boolean(load_default=False, metadata=_fp(True))
    on_change = fields.String(
        load_default=None,
        allow_none=True,
        validate=validate.OneOf(pl.ON_CHANGE),
        metadata=_fp(
            False,
            "For a changed instrument: replace the saved scores, or add a separate"
            " administration (AC-16.2)",
        ),
    )
    components = fields.List(
        fields.Nested(ComponentInput),
        required=True,
        validate=validate.Length(min=1, max=200),
        metadata=_fp(True),
    )


class EligibilityInput(Schema):
    basis = fields.String(
        required=True,
        validate=validate.OneOf(("declared",)),
        metadata=_fp(True, "Anonymous inputs are always declared (AC-14.2)"),
    )
    count = fields.Integer(
        required=True,
        allow_none=True,
        strict=True,
        validate=validate.Range(min=0, max=65_535),
        metadata=_fp(
            True,
            "Eligible students: enrolled at grading, excluding identified withdrawn students"
            " and the Test Student, totalled across a section group",
        ),
    )


class EvidencePayload(Schema):
    """The anonymous evidence payload (architecture §8.2). No identifier, row or row order."""

    schema_version = fields.Integer(
        required=True, strict=True, validate=validate.Equal(pl.SCHEMA_VERSION), metadata=_fp(True)
    )
    file_format = fields.String(
        required=True,
        validate=validate.OneOf(pl.FILE_FORMATS),
        metadata=_fp(False, "How the evidence was entered: the standardized CSV or by hand"),
    )
    eligibility = fields.Nested(EligibilityInput, required=True, metadata=_fp(True))
    instruments = fields.List(
        fields.Nested(InstrumentInput),
        required=True,
        validate=validate.Length(min=1, max=50),
        metadata=_fp(True),
    )


class WithheldInput(Schema):
    """A withheld notice: the instruments named in the import, and nothing else (AC-15.1)."""

    instrument_names = fields.List(
        fields.String(validate=validate.Length(min=1, max=200)),
        required=True,
        validate=validate.Length(min=1, max=50),
    )


# --- Responses ------------------------------------------------------------------------------


class UnitSchema(Schema):
    id = fields.Integer(required=True)
    unit_kind = fields.String(required=True)
    label = fields.String(required=True)
    course_id = fields.Integer(required=True)
    subject = fields.String(required=True)
    course_number = fields.String(required=True)
    course_title = fields.String(required=True)
    pending_assignment = fields.Boolean(required=True)
    term_id = fields.Integer(required=True)
    term_code = fields.String(required=True)
    term_name = fields.String(required=True)
    section_id = fields.Integer(allow_none=True, required=True)
    section_group_id = fields.Integer(allow_none=True, required=True)
    status = fields.String(required=True)
    instructors = fields.List(fields.Nested(Person), required=True)


class Correction(Schema):
    state = fields.String(
        allow_none=True,
        required=True,
        metadata={
            "description": "awaiting_local_write, awaiting_receipt or recorded (UI design §7.5);"
            " null when the section has no correction"
        },
    )
    requested_at = fields.DateTime(allow_none=True, required=True)
    recorded_at = fields.DateTime(allow_none=True, required=True)


class UnitDetail(UnitSchema):
    can_import = fields.Boolean(required=True)
    can_map = fields.Boolean(required=True)
    correction = fields.Nested(
        Correction,
        required=True,
        metadata={"description": "A correction removing the section's evidence (BR-R08)"},
    )


class MyUnit(UnitSchema):
    instruments = fields.Integer(required=True)


class ValueCount(Schema):
    value = fields.String(required=True, metadata={"description": "Normalized 0 – 5, 2 places"})
    count = fields.Integer(required=True)


class ScoreCount(Schema):
    score = fields.String(required=True)
    count = fields.Integer(required=True)


class ReasonCount(Schema):
    reason = fields.String(required=True)
    count = fields.Integer(required=True)


class DatasetSchema(Schema):
    dataset_id = fields.Integer(required=True)
    administration_no = fields.Integer(required=True)
    version_no = fields.Integer(required=True)
    max_score = fields.String(required=True)
    min_score = fields.String(required=True)
    n = fields.Integer(required=True, metadata={"description": "Valid observations"})
    capped_count = fields.Integer(required=True)
    floored_count = fields.Integer(required=True)
    exclusions = fields.List(fields.Nested(ReasonCount), required=True)
    frequencies = fields.List(fields.Nested(ScoreCount), required=True)
    distribution = fields.List(fields.Nested(ValueCount), required=True)
    rules_version = fields.String(required=True)
    saved_at = fields.DateTime(required=True)
    file_format = fields.String(required=True)
    classification = fields.String(required=True)


class ComponentSchema(Schema):
    id = fields.Integer(required=True)
    key = fields.String(required=True)
    title = fields.String(required=True)
    level = fields.String(required=True)
    component_type = fields.String(required=True)
    datasets = fields.List(fields.Nested(DatasetSchema), required=True)


class InstrumentSchema(Schema):
    id = fields.Integer(required=True)
    key = fields.String(required=True)
    source = fields.String(required=True)
    version_no = fields.Integer(required=True)
    name = fields.String(required=True)
    instrument_type = fields.String(required=True)
    assessment_date = fields.Date(allow_none=True, required=True)
    evidence_type = fields.String(required=True)
    selection_mode = fields.String(required=True)
    group_graded = fields.Boolean(required=True)
    max_score = fields.String(allow_none=True, required=True)
    components = fields.List(fields.Nested(ComponentSchema), required=True)


class DeclarationSchema(Schema):
    version_no = fields.Integer(required=True)
    basis = fields.String(required=True)
    eligible_count = fields.Integer(required=True)
    declared_at = fields.DateTime(required=True)
    declared_by = fields.String(required=True)


class WithheldSchema(Schema):
    id = fields.Integer(required=True)
    reason = fields.String(required=True)
    instrument_names = fields.List(fields.String(), required=True)
    recorded_at = fields.DateTime(required=True)
    recorded_by = fields.String(required=True)


class UnitEvidence(Schema):
    instruments = fields.List(fields.Nested(InstrumentSchema), required=True)
    declaration = fields.Nested(DeclarationSchema, allow_none=True, required=True)
    withheld = fields.List(fields.Nested(WithheldSchema), required=True)


class VersionSchema(Schema):
    version_no = fields.Integer(required=True)
    n = fields.Integer(required=True)
    max_score = fields.String(required=True)
    min_score = fields.String(required=True)
    rules_version = fields.String(required=True)
    saved_at = fields.DateTime(required=True)
    file_format = fields.String(required=True)
    classification = fields.String(required=True)
    saved_by = fields.String(required=True)


class PreviewComponent(Schema):
    key = fields.String(required=True)
    title = fields.String(required=True)
    n = fields.Integer(required=True)
    exclusions = fields.List(fields.Nested(ReasonCount), required=True)
    capped_count = fields.Integer(required=True)
    floored_count = fields.Integer(required=True)
    distribution = fields.List(fields.Nested(ValueCount), required=True)


class PreviewInstrument(Schema):
    key = fields.String(required=True)
    name = fields.String(required=True)
    classification = fields.String(required=True)
    groups = fields.List(fields.String(), required=True)
    added = fields.List(fields.String(), required=True)
    removed = fields.List(fields.String(), required=True)
    reclassified = fields.List(fields.String(), required=True)
    rescaled = fields.List(fields.String(), required=True)
    rescored = fields.List(fields.String(), required=True)
    instrument_changed = fields.Boolean(required=True)
    needs_choice = fields.Boolean(required=True)
    components = fields.List(fields.Nested(PreviewComponent), required=True)


class PreviewSchema(Schema):
    eligible_count = fields.Integer(required=True)
    instruments = fields.List(fields.Nested(PreviewInstrument), required=True)


class CommitInstrument(Schema):
    key = fields.String(required=True)
    name = fields.String(required=True)
    instrument_id = fields.Integer(allow_none=True, required=True)
    classification = fields.String(required=True)
    outcome = fields.String(required=True, metadata={"description": "saved or unchanged"})
    administration_no = fields.Integer(allow_none=True, required=True)


class CommitSchema(Schema):
    revision_no = fields.Integer(required=True)
    instruments = fields.List(fields.Nested(CommitInstrument), required=True)


class WithheldCreated(Schema):
    id = fields.Integer(required=True)


# --- Views ----------------------------------------------------------------------------------


def _payload(body: dict[str, Any]) -> pl.Payload:
    try:
        return pl.build(body)
    except pl.WithheldRequired as err:
        raise ApiError(422, str(err), code="withheld_required") from None
    except pl.PayloadError as err:
        raise Invalid(str(err)) from None


@blp.route("/assessments", methods=["GET"])
@blp.response(200, MyUnit(many=True))
@requires("assessment.list")
def my_assessments() -> list[dict[str, Any]]:
    """The sections and section groups the caller teaches (UI design §4.3, S-03)."""
    with engine().connect() as conn:
        return evidence.my_units(conn, g.principal.user_id)


@blp.route("/units/<int:unit_id>", methods=["GET"])
@blp.response(200, UnitDetail)
@requires("section.evidence.view", load=_unit)
def get_unit(unit_id: int) -> dict[str, Any]:
    """A reporting unit for its workspace: full-detail viewers only (BR-R09; AC-03.1)."""
    with engine().connect() as conn:
        unit = evidence.get_unit(conn, unit_id)
        position = sections.unit_position(conn, unit_id)
        correction = purge.correction(conn, protocol(), unit_id)
    return {
        **unit,
        "can_import": bool(authorize(g.principal, "unit.evidence.import", position)),
        "can_map": bool(authorize(g.principal, "unit.mapping.edit", position)),
        "correction": correction,
    }


@blp.route("/units/<int:unit_id>/evidence", methods=["GET"])
@blp.response(200, UnitEvidence)
@requires("section.evidence.view", load=_unit)
def get_evidence(unit_id: int) -> dict[str, Any]:
    """The unit's saved instruments, components and current evidence versions, its latest
    eligibility declaration and its withheld records (US-12, AC-17.5)."""
    with engine().connect() as conn:
        return evidence.unit_evidence(conn, unit_id)


@blp.route("/units/<int:unit_id>/datasets/<int:dataset_id>/versions", methods=["GET"])
@blp.response(200, VersionSchema(many=True))
@requires("section.evidence.view", load=_unit)
def get_versions(unit_id: int, dataset_id: int) -> list[dict[str, Any]]:
    """Every version of one dataset (AC-16.2: what replaced what)."""
    with engine().connect() as conn:
        return evidence.dataset_versions(conn, unit_id, dataset_id)


@blp.route("/units/<int:unit_id>/evidence/preview", methods=["POST"])
@blp.arguments(EvidencePayload)
@blp.response(200, PreviewSchema)
@requires("unit.evidence.import", load=_unit)
def preview_evidence(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Normalized distributions, N and exclusions for each component, and what would change.
    Nothing is stored (architecture §8.2). Refused without a declaration of at least 5
    eligible students, not below the largest component N (AC-14.7)."""
    payload = _payload(body)
    with engine().connect() as conn:
        return evidence.preview(conn, unit_id, payload)


@blp.route("/units/<int:unit_id>/evidence", methods=["POST"])
@blp.arguments(EvidencePayload)
@blp.response(200, CommitSchema)
@requires("unit.evidence.import", load=_unit)
def commit_evidence(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Save the payload: an exact duplicate adds nothing (AC-16.1); a changed instrument
    needs `on_change` (AC-16.2). Audited, with identifiers only."""
    payload = _payload(body)
    return evidence.commit(engine(), _ctx(), unit_id, payload)


@blp.route("/units/<int:unit_id>/withheld", methods=["POST"])
@blp.arguments(WithheldInput)
@blp.response(201, WithheldCreated)
@requires("unit.evidence.import", load=_unit)
def withhold_evidence(body: dict[str, Any], unit_id: int) -> dict[str, int]:
    """Record withheld evidence (fewer than 5 eligible students, or no declaration): the
    instruments named, the user and the date, and no count or score (AC-15.1)."""
    return {"id": evidence.withhold(engine(), _ctx(), unit_id, body["instrument_names"])}
