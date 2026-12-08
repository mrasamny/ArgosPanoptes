"""Findings (US-32) and the general export (US-33): `/findings`, `/exports` (architecture §16).

Who may read a finding follows the result it interprets: the section report's readers for a
section's CLO, the course report's for a course or CLO, the program report's for a PLO or the
program (architecture §7). A restricted viewer does not see findings on a course or CLO result
hidden from them (BR-R09, D-129), since a finding can quote the result it interprets.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from flask import Response, g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate
from sqlalchemy import Connection

from argos.access import positions
from argos.access.policy import authorize
from argos.api.common import IF_MATCH_PARAM, Created, actor, engine, if_match, request_id
from argos.api.reports import (
    DENIED,
    BasisQuery,
    ProgramReport,
    ScopeQuery,
    course_resource,
    hidden_courses,
    period_view,
    possibly_hidden_result,
    snapshot_view,
    viewer_for,
)
from argos.api.security import requires
from argos.errors import Forbidden, Invalid, NotFound
from argos.findings import service as findings
from argos.reporting import export, reports, visibility
from argos.resolution import service as resolution
from argos.sections import service as sections
from argos.workflow import snapshots

blp = Blueprint("findings", __name__, url_prefix="/api/v1", description="Findings and export")


def _ctx() -> findings.Context:
    return findings.Context(actor(), request_id())


# --- Schemas ----------------------------------------------------------------------------------


class _Link(Schema):
    result_status = fields.String(
        required=True, metadata={"description": "preliminary or finalized"}
    )
    as_of_revision_no = fields.Integer(required=True)
    as_of = fields.DateTime(required=True)
    term = fields.String(allow_none=True, required=True)
    with_sessions = fields.Boolean(
        allow_none=True,
        required=True,
        metadata={"description": "Whether the report included the term's sessions"},
    )
    snapshot_id = fields.Integer(allow_none=True, required=True)
    snapshot_finalized_at = fields.DateTime(allow_none=True, required=True)
    period = fields.String(allow_none=True, required=True)


class Finding(Schema):
    id = fields.Integer(required=True)
    level = fields.String(required=True)
    subject = fields.String(required=True, metadata={"description": "What it is about, in words"})
    author = fields.String(required=True)
    mine = fields.Boolean(required=True)
    body = fields.String(required=True)
    needs_review = fields.Boolean(required=True)
    created_at = fields.DateTime(required=True)
    updated_at = fields.DateTime(required=True)
    version = fields.Integer(required=True)
    unit_id = fields.Integer(allow_none=True, required=True)
    course_id = fields.Integer(allow_none=True, required=True)
    clo_id = fields.Integer(allow_none=True, required=True)
    plo_id = fields.Integer(allow_none=True, required=True)
    program_id = fields.Integer(allow_none=True, required=True)
    term_id = fields.Integer(allow_none=True, required=True)
    period_id = fields.Integer(allow_none=True, required=True)
    full_detail_only = fields.Boolean(
        allow_none=True,
        required=True,
        metadata={
            "description": "Course and CLO findings: shown only to full-detail viewers of the"
            " course, because the result it interprets could be hidden from others (D-135)"
        },
    )
    link = fields.Nested(_Link, required=True)


class FindingList(Schema):
    can_write = fields.Boolean(
        required=True, metadata={"description": "Whether the caller may add findings here"}
    )
    findings = fields.List(fields.Nested(Finding), required=True)


class FindingInput(Schema):
    level = fields.String(required=True, validate=validate.OneOf(findings.LEVELS))
    unit_id = fields.Integer(load_default=None)
    course_id = fields.Integer(load_default=None)
    clo_id = fields.Integer(load_default=None)
    plo_id = fields.Integer(load_default=None)
    program_id = fields.Integer(load_default=None)
    term_id = fields.Integer(load_default=None)
    sessions = fields.Boolean(
        load_default=False, metadata={"description": "The report included the term's sessions"}
    )
    snapshot_id = fields.Integer(
        load_default=None, metadata={"description": "A finalized program report"}
    )
    basis = fields.String(
        load_default=None,
        metadata={"description": "official or preliminary: the results read (not for snapshots)"},
    )
    body = fields.String(required=True)


class FindingUpdate(Schema):
    body = fields.String(required=True)


class ExportQuery(Schema):
    period = fields.Integer(
        load_default=None, metadata={"description": "The period, for current preliminary results"}
    )
    snapshot = fields.Integer(
        load_default=None, metadata={"description": "A finalized report of the program"}
    )


class ExportSummary(Schema):
    filename = fields.String(required=True)
    period = fields.String(required=True)
    preliminary = fields.Boolean(required=True)
    small_population = fields.Boolean(
        required=True,
        metadata={"description": "The package is labelled for restricted distribution (AC-31.4)"},
    )
    files = fields.List(fields.String(), required=True)


# --- Who may write where ----------------------------------------------------------------------


def _may_write(conn: Connection, t: findings.Target) -> bool:
    principal = g.principal
    if t.level == "section_clo":
        assert t.unit_id is not None
        return bool(
            authorize(principal, "finding.section.write", sections.unit_position(conn, t.unit_id))
        )
    if t.level in ("course", "clo"):
        assert t.course_id is not None
        return bool(
            authorize(principal, "finding.course.write", positions.course(conn, t.course_id))
        )
    assert t.program_id is not None
    return bool(
        authorize(principal, "finding.program.write", positions.program(conn, t.program_id))
    )


def _visible_course_results(
    conn: Connection, course_id: int, query: dict[str, Any]
) -> tuple[bool, set[int]] | None:
    """For a viewer without full detail of the course: whether its course-level results are
    shown to them, and which CLO results are, exactly as the course report decides (BR-R09,
    D-129). None when the viewer sees everything."""
    viewer = viewer_for(conn, [course_id])
    if viewer.full(course_id):
        return None
    model = reports.course_report(conn, course_id, query["term"], query["sessions"], query["basis"])
    shown = visibility.course(model, viewer, hidden_courses(conn, viewer, query))
    clos = {int(c["clo_id"]) for c in shown["clos"] if not c["card"].get("suppressed")}
    return bool(clos), clos


# --- Reading ----------------------------------------------------------------------------------


def _unit(unit_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.unit_position(conn, unit_id)


@blp.route("/findings/units/<int:unit_id>", methods=["GET"])
@blp.arguments(BasisQuery, location="query")
@blp.response(200, FindingList)
@requires("section.evidence.view", load=_unit)
def unit_findings(query: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Findings on a section's CLO results on the basis shown (UI design §12)."""
    with engine().connect() as conn:
        position = sections.unit_position(conn, unit_id)
        return {
            "can_write": bool(authorize(g.principal, "finding.section.write", position)),
            "findings": findings.for_unit(conn, unit_id, query["basis"], g.principal.user_id),
        }


@blp.route("/findings/courses/<int:course_id>", methods=["GET"])
@blp.arguments(ScopeQuery, location="query")
@blp.response(200, FindingList)
@requires("session.read")
def course_findings(query: dict[str, Any], course_id: int) -> dict[str, Any]:
    """Findings on this course report (term, sessions, basis) and its CLOs' results. Only
    findings written on the same basis and scope are listed, and a result hidden from the
    caller in this report hides its findings too (BR-R09; REV-043 I9-001)."""
    with engine().connect() as conn:
        resource = course_resource(conn, course_id, query["term"])
        if not authorize(g.principal, "report.course.view", resource):
            raise Forbidden(DENIED)
        found = findings.for_course(
            conn,
            course_id,
            query["term"],
            query["sessions"],
            query["basis"],
            g.principal.user_id,
        )
        visible = _visible_course_results(conn, course_id, query)
        may = bool(authorize(g.principal, "finding.course.write", resource.course))
        if visible is not None:
            # A viewer without full detail: the result must be shown to them now, and must not
            # have been possibly hidden when the finding was written (D-135).
            course_shown, clos = visible
            found = [
                f
                for f in found
                if not f["full_detail_only"]
                and (
                    (f["level"] == "course" and course_shown)
                    or (f["level"] == "clo" and f["clo_id"] in clos)
                )
            ]
            may = may and course_shown
        return {"can_write": may, "findings": found}


def _program(program_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.program(conn, program_id)


@blp.route("/findings/programs/<int:program_id>", methods=["GET"])
@blp.arguments(ScopeQuery, location="query")
@blp.response(200, FindingList)
@requires("report.program.view", load=_program)
def program_findings(query: dict[str, Any], program_id: int) -> dict[str, Any]:
    """Findings on this live program report (term, sessions, basis) and its PLOs."""
    with engine().connect() as conn:
        return {
            "can_write": bool(
                authorize(g.principal, "finding.program.write", positions.program(conn, program_id))
            ),
            "findings": findings.for_program(
                conn,
                program_id,
                query["term"],
                query["sessions"],
                query["basis"],
                g.principal.user_id,
            ),
        }


def _snapshot_program(snapshot_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        found = snapshots.list_program(conn, snapshot_id)
        return None if found is None else positions.program(conn, found)


@blp.route("/findings/snapshots/<int:snapshot_id>", methods=["GET"])
@blp.response(200, FindingList)
@requires("report.program.view", load=_snapshot_program)
def snapshot_findings(snapshot_id: int) -> dict[str, Any]:
    """Findings on a finalized program report: the program's findings for the period, and
    its PLOs' (AC-32.1)."""
    with engine().connect() as conn:
        program_id = snapshots.list_program(conn, snapshot_id)
        if program_id is None:
            raise NotFound("The finalized report does not exist.")
        return {
            "can_write": bool(
                authorize(g.principal, "finding.program.write", positions.program(conn, program_id))
            ),
            "findings": findings.for_snapshot(conn, snapshot_id, g.principal.user_id),
        }


@blp.route("/findings/mine", methods=["GET"])
@blp.response(200, Finding(many=True))
@requires("session.read")
def my_findings() -> list[dict[str, Any]]:
    """The caller's own findings, those needing review first (UI design §5, §12)."""
    with engine().connect() as conn:
        return findings.mine(conn, g.principal.user_id)


# --- Writing ----------------------------------------------------------------------------------


@blp.route("/findings", methods=["POST"])
@blp.arguments(FindingInput)
@blp.response(201, Created)
@requires("session.read")
def create_finding(body: dict[str, Any]) -> dict[str, Any]:
    """Record a finding on one result, linked to it (AC-32.1, AC-32.2). Instructors: their
    sections' CLOs; Directors with manage scope: courses, CLOs, PLOs and the program, live or
    finalized. Administrators read findings but do not write them."""
    with engine().begin() as conn:
        t = findings.target(conn, body)
        if not _may_write(conn, t):
            raise Forbidden("You cannot record findings on this result.")
        if t.level in ("course", "clo"):
            assert t.course_id is not None and t.term_id is not None
            scope = {
                "term": t.term_id,
                "sessions": bool(t.with_sessions),
                "basis": "official" if t.result_status == "finalized" else "preliminary",
            }
            t = replace(
                t, full_detail_only=possibly_hidden_result(conn, t.course_id, t.clo_id, scope)
            )
        return {"id": findings.create(conn, _ctx(), t, body["body"])}


@blp.route("/findings/<int:finding_id>", methods=["PATCH"])
@blp.arguments(FindingUpdate)
@blp.response(200, Finding)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("session.read")
def update_finding(body: dict[str, Any], finding_id: int) -> dict[str, Any]:
    """The author rewrites the finding; its link is unchanged (AC-32.2). Rewriting clears
    "needs review" (D-103 – D-105)."""
    with engine().begin() as conn:
        if findings.author_of(conn, finding_id) != g.principal.user_id:
            raise Forbidden("Only the finding's author can change it.")
        if not _may_write(conn, findings.target_of(conn, finding_id)):
            raise Forbidden("You can no longer record findings on this result.")
        findings.update(conn, _ctx(), finding_id, if_match(), body["body"])
    with engine().connect() as conn:
        return next(f for f in findings.mine(conn, g.principal.user_id) if f["id"] == finding_id)


# --- Export (US-33; R-06) ---------------------------------------------------------------------


def _package(
    conn: Connection, program_id: int, query: dict[str, Any]
) -> tuple[str, dict[str, Any], dict[str, bytes]]:
    """The package for the caller: from a finalized report, or the current preliminary
    results for a period. Built from the report as the caller receives it (AC-31.4)."""
    now = datetime.now(UTC)
    if query.get("snapshot"):
        if snapshots.list_program(conn, query["snapshot"]) != program_id:
            raise NotFound("The finalized report does not exist.")
        found, filtered = snapshot_view(conn, query["snapshot"])
        recorded = found["manifest"]
        scope = snapshots.recorded_scope(recorded)
        period_name = str(found["period"])
        terms = [t["name"] for t in recorded["terms"]]
        meta: dict[str, Any] = {
            "preliminary": False,
            "finalized_at": found["finalized_at"],
            "finalized_by": found["finalized_by"],
            "reissued": found["reissued"],
        }
        own = findings.for_snapshot(conn, int(query["snapshot"]), None)
        # Course and CLO findings on the same official course results this report contains:
        # official, the same sessions setting, and the revision of the course's results in it
        # (D-134; REV-043 I9-003).
        same = snapshots.course_revisions(conn, recorded)
        basis = "official"
        stamp = found["finalized_at"].strftime("%Y%m%d")
        source = "finalized"
    elif query.get("period"):
        scope = snapshots.period_scope(conn, query["period"])
        filtered = period_view(conn, program_id, scope)
        period_name = scope.name
        terms = snapshots.term_names(conn, scope.terms)
        meta = {"preliminary": True}
        own = findings.for_program(
            conn, program_id, scope.term_id, scope.sessions, "preliminary", None
        )
        if not _whole_sessions(conn, scope):
            own = []  # written on the report over all the term's sessions, not this period
        same = None
        basis = "preliminary"
        stamp = now.strftime("%Y%m%d")
        source = "preliminary"
    else:
        raise Invalid("Choose a finalized report or a period.")
    report = ProgramReport().dump(filtered)
    # Course and CLO findings of the report's courses for the term, where the caller is shown
    # the result they interpret (BR-R09).
    clos = {int(t["clo_id"]) for p in report["plos"] for t in p["trace"] if not t.get("suppressed")}
    courses = {
        int(t["course_id"]) for p in report["plos"] for t in p["trace"] if not t.get("suppressed")
    }
    # A live course report covers the term with none or all of its sessions. A period with
    # only some of them has no matching course report, so no course findings (REV-044 I9-005).
    # A viewer without full detail of a course never receives a finding whose result could
    # have been hidden from them when it was written (D-135; REV-044 I9-004).
    viewer = viewer_for(conn, sorted(courses))
    course_level = (
        [
            f
            for f in findings.courses_in_term(
                conn, sorted(courses), scope.term_id, scope.sessions, basis, None
            )
            if ((f["level"] == "course") or f["clo_id"] in clos)
            and (same is None or same.get(int(f["course_id"])) == f["link"]["as_of_revision_no"])
            and (viewer.full(int(f["course_id"])) or not f["full_detail_only"])
        ]
        if _whole_sessions(conn, scope)
        else []
    )
    meta.update(
        {
            "period": period_name,
            "terms": terms,
            "generated_at": now,
            "small_population": export.small_population(report),
        }
    )
    folder = f"{report['program']}_{snapshots.slug(period_name)}_{source}_{stamp}"
    return folder, meta, export.package(report, meta, own + course_level)


def _whole_sessions(conn: Connection, scope: snapshots.Period) -> bool:
    """Whether the period covers its term with none or all of its sessions, as a live course
    or program report does."""
    return set(scope.terms) == set(resolution.term_ids(conn, scope.term_id, scope.sessions))


def _export_program(program_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.program(conn, program_id)


@blp.route("/exports/programs/<int:program_id>/summary", methods=["GET"])
@blp.arguments(ExportQuery, location="query")
@blp.response(200, ExportSummary)
@requires("report.program.export", load=_export_program)
def export_summary(query: dict[str, Any], program_id: int) -> dict[str, Any]:
    """What the package will be: its name and labels, so the dialog can say before download
    that it is preliminary or for restricted distribution (UI design §13; AC-31.4)."""
    with engine().connect() as conn:
        folder, meta, files = _package(conn, program_id, query)
    return {
        "filename": f"{folder}.zip",
        "period": meta["period"],
        "preliminary": meta["preliminary"],
        "small_population": meta["small_population"],
        "files": sorted(files),
    }


@blp.route("/exports/programs/<int:program_id>", methods=["GET"])
@blp.arguments(ExportQuery, location="query")
@blp.response(200, {"format": "binary", "type": "string"}, content_type="application/zip")
@requires("report.program.export", load=_export_program)
def export_program(query: dict[str, Any], program_id: int) -> Response:
    """The export package (AC-33.1 – AC-33.3; R-06): a ZIP of a Markdown report and CSV files
    of PLO results, course-level CLO results, contributions, pooled distributions and
    findings, with the caller's visibility applied (AC-31.4)."""
    with engine().connect() as conn:
        folder, _, files = _package(conn, program_id, query)
    return Response(
        export.zipped(files, folder),
        mimetype="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{folder}.zip"',
            "Cache-Control": "no-store",
        },
    )
