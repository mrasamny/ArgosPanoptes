"""The assessment workflow API (US-27; AC-27.1 – AC-27.8; UI design §5, §6.8, §8; I-8).

Every operation resolves the unit's position from the path and is decided before the body is
parsed (AC-03.1). Finalizing is the exception that explains itself: a caller who sees the
unit in full detail learns why they cannot finalize it (UI design §8.2), and a course
pending assignment is refused with the missing assignment named, for everyone (AC-06.5).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from flask import g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate
from sqlalchemy import Connection

from argos.access.policy import authorize
from argos.api.common import actor, engine, protocol, request_id
from argos.api.security import requires
from argos.errors import Conflict, Forbidden, NotFound
from argos.findings import service as findings
from argos.ops import purge, status
from argos.sections import service as sections
from argos.workflow import service as workflow

blp = Blueprint(
    "workflow",
    __name__,
    url_prefix="/api/v1",
    description="Submit, return, finalize, reopen and reassign; the review queue and tasks",
)


def _unit(unit_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.unit_position(conn, unit_id)


def _assessment(unit_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return workflow.assessment_resource(conn, unit_id)


def _ctx() -> workflow.Context:
    return workflow.Context(actor(), request_id())


# --- Schemas ----------------------------------------------------------------------------------


class NoteBody(Schema):
    note = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=2000))


class CommentBody(Schema):
    comment = fields.String(required=True, validate=validate.Length(max=2000))


class ReasonBody(Schema):
    reason = fields.String(required=True, validate=validate.Length(max=2000))


class ReassignBody(Schema):
    user_id = fields.Integer(required=True)
    reason = fields.String(required=True, validate=validate.Length(max=2000))


class _Event(Schema):
    id = fields.Integer(required=True)
    cycle_no = fields.Integer(required=True)
    kind = fields.String(required=True, metadata={"description": "transition or reassignment"})
    from_status = fields.String(required=True)
    to_status = fields.String(required=True)
    occurred_at = fields.DateTime(required=True)
    comment = fields.String(allow_none=True, required=True)
    actor = fields.String(required=True)


class _Returned(Schema):
    comment = fields.String(allow_none=True, required=True)
    at = fields.DateTime(required=True)
    by = fields.String(required=True)


class _Reopened(Schema):
    reopened_at = fields.DateTime(allow_none=True, required=True)
    reason = fields.String(allow_none=True, required=True)
    by = fields.String(allow_none=True, required=True)


class WorkflowState(Schema):
    unit_id = fields.Integer(required=True)
    cycle_no = fields.Integer(required=True)
    status = fields.String(required=True)
    assignee = fields.String(allow_none=True, required=True)
    assignee_id = fields.Integer(allow_none=True, required=True)
    submitted_by = fields.String(allow_none=True, required=True)
    submitted_at = fields.DateTime(allow_none=True, required=True)
    submitted_note = fields.String(allow_none=True, required=True)
    finalized_by = fields.String(allow_none=True, required=True)
    finalized_at = fields.DateTime(allow_none=True, required=True)
    returned = fields.Nested(_Returned, allow_none=True, required=True)
    reopened = fields.Nested(_Reopened, allow_none=True, required=True)
    pending_assignment = fields.Boolean(required=True)
    fallback = fields.Boolean(
        required=True,
        metadata={"description": "No Director of the responsible program can finalize it"},
    )
    can_submit = fields.Boolean(required=True)
    can_return = fields.Boolean(required=True)
    can_finalize = fields.Boolean(required=True)
    finalize_note = fields.String(allow_none=True, required=True)
    can_reopen = fields.Boolean(required=True)
    can_reassign = fields.Boolean(required=True)
    history = fields.List(fields.Nested(_Event), required=True)


class QueueItem(Schema):
    unit_id = fields.Integer(required=True)
    label = fields.String(required=True)
    course_id = fields.Integer(required=True)
    course_title = fields.String(required=True)
    instructors = fields.List(fields.String(), required=True)
    submitted_by = fields.String(allow_none=True, required=True)
    submitted_by_you = fields.Boolean(required=True)
    submitted_at = fields.DateTime(allow_none=True, required=True)
    warnings = fields.Integer(required=True)
    can_finalize = fields.Boolean(required=True)
    finalize_note = fields.String(allow_none=True, required=True)
    fallback = fields.Boolean(required=True)


class QueueQuery(Schema):
    term = fields.Integer(
        load_default=None, metadata={"description": "A term; omitted: every term not closed"}
    )


class Task(Schema):
    kind = fields.String(required=True)
    text = fields.String(required=True)
    link = fields.String(required=True)
    unit_id = fields.Integer(allow_none=True, required=True)
    detail = fields.String(allow_none=True, required=True)
    due = fields.Date(allow_none=True, required=True)
    overdue = fields.Boolean(required=True)
    count = fields.Integer(allow_none=True, required=True)


class StatusResult(Schema):
    status = fields.String(required=True)


# --- Routes -----------------------------------------------------------------------------------


def _state(unit_id: int) -> dict[str, Any]:
    with engine().connect() as conn:
        return workflow.state(conn, g.principal, unit_id)


@blp.route("/units/<int:unit_id>/workflow", methods=["GET"])
@blp.response(200, WorkflowState)
@requires("section.evidence.view", load=_unit)
def get_workflow(unit_id: int) -> dict[str, Any]:
    """The unit's status, history and the actions open to the caller (AC-27.1)."""
    return _state(unit_id)


@blp.route("/units/<int:unit_id>/submit", methods=["POST"])
@blp.arguments(NoteBody)
@blp.response(200, WorkflowState)
@requires("assessment.submit", load=_unit)
def submit(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Submit for review (AC-27.2). Refused while the checklist has a blocking item."""
    with engine().begin() as conn:
        workflow.submit(conn, _ctx(), unit_id, body.get("note"))
    return _state(unit_id)


@blp.route("/units/<int:unit_id>/return", methods=["POST"])
@blp.arguments(CommentBody)
@blp.response(200, WorkflowState)
@requires("assessment.return", load=_assessment)
def return_for_revision(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Return for revision with a comment (AC-27.2)."""
    with engine().begin() as conn:
        workflow.return_for_revision(conn, _ctx(), unit_id, body["comment"])
    return _state(unit_id)


@blp.route("/units/<int:unit_id>/finalize", methods=["POST"])
@blp.response(200, WorkflowState)
@requires("assessment.finalize.request", load=_unit)
def finalize(unit_id: int) -> dict[str, Any]:
    """Finalize (BR-R15; AC-27.3, AC-27.8). A course pending assignment is refused for
    everyone, naming the missing assignment (AC-06.5)."""
    with engine().connect() as conn:
        resource = workflow.assessment_resource(conn, unit_id)
        if resource is None:
            raise NotFound("The section does not exist.")
        if resource.section.responsible_program is None:
            raise Conflict(workflow.PENDING_MESSAGE)
        status = workflow.cycle(conn, unit_id).status
        if status == "submitted" and not authorize(g.principal, "assessment.finalize", resource):
            note = workflow.finalize_note(conn, g.principal, resource, status)
            raise Forbidden(note or "You do not have permission for this action.")
    workflow.finalize(engine(), _ctx(), unit_id)
    return _state(unit_id)


@blp.route("/units/<int:unit_id>/reopen", methods=["POST"])
@blp.arguments(ReasonBody)
@blp.response(200, WorkflowState)
@requires("assessment.reopen", load=_unit)
def reopen(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Reopen with a reason; the finalized results stay official until it is finalized
    again (AC-27.4; D-103 (a))."""
    with engine().begin() as conn:
        workflow.reopen(conn, _ctx(), unit_id, body["reason"])
    return _state(unit_id)


@blp.route("/units/<int:unit_id>/reassign", methods=["POST"])
@blp.arguments(ReassignBody)
@blp.response(200, WorkflowState)
@requires("assessment.reassign", load=_unit)
def reassign(body: dict[str, Any], unit_id: int) -> dict[str, Any]:
    """Reassign to another person, or to oneself, with a reason (AC-27.6)."""
    with engine().begin() as conn:
        workflow.reassign(conn, _ctx(), unit_id, body["user_id"], body["reason"])
    return _state(unit_id)


@blp.route("/assessments/review", methods=["GET"])
@blp.arguments(QueueQuery, location="query")
@blp.response(200, QueueItem(many=True))
@requires("assessment.queue")
def review_queue(query: dict[str, Any]) -> list[dict[str, Any]]:
    """The review queue for a term with its sessions, or for every open term (UI design
    §8.1)."""
    with engine().connect() as conn:
        return workflow.queue(conn, g.principal, query.get("term"))


@blp.route("/tasks", methods=["GET"])
@blp.response(200, Task(many=True))
@requires("workflow.tasks")
def my_tasks() -> list[dict[str, Any]]:
    """The caller's pending actions (AC-27.7; UI design §5)."""
    with engine().connect() as conn:
        out = workflow.tasks(conn, g.principal, datetime.now(UTC).date())
        # Findings whose text a correction removed (D-103 – D-105): their author rewrites them.
        flagged = findings.needing_review(conn, g.principal.user_id)
        if flagged:
            out.append(
                {
                    "kind": "findings_review",
                    "text": f"{flagged} {'finding needs' if flagged == 1 else 'findings need'}"
                    " review after a correction",
                    "link": "/findings",
                    "unit_id": None,
                    "detail": None,
                    "due": None,
                    "overdue": False,
                    "count": flagged,
                }
            )
        out.extend(_operations_tasks(conn))
        return out


@blp.route("/notices", methods=["GET"])
@blp.response(200, Task(many=True))
@requires("workflow.tasks")
def my_notices() -> list[dict[str, Any]]:
    """The banners under the header (UI design §4.1): the caller's corrections not yet
    recorded, and system notices for Administrators. A subset of the task list that every
    screen can ask for cheaply."""
    with engine().connect() as conn:
        return _operations_tasks(conn)


CORRECTION_TEXT = {
    purge.AWAITING_RECEIPT: "The section is hidden from all results. The correction is protected"
    " once the off-server copy is confirmed, normally within 15 minutes.",
    purge.AWAITING_LOCAL_WRITE: "The section is hidden from all results. The correction could"
    " not be recorded on this server yet; an Administrator has been alerted.",
}
"""UI design §7.5: the text for each state the server reports."""


def _operations_tasks(conn: Connection) -> list[dict[str, Any]]:
    """Corrections not yet recorded, for their submitter and Administrators; system alerts,
    for Administrators (UI design §5.3, §7.5). The task list is the only notification
    channel (AC-27.7)."""
    principal = g.principal
    out = []
    for c in purge.pending(conn, protocol()):
        if c["requested_by"] != principal.user_id and not principal.is_administrator:
            continue
        out.append(
            {
                "kind": "correction",
                "text": f"{c['label']} ({c['term_name']}): correction not yet recorded",
                "link": f"/assessments/{c['unit_id']}",
                "unit_id": c["unit_id"],
                "detail": CORRECTION_TEXT[c["state"]],
                "due": None,
                "overdue": bool(c["alert"]),
                "count": None,
            }
        )
    if principal.is_administrator:
        for alert in status.system(conn, protocol())["alerts"]:
            out.append(
                {
                    "kind": "system_alert",
                    "text": alert,
                    "link": "/admin/system",
                    "unit_id": None,
                    "detail": None,
                    "due": None,
                    "overdue": True,
                    "count": None,
                }
            )
    return out
