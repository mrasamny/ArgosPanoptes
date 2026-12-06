"""Shared pieces of the curriculum services: the acting context, effective terms and the
version in effect (database design §6.1).

Every versioned curriculum concept has an identity row and append-only version rows
(DB-01). The version in effect for an identity at a term sequence *s* and revision bound
*r* is the one with the greatest (`effective_from_seq`, `version_no`) such that
`effective_from_seq` ≤ *s* and `revision_no` ≤ *r*. Ending something is a new version
(`active = false` or status `discontinued`), never an edit (DB-02).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, text

from argos.audit import service as audit
from argos.db.revision import current_revision
from argos.errors import Invalid


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


@dataclass(frozen=True)
class EffectiveTerm:
    id: int
    code: str
    sequence: int


def effective_term(conn: Connection, term_id: int) -> EffectiveTerm:
    """A version takes effect from a term, never a session (database design §5.3)."""
    row = conn.execute(
        text("SELECT id, code, sequence FROM term WHERE id = :i"), {"i": term_id}
    ).one_or_none()
    if row is None:
        raise Invalid("The term does not exist.")
    if row.sequence is None:
        raise Invalid("A change takes effect from a term, not a session.")
    return EffectiveTerm(int(row.id), str(row.code), int(row.sequence))


def term_sequence(conn: Connection, term_id: int) -> int:
    """The sequence a term or session is read at: a session uses its term's (AC-05.1)."""
    row = conn.execute(
        text(
            "SELECT COALESCE(p.sequence, t.sequence) FROM term t"
            " LEFT JOIN term p ON p.id = t.parent_term_id WHERE t.id = :i"
        ),
        {"i": term_id},
    ).one_or_none()
    if row is None:
        raise Invalid("The term does not exist.")
    return int(row[0])


def bound(conn: Connection, revision: int | None) -> int:
    return current_revision(conn) if revision is None else revision


# Version tables and the identity column each one versions. Names are constants, never
# user input, so they may be formatted into SQL.
VERSION_TABLES = {
    "program_course_version": "program_course_id",
    "clo_version": "clo_id",
    "plo_version": "plo_id",
    "clo_plo_mapping_version": "mapping_id",
    "plo_outcome_mapping_version": "mapping_id",
}


def in_effect_sql(table: str, alias: str, identity: str) -> str:
    """A correlated subquery selecting the id of the version of `identity` in effect at
    `:seq` and `:rev` (parameters supplied by the caller)."""
    column = VERSION_TABLES[table]
    return (
        f"(SELECT {alias}.id FROM {table} {alias} WHERE {alias}.{column} = {identity}"  # noqa: S608
        f" AND {alias}.effective_from_seq <= :seq AND {alias}.revision_no <= :rev"
        f" ORDER BY {alias}.effective_from_seq DESC, {alias}.version_no DESC LIMIT 1)"
    )


def latest(conn: Connection, table: str, identity_id: int, *, lock: bool = False) -> Any:
    """The latest version of an identity: greatest (effective sequence, version number).
    Later changes are checked against it."""
    column = VERSION_TABLES[table]
    return conn.execute(
        text(
            f"SELECT * FROM {table} WHERE {column} = :i"  # noqa: S608
            " ORDER BY effective_from_seq DESC, version_no DESC LIMIT 1"
            + (" FOR UPDATE" if lock else "")
        ),
        {"i": identity_id},
    ).one_or_none()


def next_version_no(conn: Connection, table: str, identity_id: int) -> int:
    column = VERSION_TABLES[table]
    return int(
        conn.execute(
            text(f"SELECT COALESCE(MAX(version_no), 0) + 1 FROM {table} WHERE {column} = :i"),  # noqa: S608
            {"i": identity_id},
        ).scalar_one()
    )


def required_text(value: str | None, label: str, limit: int | None) -> str:
    value = (value or "").strip()
    if not value or (limit is not None and len(value) > limit):
        raise Invalid(f"{label} is required" + (f", at most {limit} characters." if limit else "."))
    return value


def write_audit(
    ctx: Context, conn: Connection, action: str, etype: str, eid: Any, **kw: Any
) -> None:
    audit.write(
        conn,
        actor=ctx.actor,
        action=action,
        entity_type=etype,
        entity_id=eid,
        request_id=ctx.request_id,
        **kw,
    )
