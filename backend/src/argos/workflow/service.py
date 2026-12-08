"""The section assessment workflow (US-27; WKF-001 – WKF-007; BR-R15; UI design §6.8, §8).

Statuses (AC-27.1): not started → in progress → submitted → returned | finalized; not
required (I-4). Every transition is an `assessment_event` and an audit event. Reasons and
comments are the unit's own text (database design §7.3): the audit records the change, never
the text.

- **Submit** (AC-27.2): the unit's instructors, or the user it was reassigned to; refused
  while the checklist has a blocking item ("no evidence").
- **Return** (AC-27.2): a Director of the responsible program, with a comment.
- **Finalize** (BR-R15; AC-27.3, AC-27.8): a Director of the responsible program who did not
  submit it; an Administrator only when no such Director can act. Refused for everyone while
  the course is pending assignment (AC-06.5). Stamps the revision clock (ADR-013), the as-of
  point official results read.
- **Reopen** (AC-27.4): a Director of the responsible program or an Administrator, with a
  reason. The finalized cycle is kept; cycle n + 1 starts in progress, and official results
  keep using cycle n until it is finalized again (D-103 (a)).
- **Reassign** (AC-27.6): with a reason; the assessment becomes the assignee's to submit.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import Connection, Engine, bindparam, text

from argos.access import positions as program_positions
from argos.access import service as access_service
from argos.access.model import AssessmentResource, Principal, SectionResource
from argos.access.policy import authorize
from argos.access.scope import covers
from argos.audit import service as audit
from argos.db.revision import versioning
from argos.errors import Conflict, Invalid, NotFound
from argos.evidence import purge
from argos.mapping import service as mapping
from argos.sections import service as sections

COMMENT_LIMIT = 2000

PENDING_MESSAGE = (
    "This course has no responsible program yet, so none of its sections can be finalized."
    " An Administrator must assign a responsible program first."
)


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


# --- Reading the current cycle ---------------------------------------------------------------


def cycle(conn: Connection, unit_id: int, *, lock: bool = False) -> Any:
    """The unit's current (latest) assessment cycle."""
    row = conn.execute(
        text(
            "SELECT id, cycle_no, status, responsible_instructor_id, submitted_by, submitted_at,"  # noqa: S608
            " finalized_by, finalized_at, finalized_revision_no FROM unit_assessment"
            " WHERE reporting_unit_id = :u ORDER BY cycle_no DESC LIMIT 1"
            + (" FOR UPDATE" if lock else "")
        ),
        {"u": unit_id},
    ).one_or_none()
    if row is None:
        raise NotFound("The section does not exist.")
    return row


def assessment_resource(conn: Connection, unit_id: int) -> AssessmentResource | None:
    """The unit's position and current cycle, for the finalize rule (BR-R15)."""
    position = sections.unit_position(conn, unit_id)
    if position is None:
        return None
    current = cycle(conn, unit_id)
    submitted_by = None if current.submitted_by is None else int(current.submitted_by)
    others = False
    if position.responsible_program is not None:
        directors = access_service.managing_directors(conn, position.responsible_program)
        others = bool(directors - {submitted_by})
    return AssessmentResource(position, submitted_by, others)


def _program_code(conn: Connection, position: SectionResource) -> str:
    program = position.responsible_program
    if program is None:
        return ""
    return str(
        conn.execute(
            text("SELECT code FROM program WHERE id = :p"), {"p": program.program_id}
        ).scalar_one()
    )


def finalize_note(
    conn: Connection, principal: Principal, resource: AssessmentResource, status: str
) -> str | None:
    """Why the caller cannot finalize, in words (UI design §8.2: "absent, with an
    explanation"); None when they can, or when the question does not arise."""
    if status != "submitted":
        return None
    if resource.section.responsible_program is None:
        return PENDING_MESSAGE
    if authorize(principal, "assessment.finalize", resource):
        return None
    program = _program_code(conn, resource.section)
    if principal.user_id == resource.submitted_by:
        return (
            f"You submitted this assessment, so another Director of {program} or, if none"
            " can act, an Administrator must finalize it."
        )
    if principal.is_administrator:
        return (
            f"A Director of {program} can finalize this assessment. An Administrator finalizes"
            " only when no Director of the program can act."
        )
    return f"Only a Director of {program}, the course's responsible program, can finalize it."


def _text(value: str | None, label: str, *, required: bool) -> str | None:
    value = (value or "").strip()
    if not value:
        if required:
            raise Invalid(f"{label} is required.")
        return None
    if len(value) > COMMENT_LIMIT:
        raise Invalid(f"{label} has at most {COMMENT_LIMIT} characters.")
    return value


def _event(
    conn: Connection,
    assessment_id: int,
    actor: int | None,
    from_status: str,
    to_status: str,
    comment: str | None,
    kind: str = "transition",
) -> None:
    conn.execute(
        text(
            "INSERT INTO assessment_event (unit_assessment_id, event_kind, from_status, to_status,"
            " actor_id, occurred_at, comment) VALUES (:a, :k, :f, :t, :u, UTC_TIMESTAMP(6), :c)"
        ),
        {"a": assessment_id, "k": kind, "f": from_status, "t": to_status, "u": actor, "c": comment},
    )


def _audit(conn: Connection, ctx: Context, action: str, row: Any, unit_id: int, **kw: Any) -> None:
    audit.write(
        conn,
        actor=ctx.actor,
        action=action,
        entity_type="unit_assessment",
        entity_id=int(row.id),
        request_id=ctx.request_id,
        reporting_unit_id=unit_id,
        **kw,
    )


# --- Transitions -----------------------------------------------------------------------------


def submit(conn: Connection, ctx: Context, unit_id: int, note: str | None) -> str:
    """Submit for review (AC-27.2; UI design §6.8). The note to the Director is optional."""
    row = cycle(conn, unit_id, lock=True)
    if row.status not in ("not_started", "in_progress", "returned"):
        raise Conflict(
            "Only an assessment in progress or returned for revision can be submitted."
            if row.status != "not_required"
            else "This section's assessment is marked not required."
        )
    purge.require_not_held(conn, unit_id)
    blocking = [i for i in mapping.checklist(conn, unit_id) if i["severity"] == "blocking"]
    if blocking:
        raise Conflict(" ".join(i["message"] for i in blocking))
    text_ = _text(note, "A note", required=False)
    conn.execute(
        text(
            "UPDATE unit_assessment SET status = 'submitted', submitted_by = :u,"
            " submitted_at = UTC_TIMESTAMP(6), row_version = row_version + 1 WHERE id = :i"
        ),
        {"u": ctx.actor.user_id, "i": row.id},
    )
    _event(conn, int(row.id), ctx.actor.user_id, row.status, "submitted", text_)
    _audit(
        conn,
        ctx,
        "assessment_submitted",
        row,
        unit_id,
        previous={"status": row.status},
        new={"status": "submitted"},
    )
    return "submitted"


def return_for_revision(conn: Connection, ctx: Context, unit_id: int, comment: str) -> str:
    """Return with a comment (AC-27.2): the instructor sees it on their task and banner."""
    row = cycle(conn, unit_id, lock=True)
    if row.status != "submitted":
        raise Conflict("Only a submitted assessment can be returned.")
    text_ = _text(comment, "A comment saying what needs to change", required=True)
    conn.execute(
        text(
            "UPDATE unit_assessment SET status = 'returned', row_version = row_version + 1"
            " WHERE id = :i"
        ),
        {"i": row.id},
    )
    _event(conn, int(row.id), ctx.actor.user_id, "submitted", "returned", text_)
    _audit(
        conn,
        ctx,
        "assessment_returned",
        row,
        unit_id,
        previous={"status": "submitted"},
        new={"status": "returned"},
    )
    return "returned"


def finalize(engine: Engine, ctx: Context, unit_id: int) -> int:
    """Finalize under the revision clock (ADR-013): the stamped revision is the as-of point
    official results read (BR-R05). Returns it. The caller has checked authority."""
    with versioning(engine, "finalize", ctx.actor.user_id) as rev:
        conn = rev.connection
        row = cycle(conn, unit_id, lock=True)
        if row.status != "submitted":
            raise Conflict("Only a submitted assessment can be finalized.")
        conn.execute(
            text(
                "UPDATE unit_assessment SET status = 'finalized', finalized_by = :u,"
                " finalized_at = UTC_TIMESTAMP(6), finalized_revision_no = :r,"
                " row_version = row_version + 1 WHERE id = :i"
            ),
            {"u": ctx.actor.user_id, "r": rev.revision_no, "i": row.id},
        )
        _event(conn, int(row.id), ctx.actor.user_id, "submitted", "finalized", None)
        _audit(
            conn,
            ctx,
            "assessment_finalized",
            row,
            unit_id,
            previous={"status": "submitted"},
            new={"status": "finalized", "finalized_revision_no": rev.revision_no},
        )
        return rev.revision_no


def reopen(conn: Connection, ctx: Context, unit_id: int, reason: str) -> int:
    """Reopen with a reason (AC-27.4): cycle n keeps its finalized results; cycle n + 1 starts
    in progress for the same assignee. Returns the new cycle number."""
    row = cycle(conn, unit_id, lock=True)
    if row.status != "finalized":
        raise Conflict("Only a finalized assessment can be reopened.")
    text_ = _text(reason, "A reason", required=True)
    conn.execute(
        text(
            "UPDATE unit_assessment SET reopened_by = :u, reopened_at = UTC_TIMESTAMP(6),"
            " reopen_reason = :r WHERE id = :i"
        ),
        {"u": ctx.actor.user_id, "r": text_, "i": row.id},
    )
    new_no = int(row.cycle_no) + 1
    new_id = int(
        conn.execute(
            text(
                "INSERT INTO unit_assessment (reporting_unit_id, cycle_no, status,"
                " responsible_instructor_id) VALUES (:u, :n, 'in_progress', :a)"
            ),
            {"u": unit_id, "n": new_no, "a": row.responsible_instructor_id},
        ).lastrowid
    )
    _event(conn, new_id, ctx.actor.user_id, "finalized", "in_progress", text_)
    _audit(
        conn,
        ctx,
        "assessment_reopened",
        row,
        unit_id,
        previous={"status": "finalized", "cycle_no": int(row.cycle_no)},
        new={"status": "in_progress", "cycle_no": new_no},
    )
    return new_no


def reassign(conn: Connection, ctx: Context, unit_id: int, user_id: int, reason: str) -> None:
    """Reassign to another person, or to oneself, with a reason (AC-27.6). The assessment
    becomes theirs to work on and submit. A finalized assessment is reopened first."""
    row = cycle(conn, unit_id, lock=True)
    if row.status == "finalized":
        raise Conflict("A finalized assessment cannot be reassigned. Reopen it first.")
    status = conn.execute(
        text("SELECT status FROM user_account WHERE id = :u"), {"u": user_id}
    ).scalar_one_or_none()
    if status is None:
        raise Invalid("The person does not exist.")
    if status != "active":
        raise Invalid("The person's account is deactivated.")
    current = None if row.responsible_instructor_id is None else int(row.responsible_instructor_id)
    if current == user_id:
        raise Invalid("The assessment is already assigned to this person.")
    text_ = _text(reason, "A reason", required=True)
    conn.execute(
        text(
            "UPDATE unit_assessment SET responsible_instructor_id = :a,"
            " row_version = row_version + 1 WHERE id = :i"
        ),
        {"a": user_id, "i": row.id},
    )
    _event(conn, int(row.id), ctx.actor.user_id, row.status, row.status, text_, "reassignment")
    _audit(
        conn,
        ctx,
        "assessment_reassigned",
        row,
        unit_id,
        previous={"responsible_instructor_id": current},
        new={"responsible_instructor_id": user_id},
    )


# --- Reading: history, state, queue ----------------------------------------------------------


def history(conn: Connection, unit_id: int) -> list[dict[str, Any]]:
    """Every workflow event of every cycle, oldest first (UI design §8.2 "History")."""
    rows = conn.execute(
        text(
            "SELECT e.id, ua.cycle_no, e.event_kind, e.from_status, e.to_status, e.occurred_at,"
            " e.comment, u.display_name AS actor FROM assessment_event e"
            " JOIN unit_assessment ua ON ua.id = e.unit_assessment_id"
            " JOIN user_account u ON u.id = e.actor_id"
            " WHERE ua.reporting_unit_id = :u ORDER BY e.occurred_at, e.id"
        ),
        {"u": unit_id},
    ).all()
    return [
        {
            "id": int(r.id),
            "cycle_no": int(r.cycle_no),
            "kind": r.event_kind,
            "from_status": r.from_status,
            "to_status": r.to_status,
            "occurred_at": r.occurred_at,
            "comment": r.comment,
            "actor": r.actor,
        }
        for r in rows
    ]


def _last_comment(conn: Connection, assessment_id: int, to_status: str) -> Any:
    return conn.execute(
        text(
            "SELECT e.comment, e.occurred_at, u.display_name FROM assessment_event e"
            " JOIN user_account u ON u.id = e.actor_id"
            " WHERE e.unit_assessment_id = :a AND e.event_kind = 'transition'"
            " AND e.to_status = :t ORDER BY e.occurred_at DESC, e.id DESC LIMIT 1"
        ),
        {"a": assessment_id, "t": to_status},
    ).one_or_none()


def _name(conn: Connection, user_id: Any) -> str | None:
    if user_id is None:
        return None
    return conn.execute(
        text("SELECT display_name FROM user_account WHERE id = :u"), {"u": user_id}
    ).scalar_one_or_none()


def state(conn: Connection, principal: Principal, unit_id: int) -> dict[str, Any]:
    """The unit's workflow state for its workspace and review page, with what the caller
    may do and, where they cannot finalize, why."""
    resource = assessment_resource(conn, unit_id)
    if resource is None:
        raise NotFound("The section does not exist.")
    row = cycle(conn, unit_id)
    position = resource.section
    returned = _last_comment(conn, int(row.id), "returned") if row.status == "returned" else None
    reopened = None
    if int(row.cycle_no) > 1:
        previous = conn.execute(
            text(
                "SELECT reopened_at, reopen_reason, reopened_by FROM unit_assessment"
                " WHERE reporting_unit_id = :u AND cycle_no = :n"
            ),
            {"u": unit_id, "n": int(row.cycle_no) - 1},
        ).one()
        reopened = {
            "reopened_at": previous.reopened_at,
            "reason": previous.reopen_reason,
            "by": _name(conn, previous.reopened_by),
        }
    submitted_note = (
        _last_comment(conn, int(row.id), "submitted") if row.status == "submitted" else None
    )
    can_finalize = row.status == "submitted" and bool(
        authorize(principal, "assessment.finalize", resource)
    )
    return {
        "unit_id": unit_id,
        "cycle_no": int(row.cycle_no),
        "status": row.status,
        "assignee": _name(conn, row.responsible_instructor_id),
        "assignee_id": row.responsible_instructor_id,
        "submitted_by": _name(conn, row.submitted_by),
        "submitted_at": row.submitted_at,
        "submitted_note": None if submitted_note is None else submitted_note.comment,
        "finalized_by": _name(conn, row.finalized_by),
        "finalized_at": row.finalized_at,
        "returned": None
        if returned is None
        else {"comment": returned.comment, "at": returned.occurred_at, "by": returned.display_name},
        "reopened": reopened,
        "pending_assignment": position.responsible_program is None,
        "fallback": row.status == "submitted"
        and position.responsible_program is not None
        and not resource.other_directors,
        "can_submit": row.status in ("not_started", "in_progress", "returned")
        and bool(authorize(principal, "assessment.submit", position)),
        "can_return": row.status == "submitted"
        and bool(authorize(principal, "assessment.return", resource)),
        "can_finalize": can_finalize,
        "finalize_note": finalize_note(conn, principal, resource, row.status),
        "can_reopen": row.status == "finalized"
        and bool(authorize(principal, "assessment.reopen", position)),
        "can_reassign": row.status != "finalized"
        and bool(authorize(principal, "assessment.reassign", position)),
        "history": history(conn, unit_id),
    }


_UNITS = (
    "SELECT ru.id, ru.term_id, ru.course_id, co.subject, co.number, co.title AS course_title,"
    " s.section_number, g.label AS group_label, t.name AS term_name, t.status AS term_status,"
    " t.submission_deadline, ua.id AS assessment_id, ua.status, ua.submitted_by,"
    " ua.submitted_at, ua.responsible_instructor_id, ua.cycle_no"
    " FROM reporting_unit ru JOIN course co ON co.id = ru.course_id"
    " JOIN term t ON t.id = ru.term_id"
    " LEFT JOIN section s ON s.id = ru.section_id"
    " LEFT JOIN section_group g ON g.id = ru.section_group_id"
    " JOIN unit_assessment ua ON ua.reporting_unit_id = ru.id AND ua.cycle_no = ("
    "  SELECT MAX(x.cycle_no) FROM unit_assessment x WHERE x.reporting_unit_id = ru.id)"
)


def _label(r: Any) -> str:
    course = f"{r.subject} {r.number}"
    return (
        f"{course}-{r.section_number}"
        if r.section_number is not None
        else f"{course} {r.group_label}"
    )


def _instructor_names(conn: Connection, unit_ids: list[int]) -> dict[int, list[str]]:
    if not unit_ids:
        return {}
    out: dict[int, list[str]] = {}
    for r in conn.execute(
        text(
            "SELECT DISTINCT ru.id AS unit_id, u.display_name FROM reporting_unit ru"
            " JOIN section s ON s.id = ru.section_id OR s.section_group_id = ru.section_group_id"
            " JOIN section_instructor si ON si.section_id = s.id"
            " JOIN user_account u ON u.id = si.user_id WHERE ru.id IN :ids"
            " ORDER BY u.display_name"
        ).bindparams(bindparam("ids", expanding=True)),
        {"ids": unit_ids},
    ).all():
        out.setdefault(int(r.unit_id), []).append(r.display_name)
    return out


def queue(conn: Connection, principal: Principal, term_id: int | None) -> list[dict[str, Any]]:
    """The review queue (UI design §8.1): submitted assessments of a term and its sessions,
    or of every term not closed, that the caller may return or finalize, and those they
    submitted themselves, with why they cannot finalize them (AC-27.3)."""
    scope = (
        " WHERE t.status <> 'closed'"
        if term_id is None
        else " WHERE ru.term_id IN (SELECT id FROM term WHERE id = :t OR parent_term_id = :t)"
    )
    rows = conn.execute(
        text(
            _UNITS
            + scope
            + " AND ua.status = 'submitted' ORDER BY ua.submitted_at, co.subject, co.number"
        ),
        {"t": term_id},
    ).all()
    names = _instructor_names(conn, [int(r.id) for r in rows])
    out = []
    for r in rows:
        resource = assessment_resource(conn, int(r.id))
        assert resource is not None
        may_return = bool(authorize(principal, "assessment.return", resource))
        may_finalize = bool(authorize(principal, "assessment.finalize", resource))
        if not (may_return or may_finalize or principal.is_administrator):
            continue
        warnings = sum(1 for i in mapping.checklist(conn, int(r.id)) if i["severity"] == "warning")
        out.append(
            {
                "unit_id": int(r.id),
                "label": _label(r),
                "course_id": int(r.course_id),
                "course_title": r.course_title,
                "instructors": names.get(int(r.id), []),
                "submitted_by": _name(conn, r.submitted_by),
                "submitted_by_you": r.submitted_by == principal.user_id,
                "submitted_at": r.submitted_at,
                "warnings": warnings,
                "can_finalize": may_finalize,
                "finalize_note": finalize_note(conn, principal, resource, "submitted"),
                "fallback": resource.section.responsible_program is not None
                and not resource.other_directors,
            }
        )
    return out


# --- Task list (AC-27.7; UI design §5) --------------------------------------------------------


def _task(kind: str, text_: str, link: str, **kw: Any) -> dict[str, Any]:
    return {
        "kind": kind,
        "text": text_,
        "link": link,
        "unit_id": None,
        "detail": None,
        "due": None,
        "overdue": False,
        "count": None,
        **kw,
    }


def tasks(conn: Connection, principal: Principal, today: date) -> list[dict[str, Any]]:
    """The caller's pending actions, merged across their roles (UI design §5). Only terms
    that are not closed contribute. There are no email notifications (AC-27.7)."""
    out: list[dict[str, Any]] = []
    rows = conn.execute(
        text(_UNITS + " WHERE t.status <> 'closed' ORDER BY t.start_date, co.subject, co.number")
    ).all()
    positions = {int(r.id): sections.unit_position(conn, int(r.id)) for r in rows}

    # Instructor: assessments to start, continue or revise.
    for r in rows:
        position = positions[int(r.id)]
        if position is None or principal.user_id not in position.writers:
            continue
        if r.status not in ("not_started", "in_progress", "returned"):
            continue
        deadline = r.submission_deadline
        overdue = deadline is not None and deadline < today
        if r.status == "returned":
            last = _last_comment(conn, int(r.assessment_id), "returned")
            first_line = (last.comment or "").splitlines()[0] if last and last.comment else None
            out.append(
                _task(
                    "returned",
                    f"{_label(r)}: returned for revision",
                    f"/assessments/{int(r.id)}",
                    unit_id=int(r.id),
                    detail=first_line,
                    due=deadline,
                    overdue=overdue,
                )
            )
        else:
            reopened = int(r.cycle_no) > 1
            verb = (
                "Not started"
                if r.status == "not_started"
                else ("Reopened" if reopened else "In progress")
            )
            out.append(
                _task(
                    r.status,
                    f"{_label(r)}: {verb.lower()}",
                    f"/assessments/{int(r.id)}",
                    unit_id=int(r.id),
                    due=deadline,
                    overdue=overdue,
                )
            )

    # Directors and Administrators: submitted assessments they can finalize.
    reviewable = []
    fallback = []
    for r in rows:
        if r.status != "submitted":
            continue
        resource = assessment_resource(conn, int(r.id))
        if resource is None or not authorize(principal, "assessment.finalize", resource):
            continue
        if _responsible_director(principal, resource.section):
            reviewable.append(r)
        else:
            fallback.append(r)
    if reviewable:
        n = len(reviewable)
        out.append(
            _task(
                "review",
                f"{n} {'section' if n == 1 else 'sections'} submitted for review",
                "/assessments/review",
                count=n,
            )
        )
    if fallback:
        n = len(fallback)
        out.append(
            _task(
                "fallback",
                f"{n} {'section needs' if n == 1 else 'sections need'}"
                " Administrator review (no Director of the responsible program"
                " can act)",
                "/assessments/review",
                count=n,
            )
        )

    # Directors with manage scope: mappings needing confirmation and unstaffed sections.
    managed = [
        int(p.id)
        for p in conn.execute(text("SELECT id FROM program WHERE status = 'active'"))
        if _manages(principal, program_positions.program(conn, int(p.id)))
    ]
    if managed:
        n = int(
            conn.execute(
                text(
                    "SELECT COUNT(DISTINCT m.id) FROM clo_plo_mapping m WHERE m.program_id IN :p"
                    " AND (SELECT x.confirmation FROM clo_plo_mapping_version x"
                    "  WHERE x.mapping_id = m.id ORDER BY x.version_no DESC LIMIT 1)"
                    " = 'needs_confirmation'"
                ).bindparams(bindparam("p", expanding=True)),
                {"p": managed},
            ).scalar_one()
        )
        if n:
            out.append(
                _task(
                    "confirmations",
                    f"{n} {'mapping needs' if n == 1 else 'mappings need'} confirmation",
                    "/curriculum/confirmations",
                    count=n,
                )
            )
    unstaffed = [
        r
        for r in rows
        if r.status != "not_required"
        and positions[int(r.id)] is not None
        and not positions[int(r.id)].readers  # type: ignore[union-attr]
        and any(
            covers(principal, p, "director")
            for p in positions[int(r.id)].curriculum_programs  # type: ignore[union-attr]
        )
    ]
    if unstaffed:
        n = len(unstaffed)
        out.append(
            _task(
                "unstaffed",
                f"{n} {'section has' if n == 1 else 'sections have'} no instructor assigned",
                "/sections",
                count=n,
            )
        )

    # Administrators: courses pending responsible-program assignment (AC-06.5).
    if principal.is_administrator:
        pending = conn.execute(
            text(
                "SELECT DISTINCT co.id, co.subject, co.number FROM course co"
                " JOIN program_course pc ON pc.course_id = co.id"
                " WHERE co.responsible_program_id IS NULL ORDER BY co.subject, co.number"
            )
        ).all()
        if pending:
            listed = ", ".join(f"{c.subject} {c.number}" for c in pending[:5])
            more = "" if len(pending) <= 5 else f" and {len(pending) - 5} more"
            n = len(pending)
            out.append(
                _task(
                    "pending_assignment",
                    f"{n} {'course' if n == 1 else 'courses'}"
                    " pending responsible-program assignment",
                    "/curriculum/courses",
                    count=n,
                    detail=listed + more,
                )
            )
    return out


def _manages(principal: Principal, program: Any) -> bool:
    return program is not None and covers(principal, program, "director")


def _responsible_director(principal: Principal, section: SectionResource) -> bool:
    program = section.responsible_program
    return program is not None and covers(principal, program, "director")


def units_status(conn: Connection, unit_ids: list[int]) -> dict[int, str]:
    if not unit_ids:
        return {}
    return {
        int(r.id): r.status
        for r in conn.execute(
            text(_UNITS + " WHERE ru.id IN :ids").bindparams(bindparam("ids", expanding=True)),
            {"ids": unit_ids},
        ).all()
    }


# --- The BR-R08 purge (database design §7.2, §7.3) ------------------------------------------


def clear_unit_text(conn: Connection, unit_id: int) -> None:
    """Inside the purge transaction: clear the unit's own reasons and comments, which could
    quote its statistics (REV-020 DB-001-02). The finalized cycles' triggers allow this only
    while the purge guard is present. The events themselves, and their audit records, stay."""
    conn.execute(
        text(
            "UPDATE assessment_event e JOIN unit_assessment ua ON ua.id = e.unit_assessment_id"
            " SET e.comment = NULL WHERE ua.reporting_unit_id = :u AND e.comment IS NOT NULL"
        ),
        {"u": unit_id},
    )
    conn.execute(
        text(
            "UPDATE unit_assessment SET status_reason = NULL, reopen_reason = NULL"
            " WHERE reporting_unit_id = :u"
            " AND (status_reason IS NOT NULL OR reopen_reason IS NOT NULL)"
        ),
        {"u": unit_id},
    )
