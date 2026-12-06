"""Accreditation agencies, frameworks, framework versions and their outcomes (US-09;
AC-09.1; database design §5.4; UI design §10.6).

Reference data recorded by Administrators. A framework version has a label, an effective
period (from a term, optionally to a later term) and its outcomes. A changed outcome set
is a new framework version. An outcome's text can be corrected only while no PLO has
adopted it, because adoption copies the text into the PLO (AC-09.2, I-3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from argos.audit import service as audit
from argos.errors import Duplicate, Invalid, NotFound


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


def _text(value: str, label: str, limit: int | None) -> str:
    value = value.strip()
    if not value or (limit is not None and len(value) > limit):
        raise Invalid(f"{label} is required" + (f", at most {limit} characters." if limit else "."))
    return value


def _audit(ctx: Context, conn: Connection, action: str, etype: str, eid: int, **kw: Any) -> None:
    audit.write(
        conn,
        actor=ctx.actor,
        action=action,
        entity_type=etype,
        entity_id=eid,
        request_id=ctx.request_id,
        **kw,
    )


def tree(conn: Connection) -> list[dict[str, Any]]:
    """Agencies with their frameworks, versions and outcomes."""
    agencies = [
        dict(r._mapping)
        for r in conn.execute(
            text("SELECT id, name FROM accreditation_agency ORDER BY name, id")
        ).all()
    ]
    frameworks = [
        dict(r._mapping)
        for r in conn.execute(
            text("SELECT id, agency_id, name FROM framework ORDER BY name, id")
        ).all()
    ]
    versions = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT v.id, v.framework_id, v.label, v.effective_from_term_id,"
                " v.effective_to_term_id, f.code AS effective_from_code,"
                " t.code AS effective_to_code"
                " FROM framework_version v JOIN term f ON f.id = v.effective_from_term_id"
                " LEFT JOIN term t ON t.id = v.effective_to_term_id"
                " ORDER BY f.sequence, v.label, v.id"
            )
        ).all()
    ]
    outcomes = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT o.id, o.framework_version_id, o.code, o.text,"
                " EXISTS (SELECT 1 FROM plo WHERE plo.adopted_outcome_id = o.id) AS adopted"
                " FROM accreditation_outcome o ORDER BY o.code, o.id"
            )
        ).all()
    ]
    for o in outcomes:
        o["adopted"] = bool(o["adopted"])
    for v in versions:
        v["outcomes"] = [o for o in outcomes if o["framework_version_id"] == v["id"]]
    for f in frameworks:
        f["versions"] = [v for v in versions if v["framework_id"] == f["id"]]
    for a in agencies:
        a["frameworks"] = [f for f in frameworks if f["agency_id"] == a["id"]]
    return agencies


def create_agency(conn: Connection, ctx: Context, name: str) -> int:
    name = _text(name, "A name", 100)
    try:
        agency_id = int(
            conn.execute(
                text("INSERT INTO accreditation_agency (name) VALUES (:n)"), {"n": name}
            ).lastrowid
        )
    except IntegrityError as err:
        raise Duplicate(f"The agency {name!r} already exists.") from err
    _audit(ctx, conn, "agency_created", "accreditation_agency", agency_id, new={"name": name})
    return agency_id


def create_framework(conn: Connection, ctx: Context, agency_id: int, name: str) -> int:
    name = _text(name, "A name", 100)
    if not conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM accreditation_agency WHERE id = :i)"), {"i": agency_id}
    ).scalar():
        raise Invalid("The agency does not exist.")
    try:
        framework_id = int(
            conn.execute(
                text("INSERT INTO framework (agency_id, name) VALUES (:a, :n)"),
                {"a": agency_id, "n": name},
            ).lastrowid
        )
    except IntegrityError as err:
        raise Duplicate(f"The agency already has a framework named {name!r}.") from err
    _audit(
        ctx,
        conn,
        "framework_created",
        "framework",
        framework_id,
        new={"agency_id": agency_id, "name": name},
    )
    return framework_id


def _term_sequence(conn: Connection, term_id: int) -> int:
    row = conn.execute(
        text("SELECT sequence FROM term WHERE id = :i"), {"i": term_id}
    ).one_or_none()
    if row is None:
        raise Invalid("The term does not exist.")
    if row.sequence is None:
        raise Invalid("A framework version is effective from a term, not a session.")
    return int(row.sequence)


def create_version(
    conn: Connection,
    ctx: Context,
    *,
    framework_id: int,
    label: str,
    effective_from_term_id: int,
    effective_to_term_id: int | None,
    outcomes: list[dict[str, str]],
) -> int:
    """AC-09.1: a framework version with its outcomes and effective period."""
    label = _text(label, "A label", 40)
    if not conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM framework WHERE id = :i)"), {"i": framework_id}
    ).scalar():
        raise Invalid("The framework does not exist.")
    start = _term_sequence(conn, effective_from_term_id)
    if effective_to_term_id is not None and _term_sequence(conn, effective_to_term_id) < start:
        raise Invalid("The effective period cannot end before it starts.")
    codes = [_text(o.get("code", ""), "An outcome code", 20) for o in outcomes]
    if len(set(codes)) != len(codes):
        raise Invalid("Each outcome needs a distinct code.")
    try:
        version_id = int(
            conn.execute(
                text(
                    "INSERT INTO framework_version (framework_id, label, effective_from_term_id,"
                    " effective_to_term_id) VALUES (:f, :l, :s, :e)"
                ),
                {
                    "f": framework_id,
                    "l": label,
                    "s": effective_from_term_id,
                    "e": effective_to_term_id,
                },
            ).lastrowid
        )
    except IntegrityError as err:
        raise Duplicate(f"The framework already has a version labelled {label!r}.") from err
    for code, outcome in zip(codes, outcomes, strict=True):
        conn.execute(
            text(
                "INSERT INTO accreditation_outcome (framework_version_id, code, text)"
                " VALUES (:v, :c, :t)"
            ),
            {"v": version_id, "c": code, "t": _text(outcome.get("text", ""), "Outcome text", None)},
        )
    _audit(
        ctx,
        conn,
        "framework_version_created",
        "framework_version",
        version_id,
        new={
            "framework_id": framework_id,
            "label": label,
            "effective_from_term_id": effective_from_term_id,
            "effective_to_term_id": effective_to_term_id,
            "outcome_codes": codes,
        },
    )
    return version_id


def add_outcome(conn: Connection, ctx: Context, version_id: int, code: str, body: str) -> int:
    if not conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM framework_version WHERE id = :i)"), {"i": version_id}
    ).scalar():
        raise NotFound("The framework version does not exist.")
    code = _text(code, "An outcome code", 20)
    try:
        outcome_id = int(
            conn.execute(
                text(
                    "INSERT INTO accreditation_outcome (framework_version_id, code, text)"
                    " VALUES (:v, :c, :t)"
                ),
                {"v": version_id, "c": code, "t": _text(body, "Outcome text", None)},
            ).lastrowid
        )
    except IntegrityError as err:
        raise Duplicate(f"The version already has an outcome {code!r}.") from err
    _audit(
        ctx,
        conn,
        "accreditation_outcome_created",
        "accreditation_outcome",
        outcome_id,
        new={"framework_version_id": version_id, "code": code, "text": audit.FREE_TEXT_CHANGED},
    )
    return outcome_id


def update_outcome(conn: Connection, ctx: Context, outcome_id: int, body: str) -> None:
    row = conn.execute(
        text(
            "SELECT o.id, EXISTS (SELECT 1 FROM plo WHERE plo.adopted_outcome_id = o.id) AS adopted"
            " FROM accreditation_outcome o WHERE o.id = :i FOR UPDATE"
        ),
        {"i": outcome_id},
    ).one_or_none()
    if row is None:
        raise NotFound("The outcome does not exist.")
    if row.adopted:
        raise Invalid("A PLO has adopted this outcome; record a new framework version instead.")
    conn.execute(
        text("UPDATE accreditation_outcome SET text = :t WHERE id = :i"),
        {"t": _text(body, "Outcome text", None), "i": outcome_id},
    )
    _audit(
        ctx,
        conn,
        "accreditation_outcome_updated",
        "accreditation_outcome",
        outcome_id,
        previous={"text": audit.FREE_TEXT_CHANGED},
        new={"text": audit.FREE_TEXT_CHANGED},
    )
