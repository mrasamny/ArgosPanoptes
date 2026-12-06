"""CLO→PLO and PLO→framework-outcome mappings, confirmations, expected evidence, the
curriculum map and the gap analysis (US-10, US-09; AC-08.2, AC-09.4, AC-10.1 – AC-10.5;
BR-R14; D-029, D-038; database design §5.4; UI design §9.3, §9.5).

- Mappings are program-specific and effective-dated; each change appends a version, so
  their history is preserved (AC-09.4, AC-10.1).
- A mapping is made only between outcomes in effect at its term, and a CLO only from a
  course in the program's curriculum at that term.
- A mapping flagged "needs confirmation" (AC-08.2) is excluded from later terms until the
  program confirms it, which appends a confirmed version bound to the CLO version it now
  refers to (D-038), or ends it.
- The map shows what the curriculum *addresses* at a term. Whether evidence was
  collected (AC-10.3) needs finalized evidence and arrives with reports (I-7).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import Connection, Engine, bindparam, text

from argos.curriculum.common import (
    Context,
    bound,
    effective_term,
    in_effect_sql,
    latest,
    next_version_no,
    term_sequence,
    write_audit,
)
from argos.db.revision import versioning
from argos.errors import Invalid, NotFound

# The version in effect of an inclusion, CLO or PLO at :seq and :rev, and whether it is
# active (a CLO or PLO version is active when its status is 'active').
_INCLUDED = (
    "EXISTS (SELECT 1 FROM program_course pc JOIN program_course_version pv ON pv.id = "  # noqa: S608
    + in_effect_sql("program_course_version", "x", "pc.id")
    + " WHERE pc.program_id = :program AND pc.course_id = {course} AND pv.active = 1)"
)


def _included(course: str) -> str:
    return _INCLUDED.format(course=course)


def _active_version(conn: Connection, table: str, identity: int, seq: int, rev: int) -> Any:
    return conn.execute(
        text(
            f"SELECT v.* FROM {table} v WHERE v.id = "  # noqa: S608
            + in_effect_sql(table, "x", ":identity")
        ),
        {"identity": identity, "seq": seq, "rev": rev},
    ).one_or_none()


# --- CLO→PLO mappings ---------------------------------------------------------------------


def set_clo_mapping(
    engine: Engine,
    ctx: Context,
    *,
    program_id: int,
    clo_id: int,
    plo_id: int,
    active: bool,
    effective_from_term_id: int,
) -> int:
    """Map a CLO to one of the program's PLOs from a term, or end the mapping (AC-10.1).
    Returns the mapping id."""
    with versioning(engine, "clo_plo_mapping", ctx.actor.user_id) as rev:
        conn = rev.connection
        term = effective_term(conn, effective_from_term_id)
        plo = conn.execute(
            text("SELECT id FROM plo WHERE id = :p AND program_id = :g"),
            {"p": plo_id, "g": program_id},
        ).one_or_none()
        if plo is None:
            raise Invalid("The PLO does not belong to this program.")
        clo = conn.execute(
            text("SELECT id, course_id FROM clo WHERE id = :c"), {"c": clo_id}
        ).one_or_none()
        if clo is None:
            raise Invalid("The CLO does not exist.")
        params = {"seq": term.sequence, "rev": rev.revision_no, "program": program_id}
        mapping = conn.execute(
            text("SELECT id FROM clo_plo_mapping WHERE clo_id = :c AND plo_id = :p FOR UPDATE"),
            {"c": clo_id, "p": plo_id},
        ).one_or_none()
        current = None if mapping is None else latest(conn, "clo_plo_mapping_version", mapping.id)
        clo_version = _active_version(conn, "clo_version", clo_id, term.sequence, rev.revision_no)
        if active:
            if not conn.execute(
                text("SELECT " + _included(":course")), {**params, "course": clo.course_id}
            ).scalar():
                raise Invalid("The CLO's course is not in this program's curriculum at that term.")
            if clo_version is None or clo_version.status != "active":
                raise Invalid("The CLO is not in effect at that term.")
            plo_version = _active_version(
                conn, "plo_version", plo_id, term.sequence, rev.revision_no
            )
            if plo_version is None or plo_version.status != "active":
                raise Invalid("The PLO is not in effect at that term.")
        if current is None and not active:
            raise Invalid("The CLO is not mapped to this PLO.")
        if current is not None:
            if term.sequence < current.effective_from_seq:
                raise Invalid("The change cannot take effect before the mapping's latest change.")
            if bool(current.active) == active and (
                not active or current.confirmation == "confirmed"
            ):
                raise Invalid("Nothing would change.")
        mapping_id = (
            int(mapping.id)
            if mapping is not None
            else int(
                conn.execute(
                    text(
                        "INSERT INTO clo_plo_mapping (program_id, clo_id, plo_id)"
                        " VALUES (:g, :c, :p)"
                    ),
                    {"g": program_id, "c": clo_id, "p": plo_id},
                ).lastrowid
            )
        )
        _append_mapping_version(
            conn,
            mapping_id,
            term.id,
            term.sequence,
            rev.revision_no,
            active=active,
            confirmed_clo_version_id=None if clo_version is None else int(clo_version.id),
        )
        write_audit(
            ctx,
            conn,
            "clo_mapping_changed",
            "clo_plo_mapping",
            mapping_id,
            revision_no=rev.revision_no,
            previous=None
            if current is None
            else {"active": bool(current.active), "confirmation": current.confirmation},
            new={
                "program_id": program_id,
                "clo_id": clo_id,
                "plo_id": plo_id,
                "active": active,
                "confirmation": "confirmed",
                "effective_from_term": term.code,
            },
        )
        return mapping_id


def _append_mapping_version(
    conn: Connection,
    mapping_id: int,
    term_id: int,
    sequence: int,
    revision_no: int,
    *,
    active: bool,
    confirmed_clo_version_id: int | None,
) -> None:
    conn.execute(
        text(
            "INSERT INTO clo_plo_mapping_version (mapping_id, version_no, effective_from_term_id,"
            " effective_from_seq, revision_no, active, confirmation, confirmed_clo_version_id)"
            " VALUES (:m, :v, :t, :s, :r, :a, 'confirmed', :c)"
        ),
        {
            "m": mapping_id,
            "v": next_version_no(conn, "clo_plo_mapping_version", mapping_id),
            "t": term_id,
            "s": sequence,
            "r": revision_no,
            "a": active,
            "c": confirmed_clo_version_id,
        },
    )


def confirmations(conn: Connection, program_id: int) -> list[dict[str, Any]]:
    """AC-08.2 (UI design §9.5): the program's mappings needing confirmation, with the CLO
    text the program confirmed before and the revised text, side by side."""
    rows = conn.execute(
        text(
            "SELECT m.id AS mapping_id, m.clo_id, m.plo_id, l.effective_from_term_id,"
            " t.code AS effective_from_code, l.effective_from_seq, l.revision_no,"
            " co.subject, co.number, ou.name AS owning_unit_name,"
            " old.code AS old_code, old.description AS old_description,"
            " pv.code AS plo_code"
            " FROM clo_plo_mapping m"
            " JOIN clo_plo_mapping_version l ON l.id = ("
            "  SELECT x.id FROM clo_plo_mapping_version x WHERE x.mapping_id = m.id"
            "  ORDER BY x.effective_from_seq DESC, x.version_no DESC LIMIT 1)"
            " JOIN term t ON t.id = l.effective_from_term_id"
            " JOIN clo c ON c.id = m.clo_id JOIN course co ON co.id = c.course_id"
            " JOIN org_unit ou ON ou.id = co.owning_unit_id"
            " LEFT JOIN clo_version old ON old.id = l.confirmed_clo_version_id"
            " JOIN plo_version pv ON pv.id = ("
            "  SELECT y.id FROM plo_version y WHERE y.plo_id = m.plo_id"
            "  ORDER BY y.effective_from_seq DESC, y.version_no DESC LIMIT 1)"
            " WHERE m.program_id = :g AND l.active = 1 AND l.confirmation = 'needs_confirmation'"
            " ORDER BY co.subject, co.number, m.id"
        ),
        {"g": program_id},
    ).all()
    items = []
    for r in rows:
        new = _active_version(
            conn, "clo_version", int(r.clo_id), int(r.effective_from_seq), int(r.revision_no)
        )
        items.append(
            {
                "mapping_id": int(r.mapping_id),
                "clo_id": int(r.clo_id),
                "plo_id": int(r.plo_id),
                "plo_code": r.plo_code,
                "course": f"{r.subject} {r.number}",
                "owning_unit_name": r.owning_unit_name,
                "effective_from_term_id": int(r.effective_from_term_id),
                "effective_from_code": r.effective_from_code,
                "previous": None
                if r.old_code is None
                else {"code": r.old_code, "description": r.old_description},
                "revised": None
                if new is None
                else {"code": new.code, "description": new.description},
            }
        )
    return items


def resolve_confirmation(
    engine: Engine, ctx: Context, program_id: int, mapping_id: int, *, confirm: bool
) -> None:
    """Confirm a flagged mapping, bound to the CLO's revised version, or end it. Either
    takes effect from the flag's term, so a confirmed mapping counts from that term."""
    with versioning(engine, "clo_mapping_confirmation", ctx.actor.user_id) as rev:
        conn = rev.connection
        mapping = conn.execute(
            text(
                "SELECT id, clo_id FROM clo_plo_mapping WHERE id = :m AND program_id = :g"
                " FOR UPDATE"
            ),
            {"m": mapping_id, "g": program_id},
        ).one_or_none()
        if mapping is None:
            raise NotFound("The mapping does not exist.")
        current = latest(conn, "clo_plo_mapping_version", mapping.id)
        if not current.active or current.confirmation != "needs_confirmation":
            raise Invalid("This mapping does not need confirmation.")
        clo_version = _active_version(
            conn,
            "clo_version",
            int(mapping.clo_id),
            int(current.effective_from_seq),
            rev.revision_no,
        )
        _append_mapping_version(
            conn,
            int(mapping.id),
            int(current.effective_from_term_id),
            int(current.effective_from_seq),
            rev.revision_no,
            active=confirm,
            confirmed_clo_version_id=None if clo_version is None else int(clo_version.id),
        )
        write_audit(
            ctx,
            conn,
            "clo_mapping_confirmed" if confirm else "clo_mapping_ended",
            "clo_plo_mapping",
            int(mapping.id),
            revision_no=rev.revision_no,
            previous={"confirmation": "needs_confirmation"},
            new={"active": confirm, "confirmation": "confirmed"},
        )


# --- PLO→framework outcome mappings (AC-09.4) ---------------------------------------------


def set_outcome_mapping(
    engine: Engine,
    ctx: Context,
    *,
    program_id: int,
    plo_id: int,
    outcome_id: int,
    active: bool,
    effective_from_term_id: int,
) -> int:
    with versioning(engine, "plo_outcome_mapping", ctx.actor.user_id) as rev:
        conn = rev.connection
        term = effective_term(conn, effective_from_term_id)
        if not conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM plo WHERE id = :p AND program_id = :g)"),
            {"p": plo_id, "g": program_id},
        ).scalar():
            raise Invalid("The PLO does not belong to this program.")
        if not conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM accreditation_outcome WHERE id = :o)"),
            {"o": outcome_id},
        ).scalar():
            raise Invalid("The framework outcome does not exist.")
        mapping = conn.execute(
            text(
                "SELECT id FROM plo_outcome_mapping WHERE plo_id = :p AND outcome_id = :o"
                " FOR UPDATE"
            ),
            {"p": plo_id, "o": outcome_id},
        ).one_or_none()
        current = (
            None if mapping is None else latest(conn, "plo_outcome_mapping_version", mapping.id)
        )
        if current is None and not active:
            raise Invalid("The PLO is not mapped to this outcome.")
        if current is not None:
            if term.sequence < current.effective_from_seq:
                raise Invalid("The change cannot take effect before the mapping's latest change.")
            if bool(current.active) == active:
                raise Invalid("Nothing would change.")
        mapping_id = (
            int(mapping.id)
            if mapping is not None
            else int(
                conn.execute(
                    text("INSERT INTO plo_outcome_mapping (plo_id, outcome_id) VALUES (:p, :o)"),
                    {"p": plo_id, "o": outcome_id},
                ).lastrowid
            )
        )
        conn.execute(
            text(
                "INSERT INTO plo_outcome_mapping_version (mapping_id, version_no,"
                " effective_from_term_id, effective_from_seq, revision_no, active)"
                " VALUES (:m, :v, :t, :s, :r, :a)"
            ),
            {
                "m": mapping_id,
                "v": next_version_no(conn, "plo_outcome_mapping_version", mapping_id),
                "t": term.id,
                "s": term.sequence,
                "r": rev.revision_no,
                "a": active,
            },
        )
        write_audit(
            ctx,
            conn,
            "plo_outcome_mapping_changed",
            "plo_outcome_mapping",
            mapping_id,
            revision_no=rev.revision_no,
            new={
                "plo_id": plo_id,
                "outcome_id": outcome_id,
                "active": active,
                "effective_from_term": term.code,
            },
        )
        return mapping_id


# --- Expected evidence (AC-10.4; D-029: a minimal model) -----------------------------------


def expected_evidence(
    conn: Connection, program_id: int, *, term_id: int | None, period_id: int | None
) -> list[int]:
    if (term_id is None) == (period_id is None):
        raise Invalid("Choose a term or a period.")
    return [
        int(c)
        for c in conn.execute(
            text(
                "SELECT clo_id FROM expected_evidence WHERE program_id = :g"
                " AND term_key = :t AND period_key = :p ORDER BY clo_id"
            ),
            {"g": program_id, "t": term_id or 0, "p": period_id or 0},
        ).scalars()
    ]


def set_expected_evidence(
    conn: Connection,
    ctx: Context,
    program_id: int,
    *,
    term_id: int | None,
    period_id: int | None,
    clo_ids: list[int],
) -> dict[str, list[int]]:
    """Designate exactly these CLOs as expected to produce evidence for the term or period
    (MAP-006). Each CLO must belong to a course in the program's curriculum."""
    current = set(expected_evidence(conn, program_id, term_id=term_id, period_id=period_id))
    wanted = set(clo_ids)
    if (
        term_id is not None
        and conn.execute(text("SELECT id FROM term WHERE id = :t"), {"t": term_id}).one_or_none()
        is None
    ):
        raise Invalid("The term does not exist.")
    if (
        period_id is not None
        and conn.execute(
            text("SELECT id FROM period WHERE id = :p"), {"p": period_id}
        ).one_or_none()
        is None
    ):
        raise Invalid("The period does not exist.")
    added, removed = sorted(wanted - current), sorted(current - wanted)
    if added:
        valid = set(
            conn.execute(
                text(
                    "SELECT c.id FROM clo c JOIN program_course pc ON pc.course_id = c.course_id"
                    " WHERE pc.program_id = :g AND c.id IN :ids"
                ).bindparams(bindparam("ids", expanding=True)),
                {"g": program_id, "ids": added},
            ).scalars()
        )
        if set(added) - valid:
            raise Invalid("Every expected CLO must belong to a course in the program's curriculum.")
    for clo_id in added:
        conn.execute(
            text(
                "INSERT INTO expected_evidence (program_id, clo_id, term_id, period_id,"
                " designated_by, designated_at) VALUES (:g, :c, :t, :p, :u, UTC_TIMESTAMP(6))"
            ),
            {"g": program_id, "c": clo_id, "t": term_id, "p": period_id, "u": ctx.actor.user_id},
        )
    if removed:
        conn.execute(
            text(
                "DELETE FROM expected_evidence WHERE program_id = :g AND term_key = :t"
                " AND period_key = :p AND clo_id IN :ids"
            ).bindparams(bindparam("ids", expanding=True)),
            {"g": program_id, "t": term_id or 0, "p": period_id or 0, "ids": removed},
        )
    if added or removed:
        write_audit(
            ctx,
            conn,
            "expected_evidence_changed",
            "program",
            program_id,
            new={"term_id": term_id, "period_id": period_id, "added": added, "removed": removed},
        )
    return {"added": added, "removed": removed}


# --- The curriculum map and gap analysis (AC-10.2, AC-10.3 part, AC-10.5) ------------------


def curriculum_map(
    conn: Connection, program_id: int, term_id: int, revision: int | None = None
) -> dict[str, Any]:
    """For the term: the courses in the curriculum (course–program), their CLOs in effect
    (course–CLO), the program's PLOs in effect, the CLO–PLO mappings in effect and the
    PLO–framework-outcome mappings in effect (AC-10.5), with the gap analysis (AC-10.2).
    Cells are "addressed in the curriculum"; evidence collected comes with I-7."""
    program = conn.execute(
        text("SELECT id, owning_unit_id FROM program WHERE id = :g"), {"g": program_id}
    ).one_or_none()
    if program is None:
        raise NotFound("The program does not exist.")
    params = {
        "program": program_id,
        "seq": term_sequence(conn, term_id),
        "rev": bound(conn, revision),
    }
    courses = [
        {**dict(r._mapping), "shared": r.owning_unit_id != program.owning_unit_id}
        for r in conn.execute(
            text(
                "SELECT co.id, co.subject, co.number, co.title, co.owning_unit_id,"  # noqa: S608
                " ou.name AS owning_unit_name, pv.requirement FROM program_course pc"
                " JOIN program_course_version pv ON pv.id = "
                + in_effect_sql("program_course_version", "x", "pc.id")
                + " JOIN course co ON co.id = pc.course_id"
                " JOIN org_unit ou ON ou.id = co.owning_unit_id"
                " WHERE pc.program_id = :program AND pv.active = 1"
                " ORDER BY co.subject, co.number"
            ),
            params,
        ).all()
    ]
    course_ids = {c["id"] for c in courses}
    clos = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT c.id, c.course_id, v.id AS version_id, v.code, v.description"  # noqa: S608
                " FROM clo c JOIN clo_version v ON v.id = "
                + in_effect_sql("clo_version", "x", "c.id")
                + " JOIN program_course pc ON pc.course_id = c.course_id"
                " AND pc.program_id = :program"
                " WHERE v.status = 'active' ORDER BY c.course_id, v.code, c.id"
            ),
            params,
        ).all()
        if r.course_id in course_ids
    ]
    plos = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT p.id, v.id AS version_id, v.code, v.title FROM plo p"  # noqa: S608
                " JOIN plo_version v ON v.id = "
                + in_effect_sql("plo_version", "x", "p.id")
                + " WHERE p.program_id = :program AND v.status = 'active' ORDER BY v.code, p.id"
            ),
            params,
        ).all()
    ]
    mappings = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT m.id, m.clo_id, m.plo_id, v.confirmation FROM clo_plo_mapping m"  # noqa: S608
                " JOIN clo_plo_mapping_version v ON v.id = "
                + in_effect_sql("clo_plo_mapping_version", "x", "m.id")
                + " WHERE m.program_id = :program AND v.active = 1 ORDER BY m.id"
            ),
            params,
        ).all()
    ]
    outcome_links = [
        dict(r._mapping)
        for r in conn.execute(
            text(
                "SELECT m.plo_id, o.id AS outcome_id, o.code AS outcome_code,"  # noqa: S608
                " f.name AS framework_name, fv.label AS framework_version"
                " FROM plo_outcome_mapping m JOIN plo p ON p.id = m.plo_id"
                " JOIN plo_outcome_mapping_version v ON v.id = "
                + in_effect_sql("plo_outcome_mapping_version", "x", "m.id")
                + " JOIN accreditation_outcome o ON o.id = m.outcome_id"
                " JOIN framework_version fv ON fv.id = o.framework_version_id"
                " JOIN framework f ON f.id = fv.framework_id"
                " WHERE p.program_id = :program AND v.active = 1 ORDER BY o.code"
            ),
            params,
        ).all()
    ]
    return {
        "courses": courses,
        "clos": clos,
        "plos": plos,
        "mappings": mappings,
        "outcome_mappings": outcome_links,
        "gaps": gaps(clos, plos, mappings),
    }


def gaps(
    clos: list[dict[str, Any]], plos: list[dict[str, Any]], mappings: list[dict[str, Any]]
) -> dict[str, Any]:
    """AC-10.2. A mapping *contributes* when it is confirmed and its CLO is in effect in a
    course of the curriculum at the term. Several paths are informational: evidence is
    still counted once (BR-R04)."""
    clo_ids = {c["id"] for c in clos}
    course_of = {c["id"]: c["course_id"] for c in clos}
    mapped_plos = {m["plo_id"] for m in mappings}
    mapped_clos = {m["clo_id"] for m in mappings if m["clo_id"] in clo_ids}
    contributing: dict[int, set[int]] = {}
    for m in mappings:
        if m["confirmation"] == "confirmed" and m["clo_id"] in clo_ids:
            contributing.setdefault(m["plo_id"], set()).add(m["clo_id"])
    return {
        "unmapped_plos": [p["id"] for p in plos if p["id"] not in mapped_plos],
        "unmapped_clos": [c["id"] for c in clos if c["id"] not in mapped_clos],
        "plos_without_contributing_courses": [
            p["id"] for p in plos if p["id"] in mapped_plos and p["id"] not in contributing
        ],
        "plos_with_several_paths": [
            {
                "plo_id": p["id"],
                "clo_ids": sorted(contributing[p["id"]]),
                "course_count": len({course_of[c] for c in contributing[p["id"]]}),
            }
            for p in plos
            if len(contributing.get(p["id"], ())) > 1
        ],
    }
