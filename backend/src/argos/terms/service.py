"""Terms, sessions and periods (US-05; AC-05.1, AC-05.3 – AC-05.5; D-030; database design
§5.3; UI design §10.4).

- Administrators define terms. A term's `sequence` orders time; nothing is ordered or
  grouped by dates or codes (BR-R06, AC-05.4).
- A session belongs to one term and has no sequence of its own: its effective sequence,
  and so the versions in effect for it, are its parent term's (AC-05.1). Sessions cannot
  have sessions (AC-05.3; also a trigger).
- A term's sequence can change only while it is planned (also a trigger).
- Status: planned → active → closed, and a closed term can be reopened (active again).
  Every change is audited (AC-05.4).
- A period lists terms and sessions explicitly (AC-05.2 uses it in I-7).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import Connection, bindparam, text
from sqlalchemy.exc import IntegrityError

from argos.audit import service as audit
from argos.db.rows import changed, lock_version
from argos.errors import Duplicate, Invalid, NotFound

TERM_TYPES = ("fall", "spring", "summer", "winter")
_YEAR = re.compile(r"(\d{4})-(\d{4})")

_COLUMNS = (
    "t.id, t.parent_term_id, t.code, t.name, t.term_type, t.academic_year, t.start_date,"
    " t.end_date, t.sequence, COALESCE(p.sequence, t.sequence) AS effective_sequence,"
    " t.status, t.submission_deadline, t.row_version"
)


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


def _year(value: str) -> str:
    match = _YEAR.fullmatch(value.strip())
    if not match or int(match[2]) != int(match[1]) + 1:
        raise Invalid("The academic year is written as two consecutive years, e.g. 2025-2026.")
    return value.strip()


def _text(value: str, label: str, limit: int) -> str:
    value = value.strip()
    if not value or len(value) > limit:
        raise Invalid(f"{label} is required, at most {limit} characters.")
    return value


def _dates(start: date, end: date, deadline: date | None) -> None:
    if end < start:
        raise Invalid("The end date cannot be before the start date.")
    if deadline is not None and deadline < start:
        raise Invalid("The submission deadline cannot be before the start date.")


def list_terms(conn: Connection) -> list[dict[str, Any]]:
    """Terms in sequence order, each followed by its sessions (in the order created)."""
    rows = conn.execute(
        text(
            f"SELECT {_COLUMNS} FROM term t LEFT JOIN term p ON p.id = t.parent_term_id"  # noqa: S608
            " ORDER BY COALESCE(p.sequence, t.sequence), t.parent_term_id IS NOT NULL, t.id"
        )
    ).all()
    return [dict(r._mapping) for r in rows]


def get_term(conn: Connection, term_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            f"SELECT {_COLUMNS} FROM term t LEFT JOIN term p ON p.id = t.parent_term_id"  # noqa: S608
            " WHERE t.id = :i"
        ),
        {"i": term_id},
    ).one_or_none()
    return None if row is None else dict(row._mapping)


def effective_sequence(conn: Connection, term_id: int) -> int:
    """A term's sequence, or a session's parent's (AC-05.1)."""
    term = get_term(conn, term_id)
    if term is None:
        raise NotFound(f"term {term_id} does not exist")
    return int(term["effective_sequence"])


def create_term(
    conn: Connection,
    ctx: Context,
    *,
    code: str,
    name: str,
    term_type: str,
    academic_year: str,
    start_date: date,
    end_date: date,
    sequence: int | None,
    submission_deadline: date | None,
    parent_term_id: int | None = None,
) -> int:
    """A term (with a sequence) or, given `parent_term_id`, a session of that term."""
    if parent_term_id is None:
        if term_type not in TERM_TYPES:
            raise Invalid("A term is fall, spring, summer or winter.")
        if sequence is None:
            raise Invalid("A term needs a sequence number.")
    else:
        parent = get_term(conn, parent_term_id)
        if parent is None:
            raise Invalid("The parent term does not exist.")
        if parent["parent_term_id"] is not None:
            raise Invalid("A session cannot have sessions (AC-05.3).")
        if sequence is not None:
            raise Invalid("A session uses its term's sequence and has none of its own.")
        term_type = "session"
    _dates(start_date, end_date, submission_deadline)
    values = {
        "parent": parent_term_id,
        "code": _text(code, "A code", 20),
        "name": _text(name, "A name", 100),
        "type": term_type,
        "year": _year(academic_year),
        "start": start_date,
        "end": end_date,
        "seq": sequence,
        "deadline": submission_deadline,
    }
    try:
        result = conn.execute(
            text(
                "INSERT INTO term (parent_term_id, code, name, term_type, academic_year,"
                " start_date, end_date, sequence, status, submission_deadline) VALUES"
                " (:parent, :code, :name, :type, :year, :start, :end, :seq, 'planned', :deadline)"
            ),
            values,
        )
    except IntegrityError as err:
        raise Duplicate("That code or sequence number is already in use.") from err
    term_id = int(result.lastrowid)
    audit.write(
        conn,
        actor=ctx.actor,
        action="session_created" if parent_term_id else "term_created",
        entity_type="term",
        entity_id=term_id,
        request_id=ctx.request_id,
        new={k: v for k, v in values.items()} | {"status": "planned"},
    )
    return term_id


def update_term(
    conn: Connection, ctx: Context, term_id: int, expected_version: int, values: dict[str, Any]
) -> None:
    row = lock_version(conn, "term", term_id, expected_version)
    clean: dict[str, Any] = {}
    if "code" in values:
        clean["code"] = _text(values["code"], "A code", 20)
    if "name" in values:
        clean["name"] = _text(values["name"], "A name", 100)
    if "academic_year" in values:
        clean["academic_year"] = _year(values["academic_year"])
    for key in ("start_date", "end_date", "submission_deadline"):
        if key in values:
            clean[key] = values[key]
    if "sequence" in values:
        if row.parent_term_id is not None:
            raise Invalid("A session uses its term's sequence and has none of its own.")
        if values["sequence"] is None:
            raise Invalid("A term needs a sequence number.")
        if values["sequence"] != row.sequence and row.status != "planned":
            raise Invalid("The sequence can change only while the term is planned.")
        clean["sequence"] = values["sequence"]
    _dates(
        clean.get("start_date", row.start_date),
        clean.get("end_date", row.end_date),
        clean.get("submission_deadline", row.submission_deadline),
    )
    previous, new = changed(row, clean)
    if not new:
        return
    sets = ", ".join(f"{k} = :{k}" for k in new)
    try:
        conn.execute(
            text(f"UPDATE term SET {sets}, row_version = row_version + 1 WHERE id = :id"),  # noqa: S608
            {**new, "id": term_id},
        )
    except IntegrityError as err:
        raise Duplicate("That code or sequence number is already in use.") from err
    audit.write(
        conn,
        actor=ctx.actor,
        action="term_updated",
        entity_type="term",
        entity_id=term_id,
        request_id=ctx.request_id,
        previous=previous,
        new=new,
    )


_TRANSITIONS = {
    "activate": ({"planned"}, "active", "term_activated"),
    "close": ({"active"}, "closed", "term_closed"),
    "reopen": ({"closed"}, "active", "term_reopened"),
}


def transition(
    conn: Connection, ctx: Context, term_id: int, expected_version: int, action: str
) -> str:
    """Activate, close or reopen a term or session (AC-05.4). Returns the new status."""
    if action not in _TRANSITIONS:
        raise Invalid("Unknown status change.")
    allowed, status, audit_action = _TRANSITIONS[action]
    row = lock_version(conn, "term", term_id, expected_version)
    if row.status not in allowed:
        raise Invalid(f"A {row.status} term cannot be changed with {action}.")
    conn.execute(
        text("UPDATE term SET status = :s, row_version = row_version + 1 WHERE id = :id"),
        {"s": status, "id": term_id},
    )
    audit.write(
        conn,
        actor=ctx.actor,
        action=audit_action,
        entity_type="term",
        entity_id=term_id,
        request_id=ctx.request_id,
        previous={"status": row.status},
        new={"status": status},
    )
    return status


# --- Periods ---------------------------------------------------------------------------


def list_periods(conn: Connection) -> list[dict[str, Any]]:
    periods = [
        dict(r._mapping)
        for r in conn.execute(
            text("SELECT id, code, name, row_version FROM period ORDER BY name, id")
        ).all()
    ]
    members = conn.execute(text("SELECT period_id, term_id FROM period_term")).all()
    by_period: dict[int, list[int]] = {}
    for m in members:
        by_period.setdefault(m.period_id, []).append(m.term_id)
    for p in periods:
        p["term_ids"] = sorted(by_period.get(p["id"], []))
    return periods


def _check_terms(conn: Connection, term_ids: list[int]) -> list[int]:
    ids = sorted(set(term_ids))
    if not ids:
        raise Invalid("A period lists at least one term or session.")
    found = conn.execute(
        text("SELECT COUNT(*) FROM term WHERE id IN :ids").bindparams(
            bindparam("ids", expanding=True)
        ),
        {"ids": ids},
    ).scalar_one()
    if found != len(ids):
        raise Invalid("A listed term or session does not exist.")
    return ids


def create_period(
    conn: Connection, ctx: Context, *, code: str, name: str, term_ids: list[int]
) -> int:
    ids = _check_terms(conn, term_ids)
    values = {"c": _text(code, "A code", 30), "n": _text(name, "A name", 100)}
    try:
        result = conn.execute(text("INSERT INTO period (code, name) VALUES (:c, :n)"), values)
    except IntegrityError as err:
        raise Duplicate(f"The code {values['c']!r} is already in use.") from err
    period_id = int(result.lastrowid)
    for term_id in ids:
        conn.execute(
            text("INSERT INTO period_term (period_id, term_id) VALUES (:p, :t)"),
            {"p": period_id, "t": term_id},
        )
    audit.write(
        conn,
        actor=ctx.actor,
        action="period_created",
        entity_type="period",
        entity_id=period_id,
        request_id=ctx.request_id,
        new={"code": values["c"], "name": values["n"], "term_ids": ids},
    )
    return period_id


def update_period(
    conn: Connection, ctx: Context, period_id: int, expected_version: int, values: dict[str, Any]
) -> None:
    row = lock_version(conn, "period", period_id, expected_version)
    clean: dict[str, Any] = {}
    if "code" in values:
        clean["code"] = _text(values["code"], "A code", 30)
    if "name" in values:
        clean["name"] = _text(values["name"], "A name", 100)
    previous, new = changed(row, clean)
    if "term_ids" in values:
        ids = _check_terms(conn, values["term_ids"])
        current = sorted(
            conn.execute(
                text("SELECT term_id FROM period_term WHERE period_id = :p"), {"p": period_id}
            ).scalars()
        )
        if ids != current:
            conn.execute(text("DELETE FROM period_term WHERE period_id = :p"), {"p": period_id})
            for term_id in ids:
                conn.execute(
                    text("INSERT INTO period_term (period_id, term_id) VALUES (:p, :t)"),
                    {"p": period_id, "t": term_id},
                )
            previous["term_ids"], new["term_ids"] = current, ids
    if not new:
        return
    columns = {k: v for k, v in new.items() if k != "term_ids"}
    sets = "".join(f"{k} = :{k}, " for k in columns)
    try:
        conn.execute(
            text(f"UPDATE period SET {sets}row_version = row_version + 1 WHERE id = :id"),  # noqa: S608
            {**columns, "id": period_id},
        )
    except IntegrityError as err:
        raise Duplicate("That code is already in use.") from err
    audit.write(
        conn,
        actor=ctx.actor,
        action="period_updated",
        entity_type="period",
        entity_id=period_id,
        request_id=ctx.request_id,
        previous=previous,
        new=new,
    )
