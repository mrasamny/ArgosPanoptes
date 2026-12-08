"""Reports API (architecture §11, §16; US-21 – US-31; I-7).

Every report is built unfiltered, then passed through the visibility filter for the caller
(`argos.reporting.visibility`, BR-R09) before it is serialized: no route returns a model the
filter has not seen. The response schemas also list every field, so nothing the schema does
not name can leave the server.
"""

from __future__ import annotations

from typing import Any

from flask import g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate
from sqlalchemy import Connection, bindparam, text

from argos.access import positions
from argos.access.model import CourseReportResource
from argos.access.policy import authorize
from argos.api.common import actor, engine, request_id
from argos.api.security import requires
from argos.errors import Forbidden, NotFound
from argos.evidence import service as evidence
from argos.reporting import reports, visibility
from argos.resolution import service as resolution
from argos.sections import service as sections
from argos.workflow import service as workflow
from argos.workflow import snapshots

blp = Blueprint(
    "reports", __name__, url_prefix="/api/v1", description="Section, course and program reports"
)

DENIED = "You do not have permission for this action."


def _unit(unit_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.unit_position(conn, unit_id)


def _program(program_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.program(conn, program_id)


# --- Query and shared schemas ---------------------------------------------------------------


class ScopeQuery(Schema):
    term = fields.Integer(required=True, metadata={"description": "A term (not a session)"})
    sessions = fields.Boolean(load_default=False, metadata={"description": "Include its sessions"})
    basis = fields.String(
        load_default="official",
        validate=validate.OneOf(resolution.BASES),
        metadata={"description": "official (finalized only) or preliminary"},
    )


class BasisQuery(Schema):
    basis = fields.String(load_default="preliminary", validate=validate.OneOf(resolution.BASES))


class TermQuery(Schema):
    term = fields.Integer(required=True)


class _Stats(Schema):
    median = fields.String(required=True)
    q1 = fields.String(required=True)
    q3 = fields.String(required=True)
    sd = fields.String(required=True)
    minimum = fields.String(required=True)
    maximum = fields.String(required=True)


class _Targets(Schema):
    mean_target = fields.String(required=True)
    mean_met = fields.Boolean(required=True)
    observation_threshold = fields.String(required=True)
    at_or_above_share = fields.String(required=True)
    percentage_target = fields.String(required=True)
    percentage_met = fields.Boolean(required=True)


class _Share(Schema):
    label = fields.String(required=True)
    count = fields.Integer(required=True)
    share = fields.String(required=True)


class _Value(Schema):
    value = fields.String(required=True)
    count = fields.Integer(required=True)


class _Coverage(Schema):
    assessed = fields.Integer(required=True)
    mapped = fields.Integer(required=True)
    expected_assessed = fields.Integer(allow_none=True, required=True)
    expected = fields.Integer(allow_none=True, required=True)


class _DiagnosticClo(Schema):
    clo_id = fields.Integer(required=True)
    clo = fields.String(required=True)
    n = fields.Integer(allow_none=True, required=True)
    attainment_display = fields.String(allow_none=True, required=True)
    low_n = fields.Boolean(required=True)
    suppressed = fields.String()


class _Diagnostic(Schema):
    value = fields.String(allow_none=True, required=True)
    value_display = fields.String(allow_none=True, required=True)
    difference_display = fields.String(allow_none=True, required=True)
    flagged = fields.Boolean(allow_none=True, required=True)
    suppressed = fields.String()
    difference_threshold = fields.String(required=True)
    low_n_threshold = fields.Integer(required=True)
    clos = fields.List(fields.Nested(_DiagnosticClo), required=True)


class _InstrumentShare(Schema):
    name = fields.String(required=True)
    course_id = fields.Integer(required=True)
    course = fields.String(required=True)
    unit_id = fields.Integer(required=True)
    unit = fields.String(required=True)
    selection_mode = fields.String(allow_none=True, required=True)
    components = fields.Integer(required=True)
    n = fields.Integer(required=True)
    share = fields.String(allow_none=True, required=True)
    warning = fields.Boolean(required=True)
    group_graded = fields.Boolean(required=True)


class _CourseShare(Schema):
    course_id = fields.Integer(required=True)
    course = fields.String(required=True)
    n = fields.Integer(allow_none=True, required=True)
    share = fields.String(allow_none=True, required=True)
    warning = fields.Boolean(required=True)
    suppressed = fields.String()


class _CourseLine(Schema):
    course_id = fields.Integer(required=True)
    course = fields.String(required=True)
    summary = fields.String(required=True)
    n = fields.Integer(allow_none=True, required=True)
    share = fields.String(allow_none=True, required=True)
    group_graded = fields.Boolean(required=True)


class _Contribution(Schema):
    instruments = fields.List(fields.Nested(_InstrumentShare), required=True)
    courses = fields.List(fields.Nested(_CourseShare), required=True)
    course_lines = fields.List(fields.Nested(_CourseLine), load_default=list, dump_default=list)
    instrument_warning_unattributed = fields.Boolean(dump_default=False)
    clos = fields.List(fields.String(), required=True)
    dichotomous_share = fields.String(allow_none=True, required=True)
    instrument_threshold = fields.String(required=True)
    course_threshold = fields.String(required=True)


class _Category(Schema):
    label = fields.String(required=True)
    lower_bound = fields.String(required=True)


class _Configuration(Schema):
    methodology_version = fields.String(required=True)
    mean_target = fields.String(required=True)
    observation_threshold = fields.String(required=True)
    percentage_target = fields.String(required=True)
    diagnostic_difference_threshold = fields.String(required=True)
    low_n_threshold = fields.Integer(required=True)
    instrument_share_threshold = fields.String(required=True)
    course_share_threshold = fields.String(required=True)
    categories = fields.List(fields.Nested(_Category), required=True)


class ResultCard(Schema):
    """One result card at any level (UI design §11.2)."""

    status = fields.String(
        required=True,
        metadata={
            "description": "calculated, incomplete_coverage, insufficient_evidence,"
            " not_assessed or suppressed"
        },
    )
    suppressed = fields.String()
    attainment = fields.String(allow_none=True, required=True)
    attainment_display = fields.String(allow_none=True, required=True)
    n = fields.Integer(allow_none=True, required=True, metadata={"description": "Observations"})
    datasets = fields.Integer(allow_none=True, required=True)
    low_n = fields.Boolean(allow_none=True, required=True)
    small_population = fields.Boolean(allow_none=True, required=True)
    statistics = fields.Nested(_Stats, allow_none=True, required=True)
    targets = fields.Nested(_Targets, allow_none=True, required=True)
    categories = fields.List(fields.Nested(_Share), required=True)
    distribution = fields.List(fields.Nested(_Value), required=True)
    coverage = fields.Nested(_Coverage, allow_none=True, required=True)
    diagnostic = fields.Nested(_Diagnostic, allow_none=True, required=True)
    contribution = fields.Nested(_Contribution, allow_none=True, required=True)
    configuration = fields.Nested(_Configuration, required=True)
    evidence_version_ids = fields.List(
        fields.Integer(),
        allow_none=True,
        required=True,
        metadata={"description": "The evidence versions pooled; full-detail viewers only"},
    )


class _Brief(Schema):
    status = fields.String(required=True)
    suppressed = fields.String()
    attainment = fields.String(allow_none=True, required=True)
    attainment_display = fields.String(allow_none=True, required=True)
    n = fields.Integer(allow_none=True, required=True)
    small_population = fields.Boolean(required=True)


class _ScopeFields(Schema):
    basis = fields.String(required=True)
    term_id = fields.Integer(required=True)
    term = fields.String(required=True)
    sessions = fields.Boolean(required=True)
    methodology_version = fields.String(required=True)
    limitations = fields.String(required=True)


# --- Section report -------------------------------------------------------------------------


class _SectionClo(Schema):
    clo_id = fields.Integer(required=True)
    code = fields.String(required=True)
    description = fields.String(required=True)
    card = fields.Nested(ResultCard, required=True)
    exclusions = fields.Dict(keys=fields.String(), values=fields.Integer(), required=True)


class SectionReport(Schema):
    basis = fields.String(required=True)
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    course_id = fields.Integer(required=True)
    status = fields.String(required=True)
    included = fields.Boolean(
        required=True, metadata={"description": "False when the basis excludes the unit"}
    )
    withheld = fields.Boolean(required=True)
    methodology_version = fields.String(required=True)
    limitations = fields.String(required=True)
    clos = fields.List(fields.Nested(_SectionClo), required=True)


# --- Course report --------------------------------------------------------------------------


class _UnitInstrument(Schema):
    name = fields.String(required=True)
    n = fields.Integer(required=True)


class _CourseUnit(Schema):
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    status = fields.String(required=True)
    n = fields.Integer(required=True)
    instruments = fields.List(fields.Nested(_UnitInstrument), required=True)


class _Breakdown(_Brief):
    unit_id = fields.Integer(allow_none=True, required=True)
    label = fields.String(required=True)


class _CourseClo(Schema):
    clo_id = fields.Integer(required=True)
    code = fields.String(required=True)
    description = fields.String(required=True)
    card = fields.Nested(ResultCard, required=True)
    units = fields.List(fields.Nested(_Breakdown), required=True)


class _Withheld(Schema):
    unit_id = fields.Integer(allow_none=True, required=True)
    label = fields.String(required=True)


class CourseReport(_ScopeFields):
    viewer = fields.String(
        required=True, metadata={"description": "full, instructor or restricted"}
    )
    course_id = fields.Integer(required=True)
    course = fields.String(required=True)
    title = fields.String(required=True)
    units = fields.List(fields.Nested(_CourseUnit), required=True)
    like_for_like = fields.Boolean(required=True)
    note = fields.String(allow_none=True, required=True)
    withheld = fields.List(fields.Nested(_Withheld), required=True)
    clos = fields.List(fields.Nested(_CourseClo), required=True)


# --- Program report -------------------------------------------------------------------------


class _Dataset(Schema):
    component = fields.String(required=True)
    n = fields.Integer(required=True)
    mean_display = fields.String(allow_none=True, required=True)


class _TraceInstrument(Schema):
    name = fields.String(required=True)
    selection_mode = fields.String(required=True)
    n = fields.Integer(required=True)
    datasets = fields.List(fields.Nested(_Dataset), required=True)


class _TraceSection(_Brief):
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    instruments = fields.List(fields.Nested(_TraceInstrument), required=True)


class _TraceClo(_Brief):
    clo_id = fields.Integer(required=True)
    code = fields.String(required=True)
    course_id = fields.Integer(required=True)
    course = fields.String(required=True)
    shared_with = fields.List(fields.String(), required=True)
    restricted = fields.Boolean(dump_default=False)
    definitions = fields.Integer(
        dump_default=1,
        metadata={
            "description": "Versions of the CLO behind this result: more than one when its"
            " units were finalized under different definitions (AC-28.3)"
        },
    )
    sections = fields.List(fields.Nested(_TraceSection), required=True)


class _Plo(Schema):
    plo_id = fields.Integer(required=True)
    code = fields.String(required=True)
    title = fields.String(required=True)
    outcome_codes = fields.List(fields.String(), required=True)
    card = fields.Nested(ResultCard, required=True)
    sections = fields.Integer(required=True, metadata={"description": "Units contributing"})
    withheld_sections = fields.Integer(required=True)
    trace = fields.List(fields.Nested(_TraceClo), required=True)


class _ContributingCourse(Schema):
    course_id = fields.Integer(required=True)
    course = fields.String(required=True)
    shared_with = fields.List(fields.String(), required=True)


class _MapCell(Schema):
    plo_id = fields.Integer(required=True)
    clo_id = fields.Integer(required=True)
    clo = fields.String(required=True)
    course_id = fields.Integer(required=True)
    addressed = fields.Boolean(required=True)
    evidence_collected = fields.Boolean(required=True)
    expected = fields.Boolean(required=True)


class _UnitState(Schema):
    unit_id = fields.Integer(required=True)
    course_id = fields.Integer(required=True)
    label = fields.String(required=True)
    state = fields.String(
        required=True, metadata={"description": "evidence, withheld or never_imported"}
    )


class _UnitCount(Schema):
    course_id = fields.Integer(required=True)
    evidence = fields.Integer(required=True)
    withheld = fields.Integer(required=True)
    never_imported = fields.Integer(required=True)


class ProgramReport(_ScopeFields):
    program_id = fields.Integer(required=True)
    program = fields.String(required=True)
    program_name = fields.String(required=True)
    program_status = fields.String(
        dump_default="active", metadata={"description": "active or discontinued (AC-04.2)"}
    )
    plos = fields.List(fields.Nested(_Plo), required=True)
    contributing_courses = fields.List(fields.Nested(_ContributingCourse), required=True)
    coverage_map = fields.List(fields.Nested(_MapCell), required=True)
    units = fields.List(fields.Nested(_UnitState), required=True)
    unit_counts = fields.List(fields.Nested(_UnitCount), required=True)
    caution = fields.String(required=True)


class _Option(Schema):
    id = fields.Integer(required=True)
    label = fields.String(required=True)


class ReportScope(Schema):
    programs = fields.List(fields.Nested(_Option), required=True)
    courses = fields.List(fields.Nested(_Option), required=True)
    units = fields.List(fields.Nested(_Option), required=True)


# --- Viewer ---------------------------------------------------------------------------------


def _own_units(conn: Connection, user_id: int) -> frozenset[int]:
    return frozenset(int(u["id"]) for u in evidence.my_units(conn, user_id))


def viewer_for(conn: Connection, course_ids: list[int]) -> visibility.Viewer:
    principal = g.principal
    if principal.is_administrator:
        return visibility.Viewer(all_courses=True)
    full = frozenset(
        c
        for c in course_ids
        if authorize(principal, "report.course.full", positions.course(conn, c))
    )
    return visibility.Viewer(full_courses=full, own_units=_own_units(conn, principal.user_id))


def course_resource(conn: Connection, course_id: int, term_id: int) -> CourseReportResource:
    course = positions.course(conn, course_id)
    if course is None:
        raise Forbidden(DENIED)
    instructors = frozenset(
        int(r.user_id)
        for r in conn.execute(
            text(
                "SELECT DISTINCT si.user_id FROM section s"
                " JOIN section_instructor si ON si.section_id = s.id"
                " WHERE s.course_id = :c AND s.term_id IN :terms"
            ).bindparams(bindparam("terms", expanding=True)),
            {"c": course_id, "terms": resolution.term_ids(conn, term_id, True)},
        ).all()
    )
    return CourseReportResource(course, instructors)


# --- Routes ---------------------------------------------------------------------------------


def hidden_courses(
    conn: Connection,
    viewer: visibility.Viewer,
    query: dict[str, Any],
    known: dict[int, dict[str, Any]] | None = None,
    extra: list[dict[str, Any]] | None = None,
) -> dict[int, str]:
    """The restricted courses hidden for this viewer in every report for the scope (D-129):
    computed over every program report the viewer may read, whatever the program's current
    status: a discontinued program's report stays readable (REV-040), and every finalized
    report (snapshot) of the term the viewer may read, whatever its sessions setting or
    basis, since an older snapshot can be combined with today's reports (REV-041 I8-002).
    Administrators see everything, so nothing is computed for them."""
    if viewer.all_courses:
        return {}
    models = dict(known or {})
    for r in conn.execute(text("SELECT id FROM program")).all():
        pid = int(r.id)
        if pid in models:
            continue
        if authorize(g.principal, "report.program.view", positions.program(conn, pid)):
            models[pid] = reports.program_report(
                conn, pid, query["term"], query["sessions"], query["basis"]
            )
    # Classify the viewer for every course these reports contain, not only the one asked.
    courses = sorted(
        {
            int(c["course_id"])
            for m in models.values()
            for p in m["plos"]
            for c in (p["card"].get("contribution") or {}).get("courses", [])
        }
    )
    for snapshot_id, pid in snapshots.for_term(conn, int(query["term"])):
        if authorize(g.principal, "report.program.view", positions.program(conn, pid)):
            extra = [*(extra or []), snapshots.get(conn, snapshot_id)["model"]]
    every = list(models.values()) + list(extra or [])
    courses = sorted(
        set(courses)
        | {
            int(c["course_id"])
            for m in extra or []
            for p in m["plos"]
            for c in (p["card"].get("contribution") or {}).get("courses", [])
        }
    )
    return visibility.consistent_hidden(every, viewer_for(conn, courses))


@blp.route("/reports/scope", methods=["GET"])
@blp.arguments(TermQuery, location="query")
@blp.response(200, ReportScope)
@requires("session.read")
def get_scope(query: dict[str, Any]) -> dict[str, Any]:
    """The programs, courses and sections the caller may report on for the term (the
    report filter bar, UI design §11.1)."""
    term_id = query["term"]
    principal = g.principal
    with engine().connect() as conn:
        terms = resolution.term_ids(conn, term_id, True)
        programs = [
            {"id": int(r.id), "label": f"{r.code} — {r.name}"}
            for r in conn.execute(
                text("SELECT id, code, name FROM program WHERE status = 'active' ORDER BY code")
            ).all()
            if authorize(principal, "report.program.view", positions.program(conn, int(r.id)))
        ]
        course_rows = conn.execute(
            text(
                "SELECT DISTINCT co.id, co.subject, co.number, co.title FROM reporting_unit ru"
                " JOIN course co ON co.id = ru.course_id WHERE ru.term_id IN :terms"
                " ORDER BY co.subject, co.number"
            ).bindparams(bindparam("terms", expanding=True)),
            {"terms": terms},
        ).all()
        courses = [
            {"id": int(r.id), "label": f"{r.subject} {r.number} — {r.title}"}
            for r in course_rows
            if authorize(principal, "report.course.view", course_resource(conn, int(r.id), term_id))
        ]
        units = [
            {"id": u.unit_id, "label": u.label}
            for u in resolution.units(conn, terms, "preliminary")
            if authorize(
                principal, "section.evidence.view", sections.unit_position(conn, u.unit_id)
            )
        ]
    return {"programs": programs, "courses": courses, "units": units}


@blp.route("/reports/units/<int:unit_id>", methods=["GET"])
@blp.arguments(BasisQuery, location="query")
@blp.response(200, SectionReport)
@requires("section.evidence.view", load=_unit)
def get_section_report(query: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """The section report (AC-29.5): full-detail viewers of the section only (BR-R09)."""
    with engine().connect() as conn:
        return reports.section_report(conn, unit_id, query["basis"])


@blp.route("/reports/courses/<int:course_id>", methods=["GET"])
@blp.arguments(ScopeQuery, location="query")
@blp.response(200, CourseReport)
@requires("session.read")
def get_course_report(query: dict[str, Any], course_id: int) -> dict[str, Any]:
    """The course report (AC-21.3, AC-29.5, AC-29.6), filtered for the caller (BR-R09):
    full detail, an instructor's view (aggregates, their sections and anonymized others,
    AC-29.4), or course-level aggregates only (AC-03.2)."""
    with engine().connect() as conn:
        resource = course_resource(conn, course_id, query["term"])
        if not authorize(g.principal, "report.course.view", resource):
            raise Forbidden(DENIED)
        model = reports.course_report(
            conn, course_id, query["term"], query["sessions"], query["basis"]
        )
        viewer = viewer_for(conn, [course_id])
        hidden = {} if viewer.full(course_id) else hidden_courses(conn, viewer, query)
        return visibility.course(model, viewer, hidden)


@blp.route("/reports/programs/<int:program_id>", methods=["GET"])
@blp.arguments(ScopeQuery, location="query")
@blp.response(200, ProgramReport)
@requires("report.program.view", load=_program)
def get_program_report(query: dict[str, Any], program_id: int) -> dict[str, Any]:
    """The program report (AC-30.1 – AC-30.4), filtered course by course for the caller
    (BR-R09; UI design §11.4, §11.5)."""
    with engine().connect() as conn:
        if positions.program(conn, program_id) is None:
            raise NotFound("The program does not exist.")
        model = reports.program_report(
            conn, program_id, query["term"], query["sessions"], query["basis"]
        )
        courses = sorted(
            {t["course_id"] for p in model["plos"] for t in p["trace"]}
            | {u["course_id"] for u in model["units"]}
        )
        viewer = viewer_for(conn, courses)
        hidden = hidden_courses(conn, viewer, query, {program_id: model})
        return visibility.program(model, viewer, hidden)


# --- Program report finalization and snapshots (US-28; AC-28.1 – AC-28.4; I-8) ---------------


class PeriodQuery(Schema):
    period = fields.Integer(required=True)


class FinalizeBody(Schema):
    period_id = fields.Integer(required=True)


class _ReportPeriod(Schema):
    id = fields.Integer(required=True)
    code = fields.String(required=True)
    name = fields.String(required=True)
    term_id = fields.Integer(required=True)
    sessions = fields.Boolean(required=True)


class _PreviewUnit(Schema):
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    status = fields.String(required=True)
    pending_assignment = fields.Boolean(required=True)
    reopened = fields.Boolean(dump_default=False)


class FinalizationPreview(Schema):
    program_id = fields.Integer(required=True)
    period_id = fields.Integer(required=True)
    period = fields.String(required=True)
    included = fields.List(fields.Nested(_PreviewUnit), required=True)
    not_included = fields.List(fields.Nested(_PreviewUnit), required=True)
    not_required = fields.Integer(required=True)
    can_finalize = fields.Boolean(required=True)


class SnapshotSummary(Schema):
    id = fields.Integer(required=True)
    program_id = fields.Integer(required=True)
    period_id = fields.Integer(required=True)
    period = fields.String(required=True)
    finalized_at = fields.DateTime(required=True)
    finalized_by = fields.String(required=True)
    methodology_version = fields.String(required=True)
    units = fields.Integer(required=True, metadata={"description": "Sections included"})
    reissued = fields.Boolean(required=True)
    reissue_note = fields.String(allow_none=True, required=True)
    sha256 = fields.String(required=True)
    mixed_definitions = fields.Boolean(
        dump_default=False,
        metadata={
            "description": "It combines results read under several versions of a CLO's"
            " definition (AC-28.3)"
        },
    )
    definitions_differ = fields.Boolean(
        dump_default=False,
        metadata={
            "description": "Its outcome definitions or methodology differ from the newest"
            " finalized report's (AC-28.3)"
        },
    )


class SnapshotDetail(SnapshotSummary):
    report = fields.Nested(ProgramReport, required=True)


class Reproduction(Schema):
    snapshot_id = fields.Integer(required=True)
    reproduces = fields.Boolean(required=True)
    differences = fields.List(fields.String(), required=True)


def _snapshot_program(snapshot_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        program_id = conn.execute(
            text("SELECT program_id FROM program_report_snapshot WHERE id = :s"),
            {"s": snapshot_id},
        ).scalar_one_or_none()
        return None if program_id is None else positions.program(conn, int(program_id))


@blp.route("/reports/periods", methods=["GET"])
@blp.response(200, _ReportPeriod(many=True))
@requires("term.read")
def report_periods() -> list[dict[str, Any]]:
    """Periods a program report can be finalized for: one term with none or some of its
    sessions (multi-term reports are post-MVP, CAL-012)."""
    with engine().connect() as conn:
        return snapshots.periods_for(conn)


@blp.route("/reports/programs/<int:program_id>/finalization", methods=["GET"])
@blp.arguments(PeriodQuery, location="query")
@blp.response(200, FinalizationPreview)
@requires("report.program.view", load=_program)
def finalization_preview(query: dict[str, Any], program_id: int) -> dict[str, Any]:
    """What finalizing the program report for the period would include (UI design §11.7).
    Section names are listed only for a caller who may finalize it."""
    with engine().connect() as conn:
        position = positions.program(conn, program_id)
        allowed = bool(authorize(g.principal, "report.program.finalize", position))
        found = snapshots.preview(conn, program_id, query["period"])
    if not allowed:
        found["included"], found["not_included"] = [], []
    return {**found, "can_finalize": allowed}


@blp.route("/reports/programs/<int:program_id>/snapshots", methods=["POST"])
@blp.arguments(FinalizeBody)
@blp.response(201, SnapshotSummary)
@requires("report.program.finalize", load=_program)
def finalize_program_report(body: dict[str, Any], program_id: int) -> dict[str, Any]:
    """Finalize the program report for a period: an immutable snapshot, stored only if it
    reproduces from its manifest (AC-28.1, AC-28.2)."""
    snapshot_id = snapshots.finalize(
        engine(), workflow.Context(actor(), request_id()), program_id, body["period_id"]
    )
    with engine().connect() as conn:
        found = snapshots.get(conn, snapshot_id)
    return {k: v for k, v in found.items() if k not in ("model", "manifest")}


@blp.route("/reports/programs/<int:program_id>/snapshots", methods=["GET"])
@blp.response(200, SnapshotSummary(many=True))
@requires("report.program.view", load=_program)
def program_snapshots(program_id: int) -> list[dict[str, Any]]:
    """The program's finalized reports, newest first, each with its methodology version
    and any reissue label (UI design §11.7; AC-28.3, AC-28.4)."""
    with engine().connect() as conn:
        return snapshots.list_snapshots(conn, program_id)


@blp.route("/reports/snapshots/<int:snapshot_id>", methods=["GET"])
@blp.response(200, SnapshotDetail)
@requires("report.program.view", load=_snapshot_program)
def get_snapshot(snapshot_id: int) -> dict[str, Any]:
    """A finalized report as it was finalized, with names as they were then (AC-04.2),
    filtered for the caller like any report (BR-R09)."""
    with engine().connect() as conn:
        found, report = snapshot_view(conn, snapshot_id)
        found.pop("manifest")
        return {**found, "report": report}


def _courses(model: dict[str, Any]) -> list[int]:
    return sorted(
        {t["course_id"] for p in model["plos"] for t in p["trace"]}
        | {u["course_id"] for u in model["units"]}
    )


def possibly_hidden_result(
    conn: Connection, course_id: int, clo_id: int | None, query: dict[str, Any]
) -> bool:
    """Whether some viewer without full detail of the course could have this result hidden,
    in whole or in part (D-135; REV-044 I9-004): the course is possibly hidden in any program
    report for the scope or any snapshot of the term, whoever may read them, or the course
    report hides the CLO (or, for the course, any CLO) from such a viewer. Recorded when a
    finding is written, so a later change to the result cannot reveal what it quoted."""
    models = [
        reports.program_report(conn, int(r.id), query["term"], query["sessions"], query["basis"])
        for r in conn.execute(text("SELECT id FROM program")).all()
    ]
    models += [
        snapshots.get(conn, sid)["model"] for sid, _ in snapshots.for_term(conn, query["term"])
    ]
    if course_id in visibility.possibly_hidden(models):
        return True
    model = reports.course_report(conn, course_id, query["term"], query["sessions"], query["basis"])
    shown = visibility.course(model, visibility.Viewer(), {})
    suppressed = {int(c["clo_id"]) for c in shown["clos"] if c["card"].get("suppressed")}
    return bool(suppressed) if clo_id is None else clo_id in suppressed


def snapshot_view(conn: Connection, snapshot_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """A snapshot's summary and manifest, and its report filtered for the caller (BR-R09,
    D-129): the snapshot page and the export use this one path."""
    found = snapshots.get(conn, snapshot_id)
    model = found.pop("model")
    viewer = viewer_for(conn, _courses(model))
    query = {"term": model["term_id"], "sessions": model["sessions"], "basis": "official"}
    hidden = hidden_courses(conn, viewer, query, extra=[model])
    return found, visibility.program(model, viewer, hidden)


def period_view(conn: Connection, program_id: int, period: snapshots.Period) -> dict[str, Any]:
    """The program's current preliminary report over a period (its term and the period's
    sessions), filtered for the caller like the live report (BR-R09, D-129)."""
    model = reports.program_report(
        conn, program_id, period.term_id, period.sessions, "preliminary", terms=period.terms
    )
    viewer = viewer_for(conn, _courses(model))
    query = {"term": period.term_id, "sessions": period.sessions, "basis": "preliminary"}
    # The live reports for the term, and this period's own model: a period with only some of
    # the term's sessions differs from both live scopes, so it joins the calculation too.
    hidden = hidden_courses(conn, viewer, query, extra=[model])
    return visibility.program(model, viewer, hidden)


@blp.route("/reports/snapshots/<int:snapshot_id>/reproduction", methods=["GET"])
@blp.response(200, Reproduction)
@requires("report.program.view", load=_snapshot_program)
def snapshot_reproduction(snapshot_id: int) -> dict[str, Any]:
    """Re-run the snapshot from its manifest and report whether every result matches
    exactly (architecture §10.4; AC-28.2)."""
    with engine().connect() as conn:
        return snapshots.reproduction(conn, snapshot_id)
