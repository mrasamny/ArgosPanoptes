"""Findings (US-32; AC-32.1 – AC-32.4; database design §5.10).

A finding is an author's interpretation of one result, kept with what it interprets
(AC-32.2):

- on a **finalized program report**, the snapshot (and its period);
- on any other result, its scope (section and CLO, course, CLO, PLO or program, with the term
  and whether the report included its sessions), the basis it was read on (`result_status`)
  and **the revision that report read at**: for official results, the latest finalization
  among its units (`reporting.reports.report_revision`); for preliminary results, the current
  revision (REV-043 I9-002). Versions are append-only, so the result as it was can be
  recomputed at that revision.

A finding is listed and exported only with results of its own basis and scope (REV-043
I9-001), so a finding on an official result never appears beside a preliminary one, whose
visibility can differ.

The link is fixed when the finding is written: editing the text does not move it.

Findings are free text (database design §7.3). The forms warn against student information
and small-section statistics (AC-32.4); the audit records what changed, never the text.
A correction under the small-population rule (I-10) deletes findings on the section and
replaces the text of findings that cover it with a fixed notice, flagging them
`needs_review` (D-103 – D-105); rewriting such a finding clears the flag.

Authority (who may write, who may read) is decided by the API with `access.policy`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, bindparam, text

from argos.audit import service as audit
from argos.db.revision import current_revision
from argos.db.rows import lock_version
from argos.errors import Forbidden, Invalid, NotFound
from argos.reporting import reports
from argos.resolution import service as resolution

BODY_LIMIT = 4000
LEVELS = ("section_clo", "course", "clo", "plo", "program")
BASES = {"official": "finalized", "preliminary": "preliminary"}

CLEARED_NOTICE = (
    "This finding's text was removed because evidence it covered was removed under BR-R08."
    " Please rewrite it."
)
"""The fixed notice the purge writes (D-105); kept here so the screens can recognize it."""


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


@dataclass(frozen=True)
class Target:
    """The result a finding interprets, with every scope column it sets."""

    level: str
    result_status: str
    unit_id: int | None = None
    course_id: int | None = None
    clo_id: int | None = None
    plo_id: int | None = None
    program_id: int | None = None
    term_id: int | None = None
    period_id: int | None = None
    snapshot_id: int | None = None
    with_sessions: bool | None = None
    full_detail_only: bool | None = None
    """Course and CLO findings: the interpreted result could be hidden from a viewer without
    full detail, so the finding is shown only to full-detail viewers (D-135)."""
    revision: int | None = None
    """The revision the interpreted report read at (AC-32.2)."""


# --- Resolving what a finding is about --------------------------------------------------------


def _one(conn: Connection, sql: str, value: int, missing: str) -> Any:
    row = conn.execute(text(sql), {"v": value}).one_or_none()
    if row is None:
        raise NotFound(missing)
    return row


def _base_term(conn: Connection, term_id: int | None) -> int:
    if term_id is None:
        raise Invalid("Choose the term the result is for.")
    row = _one(
        conn,
        "SELECT id, parent_term_id FROM term WHERE id = :v",
        term_id,
        "The term does not exist.",
    )
    if row.parent_term_id is not None:
        raise Invalid("A finding is recorded for a term, not one of its sessions.")
    return int(row.id)


def _status(basis: str | None) -> str:
    if basis not in BASES:
        raise Invalid("State whether the result is official or preliminary.")
    return BASES[basis]


def _basis(status: str) -> str:
    return "official" if status == "finalized" else "preliminary"


def _snapshot(conn: Connection, snapshot_id: int) -> Any:
    return _one(
        conn,
        "SELECT id, program_id, period_id, report_model FROM program_report_snapshot WHERE id = :v",
        snapshot_id,
        "The finalized report does not exist.",
    )


def target(conn: Connection, data: dict[str, Any]) -> Target:
    """Validate what the finding is about and fill in its scope (AC-32.1, AC-32.2)."""
    level = data.get("level")
    if level not in LEVELS:
        raise Invalid("A finding is about a section's CLO, a course, a CLO, a PLO or a program.")
    if level == "section_clo":
        unit = _one(
            conn,
            "SELECT id, course_id, term_id FROM reporting_unit WHERE id = :v",
            data.get("unit_id") or 0,
            "The section does not exist.",
        )
        clo = _one(
            conn,
            "SELECT id, course_id FROM clo WHERE id = :v",
            data.get("clo_id") or 0,
            "The CLO does not exist.",
        )
        if int(clo.course_id) != int(unit.course_id):
            raise Invalid("The CLO is not one of the section's course's CLOs.")
        status = _status(data.get("basis"))
        one = resolution.one_unit(conn, int(unit.id), _basis(status))
        return Target(
            level,
            status,
            unit_id=int(unit.id),
            course_id=int(unit.course_id),
            clo_id=int(clo.id),
            term_id=int(unit.term_id),
            revision=reports.report_revision(conn, [] if one is None else [one]),
        )
    if level in ("course", "clo"):
        if level == "clo":
            clo = _one(
                conn,
                "SELECT id, course_id FROM clo WHERE id = :v",
                data.get("clo_id") or 0,
                "The CLO does not exist.",
            )
            course_id, clo_id = int(clo.course_id), int(clo.id)
        else:
            course_id = int(
                _one(
                    conn,
                    "SELECT id FROM course WHERE id = :v",
                    data.get("course_id") or 0,
                    "The course does not exist.",
                ).id
            )
            clo_id = None
        status = _status(data.get("basis"))
        term_id = _base_term(conn, data.get("term_id"))
        sessions = bool(data.get("sessions"))
        units = resolution.units(
            conn,
            resolution.term_ids(conn, term_id, sessions),
            _basis(status),
            course_ids=[course_id],
        )
        return Target(
            level,
            status,
            course_id=course_id,
            clo_id=clo_id,
            term_id=term_id,
            with_sessions=sessions,
            revision=reports.report_revision(conn, units),
        )
    # PLO or program: the live report for a term, or a finalized report (snapshot).
    if level == "plo":
        plo = _one(
            conn,
            "SELECT id, program_id FROM plo WHERE id = :v",
            data.get("plo_id") or 0,
            "The PLO does not exist.",
        )
        program_id, plo_id = int(plo.program_id), int(plo.id)
    else:
        program_id = int(
            _one(
                conn,
                "SELECT id FROM program WHERE id = :v",
                data.get("program_id") or 0,
                "The program does not exist.",
            ).id
        )
        plo_id = None
    if data.get("snapshot_id"):
        snap = _snapshot(conn, int(data["snapshot_id"]))
        if int(snap.program_id) != program_id:
            raise Invalid("The finalized report is another program's.")
        if (
            plo_id is not None
            and not conn.execute(
                text(
                    "SELECT JSON_CONTAINS(JSON_EXTRACT(report_model, '$.plos[*].plo_id'), :p)"
                    " FROM program_report_snapshot WHERE id = :s"
                ),
                {"p": str(plo_id), "s": int(snap.id)},
            ).scalar_one()
        ):
            raise Invalid("The PLO is not in the finalized report.")
        return Target(
            level,
            "finalized",
            plo_id=plo_id,
            program_id=program_id,
            period_id=int(snap.period_id),
            snapshot_id=int(snap.id),
            revision=current_revision(conn),
        )
    status = _status(data.get("basis"))
    term_id = _base_term(conn, data.get("term_id"))
    sessions = bool(data.get("sessions"))
    model = reports.program_report(conn, program_id, term_id, sessions, _basis(status))
    return Target(
        level,
        status,
        plo_id=plo_id,
        program_id=program_id,
        term_id=term_id,
        with_sessions=sessions,
        revision=int(model["report_revision"]),
    )


def _body(value: str | None) -> str:
    value = (value or "").strip()
    if not value:
        raise Invalid("Write the finding.")
    if len(value) > BODY_LIMIT:
        raise Invalid(f"A finding has at most {BODY_LIMIT} characters.")
    return value


def _scope(t: Target) -> dict[str, Any]:
    """The audited description: what the finding is about, never its text (§5.11)."""
    return {
        k: v
        for k, v in {
            "level": t.level,
            "result_status": t.result_status,
            "reporting_unit_id": t.unit_id,
            "course_id": t.course_id,
            "clo_id": t.clo_id,
            "plo_id": t.plo_id,
            "program_id": t.program_id,
            "term_id": t.term_id,
            "with_sessions": t.with_sessions,
            "full_detail_only": t.full_detail_only,
            "period_id": t.period_id,
            "snapshot_id": t.snapshot_id,
        }.items()
        if v is not None
    }


# --- Writing ----------------------------------------------------------------------------------


def create(conn: Connection, ctx: Context, t: Target, body: str) -> int:
    """Record a finding linked to the result it interprets (AC-32.2)."""
    revision = current_revision(conn) if t.revision is None else t.revision
    result = conn.execute(
        text(
            "INSERT INTO finding (author_id, finding_level, reporting_unit_id, course_id, clo_id,"
            " plo_id, program_id, term_id, with_sessions, full_detail_only, period_id,"
            " snapshot_id, as_of_revision_no, result_status, body, needs_review, created_at,"
            " updated_at) VALUES (:a, :l, :u, :c, :clo, :plo, :p, :t, :ws, :fdo, :per, :s, :r,"
            " :st, :b, FALSE, UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))"
        ),
        {
            "a": ctx.actor.user_id,
            "l": t.level,
            "u": t.unit_id,
            "c": t.course_id,
            "clo": t.clo_id,
            "plo": t.plo_id,
            "p": t.program_id,
            "t": t.term_id,
            "ws": t.with_sessions,
            "fdo": t.full_detail_only,
            "per": t.period_id,
            "s": t.snapshot_id,
            "r": revision,
            "st": t.result_status,
            "b": _body(body),
        },
    )
    finding_id = int(result.lastrowid)
    audit.write(
        conn,
        actor=ctx.actor,
        action="finding_created",
        entity_type="finding",
        entity_id=finding_id,
        request_id=ctx.request_id,
        new={**_scope(t), "as_of_revision_no": revision},
    )
    return finding_id


def target_of(conn: Connection, finding_id: int) -> Target:
    row = conn.execute(text("SELECT * FROM finding WHERE id = :f"), {"f": finding_id}).one_or_none()
    if row is None:
        raise NotFound("The finding does not exist.")
    return _target(row)


def _target(row: Any) -> Target:
    def opt(v: Any) -> int | None:
        return None if v is None else int(v)

    return Target(
        row.finding_level,
        row.result_status,
        unit_id=opt(row.reporting_unit_id),
        course_id=opt(row.course_id),
        clo_id=opt(row.clo_id),
        plo_id=opt(row.plo_id),
        program_id=opt(row.program_id),
        term_id=opt(row.term_id),
        period_id=opt(row.period_id),
        snapshot_id=opt(row.snapshot_id),
        with_sessions=None if row.with_sessions is None else bool(row.with_sessions),
        revision=int(row.as_of_revision_no),
    )


def author_of(conn: Connection, finding_id: int) -> int:
    found = conn.execute(
        text("SELECT author_id FROM finding WHERE id = :f"), {"f": finding_id}
    ).scalar_one_or_none()
    if found is None:
        raise NotFound("The finding does not exist.")
    return int(found)


def update(
    conn: Connection, ctx: Context, finding_id: int, expected_version: int, body: str
) -> None:
    """The author rewrites the text. The link stays as it was written (AC-32.2); a finding
    flagged for review after a correction is cleared by rewriting it (D-103 – D-105)."""
    row = lock_version(conn, "finding", finding_id, expected_version)
    if int(row.author_id) != ctx.actor.user_id:
        raise Forbidden("Only the finding's author can change it.")
    clean = _body(body)
    if clean == row.body and not row.needs_review:
        return
    conn.execute(
        text(
            "UPDATE finding SET body = :b, needs_review = FALSE, updated_at = UTC_TIMESTAMP(6),"
            " row_version = row_version + 1 WHERE id = :f"
        ),
        {"b": clean, "f": finding_id},
    )
    audit.write(
        conn,
        actor=ctx.actor,
        action="finding_rewritten",
        entity_type="finding",
        entity_id=finding_id,
        request_id=ctx.request_id,
        previous={
            "needs_review": bool(row.needs_review),
            **({"body": audit.FREE_TEXT_CHANGED} if clean != row.body else {}),
        },
        new={
            "needs_review": False,
            **({"body": audit.FREE_TEXT_CHANGED} if clean != row.body else {}),
        },
    )


# --- Reading ----------------------------------------------------------------------------------


_SELECT = (
    "SELECT f.*, u.display_name AS author, rv.recorded_at AS as_of,"
    " co.subject, co.number, s.section_number, g.label AS group_label,"
    " (SELECT v.code FROM clo_version v WHERE v.clo_id = f.clo_id"
    "  ORDER BY v.version_no DESC LIMIT 1) AS clo_code,"
    " (SELECT v.code FROM plo_version v WHERE v.plo_id = f.plo_id"
    "  ORDER BY v.version_no DESC LIMIT 1) AS plo_code,"
    " pr.code AS program_code, t.name AS term_name,"
    " snap.finalized_at AS snapshot_finalized_at,"
    " JSON_UNQUOTE(JSON_EXTRACT(snap.manifest, '$.period.name')) AS snapshot_period"
    " FROM finding f JOIN user_account u ON u.id = f.author_id"
    " JOIN revision rv ON rv.revision_no = f.as_of_revision_no"
    " LEFT JOIN reporting_unit ru ON ru.id = f.reporting_unit_id"
    " LEFT JOIN section s ON s.id = ru.section_id"
    " LEFT JOIN section_group g ON g.id = ru.section_group_id"
    " LEFT JOIN course co ON co.id = f.course_id"
    " LEFT JOIN program pr ON pr.id = f.program_id"
    " LEFT JOIN term t ON t.id = f.term_id"
    " LEFT JOIN program_report_snapshot snap ON snap.id = f.snapshot_id"
)


def _subject(r: Any) -> str:
    """What the finding is about, in words ("PLO 2 · CS", "CSC 201-01 · CLO 1")."""
    course = f"{r.subject} {r.number}" if r.subject else ""
    if r.finding_level == "section_clo":
        unit = (
            f"{course}-{r.section_number}"
            if r.section_number is not None
            else f"{course} {r.group_label}"
        )
        return f"{unit} · {r.clo_code}"
    if r.finding_level == "course":
        return course
    if r.finding_level == "clo":
        return f"{course} {r.clo_code}"
    if r.finding_level == "plo":
        return f"{r.program_code} {r.plo_code}"
    return f"{r.program_code} (program)"


def _entry(r: Any, viewer_id: int | None) -> dict[str, Any]:
    return {
        "id": int(r.id),
        "level": r.finding_level,
        "subject": _subject(r),
        "author": r.author,
        "mine": viewer_id is not None and int(r.author_id) == viewer_id,
        "body": r.body,
        "needs_review": bool(r.needs_review),
        "created_at": r.created_at,
        "updated_at": r.updated_at,
        "version": int(r.row_version),
        "unit_id": r.reporting_unit_id,
        "course_id": r.course_id,
        "clo_id": r.clo_id,
        "plo_id": r.plo_id,
        "program_id": r.program_id,
        "term_id": r.term_id,
        "period_id": r.period_id,
        "full_detail_only": None if r.full_detail_only is None else bool(r.full_detail_only),
        "link": {
            "result_status": r.result_status,
            "as_of_revision_no": int(r.as_of_revision_no),
            "as_of": r.as_of,
            "term": r.term_name,
            "with_sessions": None if r.with_sessions is None else bool(r.with_sessions),
            "snapshot_id": r.snapshot_id,
            "snapshot_finalized_at": r.snapshot_finalized_at,
            "period": r.snapshot_period,
        },
    }


def _list(
    conn: Connection, where: str, params: dict[str, Any], viewer_id: int | None
) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(_SELECT + " WHERE " + where + " ORDER BY f.created_at DESC, f.id DESC").bindparams(
            *[bindparam(k, expanding=True) for k, v in params.items() if isinstance(v, list)]
        ),
        params,
    ).all()
    return [_entry(r, viewer_id) for r in rows]


def for_unit(conn: Connection, unit_id: int, basis: str, viewer_id: int) -> list[dict[str, Any]]:
    """Findings on a section's CLO results on this basis."""
    return _list(
        conn,
        "f.finding_level = 'section_clo' AND f.reporting_unit_id = :u AND f.result_status = :st",
        {"u": unit_id, "st": _status(basis)},
        viewer_id,
    )


def for_course(
    conn: Connection, course_id: int, term_id: int, sessions: bool, basis: str, viewer_id: int
) -> list[dict[str, Any]]:
    """Findings on this course report (term, sessions, basis), at course and CLO level."""
    return _list(
        conn,
        "f.finding_level IN ('course','clo') AND f.course_id = :c AND f.term_id = :t"
        " AND f.with_sessions = :ws AND f.result_status = :st",
        {"c": course_id, "t": term_id, "ws": sessions, "st": _status(basis)},
        viewer_id,
    )


def for_program(
    conn: Connection,
    program_id: int,
    term_id: int,
    sessions: bool,
    basis: str,
    viewer_id: int | None,
) -> list[dict[str, Any]]:
    """Findings on this live program report (term, sessions, basis), at program and PLO
    level."""
    return _list(
        conn,
        "f.finding_level IN ('program','plo') AND f.program_id = :p AND f.term_id = :t"
        " AND f.snapshot_id IS NULL AND f.with_sessions = :ws AND f.result_status = :st",
        {"p": program_id, "t": term_id, "ws": sessions, "st": _status(basis)},
        viewer_id,
    )


def for_snapshot(conn: Connection, snapshot_id: int, viewer_id: int | None) -> list[dict[str, Any]]:
    """Findings on a finalized program report, at program and PLO level."""
    return _list(conn, "f.snapshot_id = :s", {"s": snapshot_id}, viewer_id)


def courses_in_term(
    conn: Connection,
    course_ids: list[int],
    term_id: int,
    sessions: bool,
    basis: str,
    viewer_id: int | None,
) -> list[dict[str, Any]]:
    """Course and CLO findings for these courses' reports in the term, with the same
    sessions setting and basis (the export, R-06; REV-043 I9-001)."""
    if not course_ids:
        return []
    return _list(
        conn,
        "f.finding_level IN ('course','clo') AND f.course_id IN :cs AND f.term_id = :t"
        " AND f.with_sessions = :ws AND f.result_status = :st",
        {"cs": course_ids, "t": term_id, "ws": sessions, "st": _status(basis)},
        viewer_id,
    )


def mine(conn: Connection, user_id: int) -> list[dict[str, Any]]:
    """The caller's own findings, those needing review first (UI design §5, §12)."""
    found = _list(conn, "f.author_id = :a", {"a": user_id}, user_id)
    return sorted(found, key=lambda f: not f["needs_review"])


def needing_review(conn: Connection, user_id: int) -> int:
    """The author's findings flagged after a correction (D-103 – D-105), for the task list."""
    return int(
        conn.execute(
            text("SELECT COUNT(*) FROM finding WHERE author_id = :a AND needs_review"),
            {"a": user_id},
        ).scalar_one()
    )


# --- The BR-R08 purge (database design §7.2, §7.3; D-103 – D-105) ----------------------------


def purge_unit(conn: Connection, unit_id: int, course_id: int, terms: list[int]) -> dict[str, int]:
    """Inside the purge transaction: delete the findings recorded on the unit (D-103 (b));
    keep and flag every other finding whose scope includes it, replacing its text with the
    fixed notice (D-104, D-105). `terms` are the unit's term and, for a session, its base
    term, since course and program findings record the base term (I-9 report §7)."""
    deleted = conn.execute(
        text("DELETE FROM finding WHERE reporting_unit_id = :u"), {"u": unit_id}
    ).rowcount
    flagged = conn.execute(
        text(
            "UPDATE finding f LEFT JOIN clo c ON c.id = f.clo_id LEFT JOIN plo p ON p.id = f.plo_id"
            " SET f.needs_review = TRUE, f.body = :notice, f.updated_at = UTC_TIMESTAMP(6),"
            " f.row_version = f.row_version + 1"
            " WHERE f.snapshot_id IS NULL"
            " AND (f.term_id IN :terms OR f.period_id IN"
            "  (SELECT pt.period_id FROM period_term pt WHERE pt.term_id IN :terms))"
            " AND ((f.finding_level IN ('course', 'clo')"
            "       AND COALESCE(f.course_id, c.course_id) = :course)"
            "  OR (f.finding_level IN ('plo', 'program')"
            "      AND COALESCE(f.program_id, p.program_id) IN"
            "       (SELECT pc.program_id FROM program_course pc WHERE pc.course_id = :course)))"
        ).bindparams(bindparam("terms", expanding=True)),
        {"notice": CLEARED_NOTICE, "terms": terms, "course": course_id},
    ).rowcount
    return {"findings_deleted": int(deleted), "findings_flagged": int(flagged)}


def relink_snapshot(conn: Connection, old: int, new: int) -> int:
    """A reissue's findings move to the reissued snapshot, flagged, with the fixed notice in
    place of their text (D-103 (b), D-105). Must run before the original is deleted (the
    foreign key restricts it)."""
    return int(
        conn.execute(
            text(
                "UPDATE finding SET snapshot_id = :new, needs_review = TRUE, body = :notice,"
                " updated_at = UTC_TIMESTAMP(6), row_version = row_version + 1"
                " WHERE snapshot_id = :old"
            ),
            {"new": new, "old": old, "notice": CLEARED_NOTICE},
        ).rowcount
    )
