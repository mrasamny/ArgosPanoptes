"""Curriculum API (architecture §16: /courses, /courses/{id}/curriculum, /courses/{id}/clos,
/programs/{id}/plos, /programs/{id}/clo-mappings, /programs/{id}/outcome-mappings; US-06 –
US-10, AC-11.8, AC-11.9).

Program-scoped operations resolve the program's position from the path; course and CLO
operations resolve the course's. The decision is made before the body is parsed
(`argos.api.security`), and a missing resource is refused like a forbidden one.
"""

from __future__ import annotations

from typing import Any

from flask import g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate
from sqlalchemy import text

from argos.access import positions
from argos.access.policy import authorize
from argos.api.common import IF_MATCH_PARAM, actor, engine, if_match, request_id
from argos.api.security import requires
from argos.curriculum import courses, mappings, outcomes
from argos.curriculum.common import Context
from argos.errors import Invalid, NotFound
from argos.settings import service as settings

blp = Blueprint("curriculum", __name__, url_prefix="/api/v1", description="Curriculum")


# --- Loaders (scope resolved at access time, AC-03.5) --------------------------------------


def _program(program_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.program(conn, program_id)


def _course(course_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.course(conn, course_id)


def _clo_course(clo_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.clo_course(conn, clo_id)


def _plo_program(plo_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.plo_program(conn, plo_id)


def _ctx() -> Context:
    return Context(actor(), request_id())


def _may(action: str, resource: Any) -> bool:
    return bool(authorize(g.principal, action, resource))


# --- Schemas ------------------------------------------------------------------------------


class TermArgs(Schema):
    term = fields.Integer(required=True, metadata={"description": "Term or session id"})


class Created(Schema):
    id = fields.Integer(required=True)


class Revision(Schema):
    revision_no = fields.Integer(required=True)


class ProgramSummary(Schema):
    id = fields.Integer(required=True)
    code = fields.String(required=True)
    name = fields.String(required=True)
    owning_unit_name = fields.String(required=True)
    can_manage = fields.Boolean(required=True)


class ProgramRef(Schema):
    id = fields.Integer(required=True)
    code = fields.String(required=True)


class CourseItem(Schema):
    id = fields.Integer(required=True)
    subject = fields.String(required=True)
    number = fields.String(required=True)
    title = fields.String(required=True)
    credits = fields.String(required=True, metadata={"description": "Exact decimal"})
    owning_unit_id = fields.Integer(required=True)
    owning_unit_name = fields.String(required=True)
    status = fields.String(required=True)
    responsible_program_id = fields.Integer(allow_none=True, required=True)
    responsible_program_code = fields.String(allow_none=True, required=True)
    programs = fields.List(fields.Nested(ProgramRef), required=True)
    version = fields.Integer(required=True)


class InclusionVersion(Schema):
    version_no = fields.Integer(required=True)
    effective_from_term_id = fields.Integer(required=True)
    effective_from_code = fields.String(required=True)
    active = fields.Boolean(required=True)
    requirement = fields.String(required=True)
    revision_no = fields.Integer(required=True)


class InclusionSchema(Schema):
    program_id = fields.Integer(required=True)
    program_code = fields.String(required=True)
    program_name = fields.String(required=True)
    active = fields.Boolean(required=True)
    requirement = fields.String(allow_none=True, required=True)
    versions = fields.List(fields.Nested(InclusionVersion), required=True)


class CourseDetail(Schema):
    id = fields.Integer(required=True)
    subject = fields.String(required=True)
    number = fields.String(required=True)
    title = fields.String(required=True)
    credits = fields.String(required=True, metadata={"description": "Exact decimal"})
    owning_unit_id = fields.Integer(required=True)
    owning_unit_name = fields.String(required=True)
    first_effective_term_id = fields.Integer(required=True)
    first_term_code = fields.String(required=True)
    status = fields.String(required=True)
    responsible_program_id = fields.Integer(allow_none=True, required=True)
    version = fields.Integer(required=True)
    inclusions = fields.List(fields.Nested(InclusionSchema), required=True)
    can_manage = fields.Boolean(required=True, metadata={"description": "May edit attributes"})
    can_manage_clos = fields.Boolean(
        required=True, metadata={"description": "Owning-unit Director or Administrator (AC-08.1)"}
    )
    can_assign_responsible = fields.Boolean(required=True)
    manageable_program_ids = fields.List(
        fields.Integer(),
        required=True,
        metadata={"description": "Programs whose inclusion the user may change"},
    )


class InclusionInput(Schema):
    program_id = fields.Integer(required=True)
    effective_from_term_id = fields.Integer(required=True)
    requirement = fields.String(required=True, validate=validate.OneOf(courses.REQUIREMENTS))


class CourseCreate(Schema):
    subject = fields.String(required=True, validate=validate.Length(min=1, max=10))
    number = fields.String(required=True, validate=validate.Length(min=1, max=10))
    title = fields.String(required=True, validate=validate.Length(min=1, max=200))
    credits = fields.String(required=True, validate=validate.Length(min=1, max=8))
    owning_unit_id = fields.Integer(required=True)
    first_effective_term_id = fields.Integer(required=True)
    status = fields.String(load_default="active", validate=validate.OneOf(courses.STATUSES))
    inclusions = fields.List(fields.Nested(InclusionInput), load_default=list)
    responsible_program_id = fields.Integer(load_default=None, allow_none=True)


class CourseUpdate(Schema):
    subject = fields.String(validate=validate.Length(min=1, max=10))
    number = fields.String(validate=validate.Length(min=1, max=10))
    title = fields.String(validate=validate.Length(min=1, max=200))
    credits = fields.String(validate=validate.Length(min=1, max=8))
    status = fields.String(validate=validate.OneOf(courses.STATUSES))


class ResponsibleInput(Schema):
    program_id = fields.Integer(required=True, allow_none=True)


class InclusionChange(Schema):
    active = fields.Boolean(required=True)
    requirement = fields.String(required=True, validate=validate.OneOf(courses.REQUIREMENTS))
    effective_from_term_id = fields.Integer(required=True)


class ImportCurriculum(Schema):
    program = fields.String(required=True, validate=validate.Length(max=20))
    term = fields.String(required=True, validate=validate.Length(max=20))
    requirement = fields.String(required=True, validate=validate.Length(max=20))


class ImportRow(Schema):
    subject = fields.String(load_default="", validate=validate.Length(max=40))
    number = fields.String(load_default="", validate=validate.Length(max=40))
    title = fields.String(load_default="", validate=validate.Length(max=400))
    credits = fields.String(load_default="", validate=validate.Length(max=20))
    owning_unit = fields.String(load_default="", validate=validate.Length(max=40))
    first_term = fields.String(load_default="", validate=validate.Length(max=40))
    status = fields.String(load_default="active", validate=validate.Length(max=20))
    curricula = fields.List(
        fields.Nested(ImportCurriculum), load_default=list, validate=validate.Length(max=20)
    )
    responsible_program = fields.String(load_default="", validate=validate.Length(max=40))


class ImportInput(Schema):
    rows = fields.List(
        fields.Nested(ImportRow), required=True, validate=validate.Length(min=1, max=1000)
    )


class ImportRowResult(Schema):
    row = fields.Integer(required=True)
    created = fields.Boolean(required=True)
    course_id = fields.Integer(allow_none=True, required=True)
    reason = fields.String(allow_none=True, required=True)


class ImportResult(Schema):
    created = fields.Integer(required=True)
    rejected = fields.Integer(required=True)
    results = fields.List(fields.Nested(ImportRowResult), required=True)


class OutcomeVersion(Schema):
    id = fields.Integer(required=True)
    version_no = fields.Integer(required=True)
    effective_from_term_id = fields.Integer(required=True)
    effective_from_code = fields.String(required=True)
    revision_no = fields.Integer(required=True)
    change_class = fields.String(required=True)
    comparable_to_previous = fields.Boolean(allow_none=True, required=True)
    status = fields.String(required=True)
    code = fields.String(required=True)
    title = fields.String()
    description = fields.String(required=True)


class OutcomeItem(Schema):
    id = fields.Integer(required=True)
    replaces_id = fields.Integer(allow_none=True, required=True)
    adopted_outcome_id = fields.Integer(allow_none=True)
    in_effect = fields.Nested(OutcomeVersion, allow_none=True, required=True)
    versions = fields.List(fields.Nested(OutcomeVersion), required=True)


class CloCreate(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    description = fields.String(required=True, validate=validate.Length(min=1, max=5000))
    effective_from_term_id = fields.Integer(required=True)


class PloCreate(CloCreate):
    title = fields.String(required=True, validate=validate.Length(min=1, max=200))


class OutcomeChange(Schema):
    change_class = fields.String(required=True, validate=validate.OneOf(outcomes.CHANGE_CLASSES))
    version_id = fields.Integer(metadata={"description": "Correction: the version to correct"})
    effective_from_term_id = fields.Integer(
        metadata={"description": "Revision, replacement, discontinuation"}
    )
    code = fields.String(validate=validate.Length(min=1, max=20))
    title = fields.String(validate=validate.Length(min=1, max=200))
    description = fields.String(validate=validate.Length(min=1, max=5000))
    comparable_to_previous = fields.Boolean(metadata={"description": "Revision (D-032)"})
    justification = fields.String(validate=validate.Length(max=2000))


class ChangeResult(Schema):
    version_no = fields.Integer()
    replacement_id = fields.Integer()
    flagged_mapping_ids = fields.List(fields.Integer(), required=True)


class AdoptInput(Schema):
    outcome_ids = fields.List(
        fields.Integer(), required=True, validate=validate.Length(min=1, max=100)
    )
    effective_from_term_id = fields.Integer(required=True)


class Adopted(Schema):
    plo_ids = fields.List(fields.Integer(), required=True)


class TargetValue(Schema):
    value = fields.String(required=True, metadata={"description": "Exact decimal"})
    source = fields.String(
        required=True, metadata={"description": "institution, program, plo or clo"}
    )


class Targets(Schema):
    mean_target = fields.Nested(TargetValue, required=True)
    observation_threshold = fields.Nested(TargetValue, required=True)
    percentage_target = fields.Nested(TargetValue, required=True)


class TargetHistory(Schema):
    setting_key = fields.String(required=True)
    scope_id = fields.Integer(required=True)
    version_no = fields.Integer(required=True)
    effective_from_term_id = fields.Integer(required=True)
    effective_from_code = fields.String(required=True)
    revision_no = fields.Integer(required=True)
    value = fields.String(
        allow_none=True, required=True, metadata={"description": "Exact decimal; null clears"}
    )


class PloTargets(Schema):
    plo_id = fields.Integer(required=True)
    targets = fields.Nested(Targets, required=True)


class ProgramTargets(Schema):
    program = fields.Nested(Targets, required=True)
    plos = fields.List(fields.Nested(PloTargets), required=True)
    history = fields.List(fields.Nested(TargetHistory), required=True)


class CloTargets(Schema):
    targets = fields.Nested(Targets, required=True)
    history = fields.List(fields.Nested(TargetHistory), required=True)


class TargetChange(Schema):
    key = fields.String(required=True, validate=validate.OneOf(settings.TARGETS))
    value = fields.String(
        required=True, allow_none=True, metadata={"description": "Empty or null clears it"}
    )
    effective_from_term_id = fields.Integer(required=True)


class ProgramTargetChange(TargetChange):
    plo_id = fields.Integer(load_default=None, allow_none=True)


class Category(Schema):
    label = fields.String(required=True, validate=validate.Length(min=1, max=40))
    lower_bound = fields.String(
        required=True,
        validate=validate.Length(min=1, max=12),
        metadata={"description": "Exact decimal"},
    )


class CategorySetSchema(Schema):
    version_no = fields.Integer(
        allow_none=True, required=True, metadata={"description": "Null: the initial MR-44 set"}
    )
    effective_from_code = fields.String(allow_none=True, required=True)
    categories = fields.List(fields.Nested(Category), required=True)


class CategoryChange(Schema):
    effective_from_term_id = fields.Integer(required=True)
    categories = fields.List(
        fields.Nested(Category), required=True, validate=validate.Length(min=2, max=10)
    )


class MapCourse(Schema):
    id = fields.Integer(required=True)
    subject = fields.String(required=True)
    number = fields.String(required=True)
    title = fields.String(required=True)
    owning_unit_id = fields.Integer(required=True)
    owning_unit_name = fields.String(required=True)
    requirement = fields.String(required=True)
    shared = fields.Boolean(required=True)


class MapClo(Schema):
    id = fields.Integer(required=True)
    course_id = fields.Integer(required=True)
    version_id = fields.Integer(required=True)
    code = fields.String(required=True)
    description = fields.String(required=True)


class MapPlo(Schema):
    id = fields.Integer(required=True)
    version_id = fields.Integer(required=True)
    code = fields.String(required=True)
    title = fields.String(required=True)


class MapMapping(Schema):
    id = fields.Integer(required=True)
    clo_id = fields.Integer(required=True)
    plo_id = fields.Integer(required=True)
    confirmation = fields.String(required=True)


class MapOutcomeLink(Schema):
    plo_id = fields.Integer(required=True)
    outcome_id = fields.Integer(required=True)
    outcome_code = fields.String(required=True)
    framework_name = fields.String(required=True)
    framework_version = fields.String(required=True)


class SeveralPaths(Schema):
    plo_id = fields.Integer(required=True)
    clo_ids = fields.List(fields.Integer(), required=True)
    course_count = fields.Integer(required=True)


class Gaps(Schema):
    unmapped_plos = fields.List(fields.Integer(), required=True)
    unmapped_clos = fields.List(fields.Integer(), required=True)
    plos_without_contributing_courses = fields.List(fields.Integer(), required=True)
    plos_with_several_paths = fields.List(fields.Nested(SeveralPaths), required=True)


class CurriculumMap(Schema):
    courses = fields.List(fields.Nested(MapCourse), required=True)
    clos = fields.List(fields.Nested(MapClo), required=True)
    plos = fields.List(fields.Nested(MapPlo), required=True)
    mappings = fields.List(fields.Nested(MapMapping), required=True)
    outcome_mappings = fields.List(fields.Nested(MapOutcomeLink), required=True)
    gaps = fields.Nested(Gaps, required=True)


class CloMappingChange(Schema):
    clo_id = fields.Integer(required=True)
    plo_id = fields.Integer(required=True)
    active = fields.Boolean(required=True)
    effective_from_term_id = fields.Integer(required=True)


class OutcomeMappingChange(Schema):
    plo_id = fields.Integer(required=True)
    outcome_id = fields.Integer(required=True)
    active = fields.Boolean(required=True)
    effective_from_term_id = fields.Integer(required=True)


class CloText(Schema):
    code = fields.String(required=True)
    description = fields.String(required=True)


class Confirmation(Schema):
    mapping_id = fields.Integer(required=True)
    clo_id = fields.Integer(required=True)
    plo_id = fields.Integer(required=True)
    plo_code = fields.String(required=True)
    course = fields.String(required=True)
    owning_unit_name = fields.String(required=True)
    effective_from_term_id = fields.Integer(required=True)
    effective_from_code = fields.String(required=True)
    previous = fields.Nested(CloText, allow_none=True, required=True)
    revised = fields.Nested(CloText, allow_none=True, required=True)


class ConfirmationDecision(Schema):
    confirm = fields.Boolean(
        required=True, metadata={"description": "True confirms; false ends the mapping"}
    )


class ExpectedArgs(Schema):
    term = fields.Integer(load_default=None)
    period = fields.Integer(load_default=None)


class ExpectedSchema(Schema):
    clo_ids = fields.List(fields.Integer(), required=True)


class ExpectedInput(Schema):
    term_id = fields.Integer(load_default=None, allow_none=True)
    period_id = fields.Integer(load_default=None, allow_none=True)
    clo_ids = fields.List(fields.Integer(), required=True, validate=validate.Length(max=1000))


class ExpectedChange(Schema):
    added = fields.List(fields.Integer(), required=True)
    removed = fields.List(fields.Integer(), required=True)


# --- Programs in the curriculum area -------------------------------------------------------


@blp.route("/curriculum/programs", methods=["GET"])
@blp.response(200, ProgramSummary(many=True))
@requires("curriculum.read")
def curriculum_programs() -> list[dict[str, Any]]:
    """The programs whose curriculum the user may read, and whether they may manage it."""
    out = []
    with engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT p.id, p.code, p.name, o.name AS owning_unit_name FROM program p"
                " JOIN org_unit o ON o.id = p.owning_unit_id ORDER BY p.code"
            )
        ).all()
        for r in rows:
            position = positions.program(conn, int(r.id))
            if _may("program.curriculum.read", position):
                out.append(
                    {**dict(r._mapping), "can_manage": _may("program.curriculum.manage", position)}
                )
    return out


# --- Courses ------------------------------------------------------------------------------


@blp.route("/courses", methods=["GET"])
@blp.response(200, CourseItem(many=True))
@requires("curriculum.read")
def list_courses() -> list[dict[str, Any]]:
    """Every course, its current curriculum programs and responsible program (UI §9.4)."""
    with engine().connect() as conn:
        return courses.list_courses(conn)


@blp.route("/courses", methods=["POST"])
@blp.arguments(CourseCreate)
@blp.response(201, Created)
@requires("course.create")
def create_course(body: dict[str, Any]) -> dict[str, int]:
    """A course with its curriculum inclusions and, for an Administrator, a responsible
    program, created together (AC-06.1). A Director includes it only in programs they
    manage and cannot assign a responsible program (AC-11.8)."""
    inclusions = [courses.Inclusion(**i) for i in body.pop("inclusions")]
    responsible = body.pop("responsible_program_id")
    course_id = courses.create_course(
        engine(),
        _ctx(),
        body,
        inclusions,
        responsible,
        is_administrator=g.principal.is_administrator,
        may_manage_program=_may_manage_program,
    )
    return {"id": course_id}


def _may_manage_program(program_id: int) -> bool:
    with engine().connect() as conn:
        position = positions.program(conn, program_id)
    return position is not None and _may("program.curriculum.manage", position)


@blp.route("/courses/import", methods=["POST"])
@blp.arguments(ImportInput)
@blp.response(200, ImportResult)
@requires("course.create")
def import_courses(body: dict[str, Any]) -> dict[str, Any]:
    """Bulk course import (AC-11.8, AC-11.9). The file is parsed in the browser
    (architecture §8.2); each row is applied atomically and reported with its reason."""
    results = courses.import_courses(
        engine(),
        _ctx(),
        body["rows"],
        is_administrator=g.principal.is_administrator,
        may_manage_program=_may_manage_program,
    )
    created = sum(1 for r in results if r.created)
    return {
        "created": created,
        "rejected": len(results) - created,
        "results": [r.__dict__ for r in results],
    }


def _course_detail(course_id: int) -> dict[str, Any]:
    with engine().connect() as conn:
        detail = courses.get_course(conn, course_id)
        position = positions.course(conn, course_id)
        manageable = [
            i["program_id"]
            for i in detail["inclusions"]
            if _may("program.curriculum.manage", positions.program(conn, i["program_id"]))
        ]
    return {
        **detail,
        "can_manage": _may("course.manage", position),
        "can_manage_clos": _may("clo.manage", position),
        "can_assign_responsible": _may("course.assign_responsible", position),
        "manageable_program_ids": manageable,
    }


@blp.route("/courses/<int:course_id>", methods=["GET"])
@blp.response(200, CourseDetail)
@requires("curriculum.read")
def get_course(course_id: int) -> dict[str, Any]:
    return _course_detail(course_id)


@blp.route("/courses/<int:course_id>", methods=["PATCH"])
@blp.arguments(CourseUpdate)
@blp.response(200, CourseDetail)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("course.manage", load=_course)
def update_course(body: dict[str, Any], course_id: int) -> dict[str, Any]:
    """CRS-001 attributes, edited in place and audited (AC-06.4)."""
    with engine().begin() as conn:
        courses.update_course(conn, _ctx(), course_id, if_match(), body)
    return _course_detail(course_id)


@blp.route("/courses/<int:course_id>/responsible-program", methods=["PUT"])
@blp.arguments(ResponsibleInput)
@blp.response(200, CourseDetail)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("course.assign_responsible", load=_course)
def set_responsible(body: dict[str, Any], course_id: int) -> dict[str, Any]:
    """Set or clear (null) the responsible program; Administrators only (AC-06.1)."""
    with engine().begin() as conn:
        courses.set_responsible_program(conn, _ctx(), course_id, if_match(), body["program_id"])
    return _course_detail(course_id)


@blp.route("/courses/<int:course_id>/curriculum/<int:program_id>", methods=["POST"])
@blp.arguments(InclusionChange)
@blp.response(201, Revision)
@requires("program.curriculum.manage", load=_program)
def change_inclusion(body: dict[str, Any], course_id: int, program_id: int) -> dict[str, int]:
    """Include, change (required or elective) or end the course's inclusion in the
    program's curriculum from a term (AC-06.1, AC-06.2, AC-06.6)."""
    revision = courses.set_inclusion(
        engine(), _ctx(), course_id=course_id, program_id=program_id, **body
    )
    return {"revision_no": revision}


# --- CLOs ---------------------------------------------------------------------------------


@blp.route("/courses/<int:course_id>/clos", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, OutcomeItem(many=True))
@requires("curriculum.read")
def list_clos(args: dict[str, Any], course_id: int) -> list[dict[str, Any]]:
    """The course's CLOs with the version in effect at the term and their history."""
    with engine().connect() as conn:
        if (
            conn.execute(text("SELECT id FROM course WHERE id = :c"), {"c": course_id}).first()
            is None
        ):
            raise NotFound("The course does not exist.")
        return outcomes.outcomes_at(conn, "clo", course_id, args["term"])


@blp.route("/courses/<int:course_id>/clos", methods=["POST"])
@blp.arguments(CloCreate)
@blp.response(201, Created)
@requires("clo.manage", load=_course)
def create_clo(body: dict[str, Any], course_id: int) -> dict[str, int]:
    term = body.pop("effective_from_term_id")
    return {"id": outcomes.create_clo(engine(), _ctx(), course_id, body, term)}


@blp.route("/clos/<int:clo_id>/changes", methods=["POST"])
@blp.arguments(OutcomeChange)
@blp.response(201, ChangeResult)
@requires("clo.manage", load=_clo_course)
def change_clo(body: dict[str, Any], clo_id: int) -> dict[str, Any]:
    """The change dialog (AC-07.2): correction, revision, replacement or discontinuation.
    A revision flags every program's mappings except the responsible program's "needs
    confirmation" (AC-08.2, D-121)."""
    return outcomes.change(engine(), _ctx(), "clo", clo_id, body)


@blp.route("/clos/<int:clo_id>/targets", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, CloTargets)
@requires("curriculum.read")
def clo_targets(args: dict[str, Any], clo_id: int) -> dict[str, Any]:
    """A CLO's targets in effect: its own, else the institution's (AC-08.3)."""
    with engine().connect() as conn:
        if conn.execute(text("SELECT id FROM clo WHERE id = :c"), {"c": clo_id}).first() is None:
            raise NotFound("The CLO does not exist.")
        resolved = settings.resolve_targets(conn, args["term"], clo_id=clo_id)
        return {
            "targets": _targets(resolved),
            "history": settings.scoped_versions(conn, "clo", [clo_id]),
        }


@blp.route("/clos/<int:clo_id>/targets", methods=["POST"])
@blp.arguments(TargetChange)
@blp.response(201, Revision)
@requires("clo.manage", load=_clo_course)
def change_clo_target(body: dict[str, Any], clo_id: int) -> dict[str, int]:
    revision = settings.change_target(
        engine(),
        actor=actor(),
        request_id=request_id(),
        scope="clo",
        scope_id=clo_id,
        key=body["key"],
        value=body["value"],
        effective_from_term_id=body["effective_from_term_id"],
    )
    return {"revision_no": revision}


# --- PLOs ---------------------------------------------------------------------------------


@blp.route("/programs/<int:program_id>/plos", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, OutcomeItem(many=True))
@requires("program.curriculum.read", load=_program)
def list_plos(args: dict[str, Any], program_id: int) -> list[dict[str, Any]]:
    with engine().connect() as conn:
        return outcomes.outcomes_at(conn, "plo", program_id, args["term"])


@blp.route("/programs/<int:program_id>/plos", methods=["POST"])
@blp.arguments(PloCreate)
@blp.response(201, Created)
@requires("program.curriculum.manage", load=_program)
def create_plo(body: dict[str, Any], program_id: int) -> dict[str, int]:
    """AC-07.4: a PLO with a code, title, description and effective term."""
    term = body.pop("effective_from_term_id")
    return {"id": outcomes.create_plo(engine(), _ctx(), program_id, body, term)}


@blp.route("/programs/<int:program_id>/plos/adopt", methods=["POST"])
@blp.arguments(AdoptInput)
@blp.response(201, Adopted)
@requires("program.curriculum.manage", load=_program)
def adopt(body: dict[str, Any], program_id: int) -> dict[str, Any]:
    """AC-09.2: one PLO per framework outcome, from the framework text, with a 1:1
    mapping."""
    return {
        "plo_ids": outcomes.adopt(
            engine(), _ctx(), program_id, body["outcome_ids"], body["effective_from_term_id"]
        )
    }


@blp.route("/plos/<int:plo_id>/changes", methods=["POST"])
@blp.arguments(OutcomeChange)
@blp.response(201, ChangeResult)
@requires("program.curriculum.manage", load=_plo_program)
def change_plo(body: dict[str, Any], plo_id: int) -> dict[str, Any]:
    """The change dialog (AC-07.2): correction, revision, replacement or discontinuation."""
    return outcomes.change(engine(), _ctx(), "plo", plo_id, body)


# --- Targets and performance categories ----------------------------------------------------


def _targets(resolved: dict[str, settings.ResolvedTarget]) -> dict[str, Any]:
    return {k: {"value": v.value, "source": v.source} for k, v in resolved.items()}


@blp.route("/programs/<int:program_id>/targets", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, ProgramTargets)
@requires("program.curriculum.read", load=_program)
def program_targets(args: dict[str, Any], program_id: int) -> dict[str, Any]:
    """The three measures in effect for the program and each PLO, with where each value
    comes from (BR-R11; AC-07.3, AC-07.5), and the recorded versions."""
    with engine().connect() as conn:
        plo_ids = [
            int(i)
            for i in conn.execute(
                text("SELECT id FROM plo WHERE program_id = :p ORDER BY id"), {"p": program_id}
            ).scalars()
        ]
        return {
            "program": _targets(
                settings.resolve_targets(conn, args["term"], program_id=program_id)
            ),
            "plos": [
                {
                    "plo_id": plo_id,
                    "targets": _targets(
                        settings.resolve_targets(
                            conn, args["term"], program_id=program_id, plo_id=plo_id
                        )
                    ),
                }
                for plo_id in plo_ids
            ],
            "history": settings.scoped_versions(conn, "program", [program_id])
            + settings.scoped_versions(conn, "plo", plo_ids),
        }


@blp.route("/programs/<int:program_id>/targets", methods=["POST"])
@blp.arguments(ProgramTargetChange)
@blp.response(201, Revision)
@requires("program.curriculum.manage", load=_program)
def change_program_target(body: dict[str, Any], program_id: int) -> dict[str, int]:
    """Set or clear a program target, or a PLO's own target, from a term."""
    plo_id = body["plo_id"]
    if plo_id is not None:
        with engine().connect() as conn:
            position = positions.plo_program(conn, plo_id)
        if position is None or position.program_id != program_id:
            raise Invalid("The PLO does not belong to this program.")
    revision = settings.change_target(
        engine(),
        actor=actor(),
        request_id=request_id(),
        scope="program" if plo_id is None else "plo",
        scope_id=program_id if plo_id is None else plo_id,
        key=body["key"],
        value=body["value"],
        effective_from_term_id=body["effective_from_term_id"],
    )
    return {"revision_no": revision}


@blp.route("/programs/<int:program_id>/categories", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, CategorySetSchema)
@requires("program.curriculum.read", load=_program)
def program_categories(args: dict[str, Any], program_id: int) -> dict[str, Any]:
    """The program's performance categories in effect at the term, lowest first (MR-44)."""
    with engine().connect() as conn:
        current = settings.categories_in_effect(conn, program_id, args["term"])
    return {
        "version_no": current.version_no,
        "effective_from_code": current.effective_from_code,
        "categories": [{"label": label, "lower_bound": b} for label, b in current.categories],
    }


@blp.route("/programs/<int:program_id>/categories", methods=["POST"])
@blp.arguments(CategoryChange)
@blp.response(201, Revision)
@requires("program.curriculum.manage", load=_program)
def change_program_categories(body: dict[str, Any], program_id: int) -> dict[str, int]:
    """A Director records the program's categories from a term (MR-44, D-081)."""
    revision = settings.change_categories(
        engine(),
        actor=actor(),
        request_id=request_id(),
        program_id=program_id,
        effective_from_term_id=body["effective_from_term_id"],
        categories=body["categories"],
    )
    return {"revision_no": revision}


# --- Mappings, the map and gaps ------------------------------------------------------------


@blp.route("/programs/<int:program_id>/map", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, CurriculumMap)
@requires("program.curriculum.read", load=_program)
def curriculum_map(args: dict[str, Any], program_id: int) -> dict[str, Any]:
    """The curriculum map and gap analysis for a term (AC-10.2, AC-10.5)."""
    with engine().connect() as conn:
        return mappings.curriculum_map(conn, program_id, args["term"])


@blp.route("/programs/<int:program_id>/clo-mappings", methods=["POST"])
@blp.arguments(CloMappingChange)
@blp.response(201, Created)
@requires("program.curriculum.manage", load=_program)
def change_clo_mapping(body: dict[str, Any], program_id: int) -> dict[str, int]:
    """Map a CLO to a PLO from a term, or end the mapping (AC-10.1)."""
    return {"id": mappings.set_clo_mapping(engine(), _ctx(), program_id=program_id, **body)}


@blp.route("/programs/<int:program_id>/outcome-mappings", methods=["POST"])
@blp.arguments(OutcomeMappingChange)
@blp.response(201, Created)
@requires("program.curriculum.manage", load=_program)
def change_outcome_mapping(body: dict[str, Any], program_id: int) -> dict[str, int]:
    """Map a PLO to a framework outcome from a term, or end it (AC-09.4)."""
    return {"id": mappings.set_outcome_mapping(engine(), _ctx(), program_id=program_id, **body)}


@blp.route("/programs/<int:program_id>/confirmations", methods=["GET"])
@blp.response(200, Confirmation(many=True))
@requires("program.curriculum.read", load=_program)
def list_confirmations(program_id: int) -> list[dict[str, Any]]:
    """Mappings flagged after another unit revised a shared CLO (AC-08.2)."""
    with engine().connect() as conn:
        return mappings.confirmations(conn, program_id)


@blp.route("/programs/<int:program_id>/confirmations/<int:mapping_id>", methods=["POST"])
@blp.arguments(ConfirmationDecision)
@blp.response(204)
@requires("program.curriculum.manage", load=_program)
def decide_confirmation(body: dict[str, Any], program_id: int, mapping_id: int) -> None:
    mappings.resolve_confirmation(engine(), _ctx(), program_id, mapping_id, confirm=body["confirm"])


@blp.route("/programs/<int:program_id>/expected-evidence", methods=["GET"])
@blp.arguments(ExpectedArgs, location="query")
@blp.response(200, ExpectedSchema)
@requires("program.curriculum.read", load=_program)
def get_expected(args: dict[str, Any], program_id: int) -> dict[str, Any]:
    with engine().connect() as conn:
        return {
            "clo_ids": mappings.expected_evidence(
                conn, program_id, term_id=args["term"], period_id=args["period"]
            )
        }


@blp.route("/programs/<int:program_id>/expected-evidence", methods=["PUT"])
@blp.arguments(ExpectedInput)
@blp.response(200, ExpectedChange)
@requires("program.curriculum.manage", load=_program)
def set_expected(body: dict[str, Any], program_id: int) -> dict[str, Any]:
    """Designate the CLOs expected to produce evidence for a term or period (AC-10.4)."""
    if (body["term_id"] is None) == (body["period_id"] is None):
        raise Invalid("Choose a term or a period.")
    with engine().begin() as conn:
        return mappings.set_expected_evidence(conn, _ctx(), program_id, **body)
