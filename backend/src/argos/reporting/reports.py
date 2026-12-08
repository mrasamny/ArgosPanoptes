"""Section, course and program report models (I-7; AC-29.5, AC-29.6, AC-30.1 – AC-30.3,
AC-23.1 – AC-23.3, AC-24.1, AC-25.1, AC-06.3, AC-09.3, AC-10.3, AC-10.4; UI design §11).

Every model here is **unfiltered**: it holds everything a full-detail viewer may see. The API
passes each one through `reporting.visibility` before serializing it (architecture §11), so
no route can return section or instrument detail to a restricted viewer.

Scope: one term, with or without its sessions (AC-05.2). Basis: `official` (finalized units
at their finalization revision, BR-R05) or `preliminary` (current evidence, labelled).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import Connection, bindparam, text

from argos import engine as calc
from argos.curriculum.common import in_effect_sql, term_sequence
from argos.db.revision import current_revision
from argos.errors import Invalid, NotFound
from argos.reporting import model
from argos.resolution import service as resolution
from argos.resolution.service import Reached, Unit


def _term(conn: Connection, term_id: int) -> Any:
    row = conn.execute(
        text("SELECT id, code, name, parent_term_id FROM term WHERE id = :t"), {"t": term_id}
    ).one_or_none()
    if row is None:
        raise NotFound("The term does not exist.")
    if row.parent_term_id is not None:
        raise Invalid("Choose a term; its sessions can be included.")
    return row


def _scope(conn: Connection, term_id: int, sessions: bool, basis: str) -> dict[str, Any]:
    term = _term(conn, term_id)
    if basis not in resolution.BASES:
        raise Invalid("The basis must be 'official' or 'preliminary'.")
    return {
        "basis": basis,
        "term_id": term_id,
        "term": term.name,
        "sessions": sessions,
        "methodology_version": calc.METHODOLOGY_VERSION,
        "limitations": model.LIMITATIONS,
    }


def _rev(conn: Connection, rev: int | None) -> int:
    return current_revision(conn) if rev is None else rev


def report_revision(conn: Connection, units: list[Unit]) -> int:
    """The revision a report's descriptive metadata (CLOs, PLOs, the curriculum, codes) is
    read at: for official results, the latest finalization revision among the contributing
    units, so a curriculum edit after finalization cannot change an official report
    (REV-037 I7-003); for preliminary results, the current revision."""
    official = [u.asof for u in units if u.status == "finalized"]
    return max(official) if official else current_revision(conn)


def _clos(
    conn: Connection, course_ids: list[int], term_id: int, rev: int | None = None
) -> dict[int, Any]:
    """CLO identities of the courses with their version in effect at the term (any status)."""
    if not course_ids:
        return {}
    params = {"seq": term_sequence(conn, term_id), "rev": _rev(conn, rev)}
    rows = conn.execute(
        text(
            "SELECT c.id, c.course_id, v.code, v.description, v.status,"  # noqa: S608
            " CONCAT(co.subject, ' ', co.number) AS course FROM clo c"
            " JOIN course co ON co.id = c.course_id JOIN clo_version v ON v.id = "
            + in_effect_sql("clo_version", "x", "c.id")
            + " WHERE c.course_id IN :courses ORDER BY co.subject, co.number, v.code"
        ).bindparams(bindparam("courses", expanding=True)),
        {**params, "courses": course_ids},
    ).all()
    return {int(r.id): r for r in rows}


def _names(reached: list[Reached], units: dict[int, Unit], clos: dict[int, Any]) -> model.Names:
    names = model.Names()
    for r in reached:
        u = units[r.unit_id]
        names.instruments[f"instrument:{r.instrument_id}"] = model.Source(
            r.instrument_name, u.course_id, u.course_code, u.unit_id, u.label
        )
    for clo_id, c in clos.items():
        names.clos[f"clo:{clo_id}"] = f"{c.course} {c.code}"
    return names


def _evidence(
    conn: Connection, units: list[Unit]
) -> tuple[list[Reached], dict[int, calc.Dataset], dict[int, Unit]]:
    by_id = {u.unit_id: u for u in units}
    reached = [r for u in units for r in resolution.unit_clo_evidence(conn, u)]
    data = resolution.datasets(
        conn,
        reached,
        course={u.course_id: u.course_code for u in units},
        unit={u.unit_id: u.label for u in units},
    )
    return reached, data, by_id


def _withheld(conn: Connection, unit_ids: list[int]) -> set[int]:
    if not unit_ids:
        return set()
    return {
        int(r.reporting_unit_id)
        for r in conn.execute(
            text(
                "SELECT DISTINCT reporting_unit_id FROM withheld_record"
                " WHERE reporting_unit_id IN :ids"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": unit_ids},
        ).all()
    }


def _all_units(conn: Connection, terms: list[int], course_ids: list[int]) -> list[Any]:
    """Every unit of the courses in the terms, whatever its status: for coverage lists."""
    if not course_ids:
        return []
    return list(
        conn.execute(
            text(
                resolution._UNIT_LABEL + " WHERE ru.term_id IN :terms AND ru.course_id IN :courses"
                " ORDER BY co.subject, co.number, ru.id"
            ).bindparams(bindparam("terms", expanding=True), bindparam("courses", expanding=True)),
            {"terms": terms, "courses": course_ids},
        ).all()
    )


def _has_evidence(conn: Connection, unit_ids: list[int]) -> set[int]:
    if not unit_ids:
        return set()
    return {
        int(r.reporting_unit_id)
        for r in conn.execute(
            text(
                "SELECT DISTINCT reporting_unit_id FROM evidence_version"
                " WHERE reporting_unit_id IN :ids"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": unit_ids},
        ).all()
    }


# --- Section report (AC-29.5) ---------------------------------------------------------------


def section_report(conn: Connection, unit_id: int, basis: str) -> dict[str, Any]:
    """Per CLO of the unit's course: result card, distribution, contribution by instrument
    and exclusions by reason, with the unit's status (AC-29.5)."""
    row = conn.execute(
        text(resolution._UNIT_LABEL + " WHERE ru.id = :u"),
        {"u": unit_id},
    ).one_or_none()
    if row is None:
        raise NotFound("The section does not exist.")
    term_id = int(row.term_id)
    status = conn.execute(
        text(
            "SELECT status FROM unit_assessment WHERE reporting_unit_id = :u"
            " ORDER BY cycle_no DESC LIMIT 1"
        ),
        {"u": unit_id},
    ).scalar_one()
    unit = resolution.one_unit(conn, unit_id, basis)
    units = [] if unit is None else [unit]
    reached, data, by_id = _evidence(conn, units)
    program_id = _responsible(conn, int(row.course_id))
    rev = report_revision(conn, units)
    clos = _clos(conn, [int(row.course_id)], term_id, rev)
    names = _names(reached, by_id, clos)
    out = []
    reached_clos = {r.clo_id for r in reached}
    for clo_id, c in clos.items():
        # A CLO the read evidence reaches is reported even if discontinued since (I7-003).
        if c.status != "active" and clo_id not in reached_clos:
            continue
        ids = sorted({r.evidence_version_id for r in reached if r.clo_id == clo_id})
        result = calc.outcome_result(
            [data[i] for i in ids],
            model.configuration(conn, term_id, clo_id=clo_id, program_id=program_id, revision=rev),
        )
        out.append(
            {
                "clo_id": clo_id,
                "code": c.code,
                "description": c.description,
                "card": model.card(result, names),
                "exclusions": resolution.exclusions(conn, ids),
            }
        )
    return {
        "basis": basis,
        "unit_id": unit_id,
        "label": resolution._label(row),
        "course_id": int(row.course_id),
        "status": status,
        "included": unit is not None,
        "withheld": bool(_withheld(conn, [unit_id])),
        "methodology_version": calc.METHODOLOGY_VERSION,
        "limitations": model.LIMITATIONS,
        "clos": out,
    }


def _responsible(conn: Connection, course_id: int) -> int | None:
    value = conn.execute(
        text("SELECT responsible_program_id FROM course WHERE id = :c"), {"c": course_id}
    ).scalar_one_or_none()
    return None if value is None else int(value)


# --- Course report (AC-21.3, AC-29.5, AC-29.6) ----------------------------------------------


def course_report(
    conn: Connection, course_id: int, term_id: int, sessions: bool, basis: str
) -> dict[str, Any]:
    """The course's CLO results pooled over its units (never averaging section means,
    AC-21.3), each with a breakdown by unit, and each unit's instruments and observation
    counts, with the note when the units used different instruments (AC-29.6, MR-45)."""
    scope = _scope(conn, term_id, sessions, basis)
    course = conn.execute(
        text("SELECT id, subject, number, title FROM course WHERE id = :c"), {"c": course_id}
    ).one_or_none()
    if course is None:
        raise NotFound("The course does not exist.")
    terms = resolution.term_ids(conn, term_id, sessions)
    units = resolution.units(conn, terms, basis, course_ids=[course_id])
    reached, data, by_id = _evidence(conn, units)
    rev = report_revision(conn, units)
    clos = _clos(conn, [course_id], term_id, rev)
    names = _names(reached, by_id, clos)
    program_id = _responsible(conn, course_id)
    reached_clos = {r.clo_id for r in reached}

    unit_rows = []
    instrument_sets = []
    for u in units:
        own = [r for r in reached if r.unit_id == u.unit_id]
        per_instrument: dict[str, set[int]] = defaultdict(set)
        for r in own:
            per_instrument[r.instrument_name].add(r.evidence_version_id)
        instruments = [
            {"name": name, "n": sum(data[i].n for i in ids)}
            for name, ids in sorted(per_instrument.items())
        ]
        instrument_sets.append(frozenset(" ".join(n.split()).casefold() for n in per_instrument))
        unit_rows.append(
            {
                "unit_id": u.unit_id,
                "label": u.label,
                "status": u.status,
                "n": sum(data[i].n for i in {r.evidence_version_id for r in own}),
                "instruments": instruments,
            }
        )
    out = []
    for clo_id, c in clos.items():
        if c.status != "active" and clo_id not in reached_clos:
            continue
        ids = sorted({r.evidence_version_id for r in reached if r.clo_id == clo_id})
        cfg = model.configuration(conn, term_id, clo_id=clo_id, program_id=program_id, revision=rev)
        result = calc.outcome_result([data[i] for i in ids], cfg)
        breakdown = []
        for u in units:
            own_ids = sorted(
                {
                    r.evidence_version_id
                    for r in reached
                    if r.clo_id == clo_id and r.unit_id == u.unit_id
                }
            )
            if not own_ids:
                continue
            breakdown.append(
                {
                    "unit_id": u.unit_id,
                    "label": u.label,
                    **model.brief(
                        model.card(calc.outcome_result([data[i] for i in own_ids], cfg), names)
                    ),
                }
            )
        out.append(
            {
                "clo_id": clo_id,
                "code": c.code,
                "description": c.description,
                "card": model.card(result, names),
                "units": breakdown,
            }
        )
    all_units = _all_units(conn, terms, [course_id])
    withheld = _withheld(conn, [int(r.id) for r in all_units])
    return {
        **scope,
        "course_id": course_id,
        "course": f"{course.subject} {course.number}",
        "title": course.title,
        "units": unit_rows,
        "like_for_like": len(set(instrument_sets)) <= 1,
        "note": None
        if len(set(instrument_sets)) <= 1
        else "Sections used different instruments; results are not like-for-like.",
        "withheld": [
            {"unit_id": int(r.id), "label": resolution._label(r)}
            for r in all_units
            if int(r.id) in withheld
        ],
        "clos": out,
    }


# --- Program report (AC-30.1 – AC-30.3, AC-23, AC-24, AC-25, AC-06.3, AC-10.3) -------------


def _program(conn: Connection, program_id: int) -> Any:
    row = conn.execute(
        text("SELECT id, code, name, status FROM program WHERE id = :p"), {"p": program_id}
    ).one_or_none()
    if row is None:
        raise NotFound("The program does not exist.")
    return row


def _curriculum(
    conn: Connection, program_id: int, term_id: int, rev: int | None = None
) -> list[int]:
    """Courses in the program's curriculum at the term."""
    params = {"p": program_id, "seq": term_sequence(conn, term_id), "rev": _rev(conn, rev)}
    return [
        int(r.course_id)
        for r in conn.execute(
            text(
                "SELECT pc.course_id FROM program_course pc JOIN program_course_version v"  # noqa: S608
                " ON v.id = "
                + in_effect_sql("program_course_version", "x", "pc.id")
                + " WHERE pc.program_id = :p AND v.active = 1"
            ),
            params,
        ).all()
    ]


def _plos(conn: Connection, program_id: int, term_id: int, rev: int | None = None) -> list[Any]:
    """The program's PLOs with their version in effect at the term (any status)."""
    params = {"p": program_id, "seq": term_sequence(conn, term_id), "rev": _rev(conn, rev)}
    return list(
        conn.execute(
            text(
                "SELECT p.id, v.code, v.title, v.status FROM plo p JOIN plo_version v ON v.id = "  # noqa: S608
                + in_effect_sql("plo_version", "x", "p.id")
                + " WHERE p.program_id = :p ORDER BY v.code, p.id"
            ),
            params,
        ).all()
    )


def _mapped_clos(
    conn: Connection, program_id: int, term_id: int, rev: int | None = None
) -> dict[int, set[int]]:
    """For each PLO, the CLOs the program maps to it at the term (active, confirmed, the CLO
    active and its course in the curriculum): m in "n of m mapped" (MR-26, MR-39)."""
    params = {"p": program_id, "seq": term_sequence(conn, term_id), "rev": _rev(conn, rev)}
    out: dict[int, set[int]] = defaultdict(set)
    for r in conn.execute(
        text(
            "SELECT m.plo_id, m.clo_id FROM clo_plo_mapping m JOIN clo c ON c.id = m.clo_id"  # noqa: S608
            " JOIN clo_plo_mapping_version v ON v.id = "
            + in_effect_sql("clo_plo_mapping_version", "x", "m.id")
            + " JOIN clo_version cv ON cv.id = "
            + in_effect_sql("clo_version", "y", "m.clo_id")
            + " JOIN program_course pc ON pc.program_id = m.program_id"
            " AND pc.course_id = c.course_id JOIN program_course_version iv ON iv.id = "
            + in_effect_sql("program_course_version", "w", "pc.id")
            + " WHERE m.program_id = :p AND v.active = 1 AND v.confirmation = 'confirmed'"
            " AND cv.status = 'active' AND iv.active = 1"
        ),
        params,
    ).all():
        out[int(r.plo_id)].add(int(r.clo_id))
    return out


def expected_clos(conn: Connection, program_id: int, term_id: int) -> set[int]:
    """CLOs the program designated as expected to produce evidence this term (AC-10.4)."""
    return {
        int(r.clo_id)
        for r in conn.execute(
            text("SELECT clo_id FROM expected_evidence WHERE program_id = :p AND term_id = :t"),
            {"p": program_id, "t": term_id},
        ).all()
    }


def _outcome_codes(
    conn: Connection, plo_id: int, term_id: int, rev: int | None = None
) -> list[str]:
    """The framework outcome codes the PLO is mapped to at the term (AC-09.3)."""
    params = {"plo": plo_id, "seq": term_sequence(conn, term_id), "rev": _rev(conn, rev)}
    return [
        r.code
        for r in conn.execute(
            text(
                "SELECT o.code FROM plo_outcome_mapping m"  # noqa: S608
                " JOIN accreditation_outcome o ON o.id = m.outcome_id"
                " JOIN plo_outcome_mapping_version v ON v.id = "
                + in_effect_sql("plo_outcome_mapping_version", "x", "m.id")
                + " WHERE m.plo_id = :plo AND v.active = 1 ORDER BY o.code"
            ),
            params,
        ).all()
    ]


def _sharing(
    conn: Connection, course_ids: list[int], term_id: int, program_id: int, rev: int | None = None
) -> dict[int, list[str]]:
    """For each course, the other programs whose curriculum includes it at the term (AC-30.3)."""
    if not course_ids:
        return {}
    params = {"seq": term_sequence(conn, term_id), "rev": _rev(conn, rev), "p": program_id}
    out: dict[int, list[str]] = defaultdict(list)
    for r in conn.execute(
        text(
            "SELECT pc.course_id, p.code FROM program_course pc"  # noqa: S608
            " JOIN program p ON p.id = pc.program_id"
            " JOIN program_course_version v ON v.id = "
            + in_effect_sql("program_course_version", "x", "pc.id")
            + " WHERE pc.course_id IN :courses AND v.active = 1 AND pc.program_id <> :p"
            " ORDER BY p.code"
        ).bindparams(bindparam("courses", expanding=True)),
        {**params, "courses": course_ids},
    ).all():
        out[int(r.course_id)].append(r.code)
    return out


def _course_clo_n(
    reached: list[Reached], data: dict[int, calc.Dataset], clos: dict[int, Any]
) -> dict[int, dict[int, int]]:
    sets: dict[int, set[int]] = defaultdict(set)
    for r in reached:
        sets[r.clo_id].add(r.evidence_version_id)
    out: dict[int, dict[int, int]] = defaultdict(dict)
    for clo_id, c in clos.items():
        if c.status == "active" or clo_id in sets:
            out[int(c.course_id)][clo_id] = sum(data[i].n for i in sets.get(clo_id, set()))
    return dict(out)


def program_report(
    conn: Connection,
    program_id: int,
    term_id: int,
    sessions: bool,
    basis: str,
    *,
    terms: list[int] | None = None,
    pinned: dict[int, int] | None = None,
    expected: set[int] | None = None,
    revision: int | None = None,
) -> dict[str, Any]:
    """Per PLO: the result card (attainment, N, datasets, sections, % at or above the
    threshold, targets, coverage, the diagnostic, contributions and indicators, AC-30.1), its
    framework outcome codes (AC-09.3), withheld sections (AC-15.4, AC-23.3) and the trace
    (AC-30.2). With the contributing courses (AC-06.3), the curriculum map's "addressed" and
    "evidence collected" (AC-10.3), shared-course evidence (AC-30.3) and coverage of units.

    For a snapshot (I-8): `terms` are a period's terms (one term and some of its sessions);
    `pinned` and `expected` are a manifest's units with their finalization revisions and its
    expected CLOs, so the report can be reproduced exactly (AC-28.2)."""
    scope = _scope(conn, term_id, sessions, basis)
    program = _program(conn, program_id)
    if terms is None:
        terms = resolution.term_ids(conn, term_id, sessions)
    # Units are kept when the program reaches them at their own revision, so a curriculum
    # edit after finalization changes no official result (BR-R05; REV-037 I7-003); the
    # report's metadata is read at the report revision, plus whatever the evidence reaches.
    candidates = resolution.units(conn, terms, basis, pinned=pinned)
    rev = report_revision(conn, candidates) if revision is None else revision
    courses = _curriculum(conn, program_id, term_id, rev)
    all_paths = {u.unit_id: resolution.program_paths(conn, program_id, u) for u in candidates}
    units = [u for u in candidates if u.course_id in courses or all_paths[u.unit_id]]
    courses = sorted(set(courses) | {u.course_id for u in units})
    reached, data, by_id = _evidence(conn, units)
    clos = _clos(conn, courses, term_id, rev)
    names = _names(reached, by_id, clos)
    paths = {u.unit_id: all_paths[u.unit_id] for u in units}
    mapped = _mapped_clos(conn, program_id, term_id, rev)
    if expected is None:
        expected = expected_clos(conn, program_id, term_id)
    shared = _sharing(conn, courses, term_id, program_id, rev)
    all_units = _all_units(conn, terms, courses)
    all_ids = [int(r.id) for r in all_units]
    withheld = _withheld(conn, all_ids)
    with_evidence = _has_evidence(conn, all_ids)

    plos = []
    collected: set[tuple[int, int]] = set()
    reached_plos = {plo for p in paths.values() for _, plo in p}
    for plo in _plos(conn, program_id, term_id, rev):
        pid = int(plo.id)
        if plo.status != "active" and pid not in reached_plos:
            continue
        reaching = [r for r in reached if (r.clo_id, pid) in paths[r.unit_id]]
        # Each CLO's course-level pool for the diagnostic and coverage holds only evidence
        # whose own unit's path reaches this PLO: the same evidence as the official result
        # (MR-39; REV-037 I7-002).
        clo_sets: dict[int, set[int]] = defaultdict(set)
        for r in reaching:
            clo_sets[r.clo_id].add(r.evidence_version_id)
        ids = sorted({r.evidence_version_id for r in reaching})
        plo_clos = sorted(mapped.get(pid, set()) | {r.clo_id for r in reaching})
        mapped_pools = {
            f"clo:{c}": [data[i] for i in sorted(clo_sets.get(c, set()))] for c in plo_clos
        }
        cfg = model.configuration(conn, term_id, program_id=program_id, plo_id=pid, revision=rev)
        result = calc.outcome_result(
            [data[i] for i in ids],
            cfg,
            mapped_clos=mapped_pools,
            expected_clos={f"clo:{c}" for c in expected if c in plo_clos} or None,
        )
        for c in plo_clos:
            if any(data[i].n > 0 for i in clo_sets.get(c, set())):
                collected.add((c, pid))
        plo_units = {r.unit_id for r in reaching}
        plo_courses = {clos[c].course_id for c in plo_clos if c in clos}
        trace = []
        for c in plo_clos:
            if c not in clos:
                continue
            course_id = int(clos[c].course_id)
            clo_ids = sorted(
                i
                for i in clo_sets.get(c, set())
                if any(r.evidence_version_id == i and (c, pid) in paths[r.unit_id] for r in reached)
            )
            node_cfg = model.configuration(
                conn, term_id, clo_id=c, program_id=program_id, revision=rev
            )
            node = model.card(calc.outcome_result([data[i] for i in clo_ids], node_cfg), names)
            sections = []
            for u in units:
                if u.course_id != course_id:
                    continue
                own = [
                    r
                    for r in reached
                    if r.unit_id == u.unit_id and r.clo_id == c and (c, pid) in paths[u.unit_id]
                ]
                if not own:
                    continue
                own_ids = sorted({r.evidence_version_id for r in own})
                instruments: dict[int, dict[str, Any]] = {}
                for r in own:
                    entry = instruments.setdefault(
                        r.instrument_id,
                        {
                            "name": r.instrument_name,
                            "selection_mode": r.selection_mode,
                            "datasets": {},
                        },
                    )
                    d = data[r.evidence_version_id]
                    entry["datasets"][r.evidence_version_id] = {
                        "component": r.component_title,
                        "n": d.n,
                        "mean_display": model.fixed(d.distribution.mean),
                    }
                sections.append(
                    {
                        "unit_id": u.unit_id,
                        "label": u.label,
                        **model.brief(
                            model.card(
                                calc.outcome_result([data[i] for i in own_ids], node_cfg), names
                            )
                        ),
                        "instruments": [
                            {
                                "name": v["name"],
                                "selection_mode": v["selection_mode"],
                                "n": sum(x["n"] for x in v["datasets"].values()),
                                "datasets": list(v["datasets"].values()),
                            }
                            for v in instruments.values()
                        ],
                    }
                )
            # AC-28.3: units finalized at different revisions can read different versions of
            # the CLO; the node says so when its pooled result combines them.
            versions = {
                r.clo_version_id
                for r in reached
                if r.clo_id == c and r.evidence_version_id in clo_ids
            }
            trace.append(
                {
                    "clo_id": c,
                    "code": clos[c].code,
                    "course_id": course_id,
                    "course": clos[c].course,
                    "shared_with": shared.get(course_id, []),
                    **model.brief(node),
                    "definitions": len(versions),
                    "sections": sections,
                }
            )
        plos.append(
            {
                "plo_id": pid,
                "code": plo.code,
                "title": plo.title,
                "outcome_codes": _outcome_codes(conn, pid, term_id, rev),
                "card": model.card(result, names),
                "sections": len(plo_units),
                "withheld_sections": sum(
                    1
                    for r in all_units
                    if int(r.id) in withheld and int(r.course_id) in plo_courses
                ),
                "trace": trace,
            }
        )

    contributing = sorted({r.course_id for r in reached if data[r.evidence_version_id].n > 0})
    course_codes = {int(r.course_id): f"{r.subject} {r.number}" for r in all_units}
    for c in courses:
        if c not in course_codes:
            course_codes[c] = conn.execute(
                text("SELECT CONCAT(subject, ' ', number) FROM course WHERE id = :c"), {"c": c}
            ).scalar_one()
    coverage_map = [
        {
            "plo_id": pid,
            "clo_id": c,
            "clo": f"{clos[c].course} {clos[c].code}",
            "course_id": int(clos[c].course_id),
            "addressed": True,
            "evidence_collected": (c, pid) in collected,
            "expected": c in expected,
        }
        for pid, cs in sorted(mapped.items())
        for c in sorted(cs)
        if c in clos
    ]
    return {
        **scope,
        "program_id": program_id,
        "program": program.code,
        "program_name": program.name,
        "program_status": program.status,
        "plos": plos,
        "contributing_courses": [
            {"course_id": c, "course": course_codes.get(c, ""), "shared_with": shared.get(c, [])}
            for c in contributing
        ],
        "coverage_map": coverage_map,
        "units": [
            {
                "unit_id": int(r.id),
                "course_id": int(r.course_id),
                "label": resolution._label(r),
                "state": "withheld"
                if int(r.id) in withheld
                else "evidence"
                if int(r.id) in with_evidence
                else "never_imported",
            }
            for r in all_units
        ],
        # Course-level N of each reportable CLO, exactly as the course report computes it, so
        # the visibility filter can hide the same CLOs in both reports (REV-038 I7-001).
        # Removed by the filter; never serialized.
        "course_clo_n": _course_clo_n(reached, data, clos),
        # The units an official report pooled, with the revision each was read at, and the
        # revision its metadata was read at: a snapshot's manifest records both (I-8).
        # Removed by the filter; never serialized.
        "pinned": {u.unit_id: u.asof for u in units} if basis == "official" else {},
        "report_revision": rev,
        "caution": "Results from different programs use different mappings and evidence; they"
        " are not rankings and are not comparable as such.",
    }
