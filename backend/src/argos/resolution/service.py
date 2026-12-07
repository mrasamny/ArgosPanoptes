"""Distinct-evidence resolution (I-6, I-7; database design §8; architecture §10.2).

**Units in scope.** A report covers the reporting units of a term, with or without its
sessions (AC-05.2; MR-34; multi-term periods are post-MVP, CAL-012). Each unit is read at an
*as-of revision* and at its term's sequence (a session reads its parent term's, MR-17):

- **official** (BR-R05, MR-16): only units whose latest finalized cycle exists, read at that
  cycle's finalization revision; a unit reopened since keeps its finalized results until it
  is finalized again (D-103 (a));
- **preliminary** (database design §8.3): each unit's current cycle in any status except
  "not required", read at the current revision.

A unit held for a purge contributes nothing.

**E(CLO) of a unit** is the latest version, at or before the as-of revision, of every
dataset of the unit's **direct** instruments whose component has an **active** mapping to
the CLO, the CLO being in effect and active at the unit's term. **E(PLO) of a program** adds,
per unit, the program's own CLO→PLO mappings in effect, active and confirmed at the unit's
term and revision, with the PLO active and the course in the program's curriculum then
(§8.1). Every result is a set of evidence-version identifiers, so a dataset reached through
several paths counts once (BR-R04, MR-20).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import Connection, bindparam, text

from argos.curriculum.common import in_effect_sql, term_sequence
from argos.db.revision import current_revision
from argos.engine import Dataset, Mode, Source

BASES = ("official", "preliminary")


@dataclass(frozen=True)
class Unit:
    """A reporting unit in a report's scope, with the revision it is read at."""

    unit_id: int
    course_id: int
    term_id: int
    seq: int
    asof: int
    status: str
    label: str
    course_code: str


@dataclass(frozen=True)
class Reached:
    """One evidence version reaching one CLO, with what contribution analysis needs."""

    evidence_version_id: int
    clo_id: int
    instrument_id: int
    instrument_name: str
    selection_mode: str
    group_graded: bool
    component_id: int
    component_title: str
    max_score: Decimal
    min_score: Decimal
    unit_id: int = 0
    course_id: int = 0
    clo_version_id: int = 0
    mapping_version_id: int = 0
    instrument_version_id: int = 0


def term_ids(conn: Connection, term_id: int, sessions: bool) -> list[int]:
    """The term, and its sessions when asked (AC-05.2)."""
    ids = [term_id]
    if sessions:
        ids += [
            int(r.id)
            for r in conn.execute(
                text("SELECT id FROM term WHERE parent_term_id = :t ORDER BY sequence, id"),
                {"t": term_id},
            ).all()
        ]
    return ids


_UNIT_LABEL = (
    "SELECT ru.id, ru.course_id, ru.term_id, co.subject, co.number, s.section_number,"
    " g.label AS group_label FROM reporting_unit ru JOIN course co ON co.id = ru.course_id"
    " LEFT JOIN section s ON s.id = ru.section_id"
    " LEFT JOIN section_group g ON g.id = ru.section_group_id"
)


def _label(r: Any) -> str:
    course = f"{r.subject} {r.number}"
    if r.section_number is not None:
        return f"{course}-{r.section_number}"
    return f"{course} {r.group_label}"


def units(
    conn: Connection,
    terms: list[int],
    basis: str,
    *,
    course_ids: list[int] | None = None,
    unit_ids: list[int] | None = None,
    pinned: dict[int, int] | None = None,
) -> list[Unit]:
    """The units of the terms (optionally of some courses, or some units) that contribute
    under the basis, each with its as-of revision. `pinned` (official only) fixes the units
    and their finalization revisions, as a snapshot's manifest records them, so a snapshot
    can be reproduced after its units are reopened and finalized again (AC-28.2)."""
    if basis not in BASES:
        raise ValueError(basis)
    if pinned is not None:
        unit_ids = sorted(pinned)
    where = ["ru.term_id IN :terms"]
    params: dict[str, Any] = {"terms": terms}
    if course_ids is not None:
        where.append("ru.course_id IN :courses")
        params["courses"] = course_ids or [0]
    if unit_ids is not None:
        where.append("ru.id IN :units")
        params["units"] = unit_ids or [0]
    sql = text(
        _UNIT_LABEL  # noqa: S608
        + " WHERE "
        + " AND ".join(where)
        + " AND NOT EXISTS (SELECT 1 FROM purge_hold h WHERE h.reporting_unit_id = ru.id)"
        " ORDER BY co.subject, co.number, ru.id"
    ).bindparams(*(bindparam(k, expanding=True) for k in params))
    now = current_revision(conn)
    out = []
    for r in conn.execute(sql, params).all():
        if pinned is not None:
            asof, status = pinned[int(r.id)], "finalized"
        elif basis == "official":
            row = conn.execute(
                text(
                    "SELECT finalized_revision_no FROM unit_assessment"
                    " WHERE reporting_unit_id = :u AND finalized_revision_no IS NOT NULL"
                    " ORDER BY cycle_no DESC LIMIT 1"
                ),
                {"u": r.id},
            ).one_or_none()
            if row is None:
                continue
            asof, status = int(row.finalized_revision_no), "finalized"
        else:
            status = conn.execute(
                text(
                    "SELECT status FROM unit_assessment WHERE reporting_unit_id = :u"
                    " ORDER BY cycle_no DESC LIMIT 1"
                ),
                {"u": r.id},
            ).scalar_one()
            if status == "not_required":
                continue
            asof = now
        out.append(
            Unit(
                int(r.id),
                int(r.course_id),
                int(r.term_id),
                term_sequence(conn, int(r.term_id)),
                asof,
                status,
                _label(r),
                f"{r.subject} {r.number}",
            )
        )
    return out


def unit_clo_evidence(conn: Connection, unit: Unit) -> list[Reached]:
    """Every (evidence version, CLO) pair of one unit at its as-of revision. Distinct."""
    rows = conn.execute(
        text(
            "SELECT DISTINCT ev.id AS ev_id, m.clo_id, i.id AS instrument_id, iv.name,"  # noqa: S608
            " iv.selection_mode, iv.group_graded, c.id AS component_id, c.title,"
            " ev.max_score, ev.min_score, cv.id AS clo_version_id, mv.id AS mapping_version_id,"
            " iv.id AS instrument_version_id"
            " FROM instrument i"
            " JOIN instrument_version iv ON iv.id = (SELECT x.id FROM instrument_version x"
            "  WHERE x.instrument_id = i.id AND x.revision_no <= :rev"
            "  ORDER BY x.version_no DESC LIMIT 1)"
            " JOIN component c ON c.instrument_id = i.id"
            " JOIN evidence_dataset d ON d.component_id = c.id"
            " JOIN evidence_version ev ON ev.id = (SELECT x.id FROM evidence_version x"
            "  WHERE x.dataset_id = d.id AND x.revision_no <= :rev"
            "  ORDER BY x.version_no DESC LIMIT 1)"
            " JOIN component_clo_mapping m ON m.component_id = c.id"
            " JOIN component_clo_mapping_version mv ON mv.id = ("
            "  SELECT x.id FROM component_clo_mapping_version x WHERE x.mapping_id = m.id"
            "  AND x.revision_no <= :rev ORDER BY x.version_no DESC LIMIT 1)"
            " JOIN clo_version cv ON cv.id = "
            + in_effect_sql("clo_version", "y", "m.clo_id")
            + " WHERE i.reporting_unit_id = :u AND iv.evidence_type = 'direct'"
            " AND mv.active = 1 AND cv.status = 'active'"
            " ORDER BY ev.id, m.clo_id"
        ),
        {"u": unit.unit_id, "seq": unit.seq, "rev": unit.asof},
    ).all()
    return [
        Reached(
            int(r.ev_id),
            int(r.clo_id),
            int(r.instrument_id),
            r.name,
            r.selection_mode,
            bool(r.group_graded),
            int(r.component_id),
            r.title,
            Decimal(r.max_score),
            Decimal(r.min_score),
            unit.unit_id,
            unit.course_id,
            int(r.clo_version_id),
            int(r.mapping_version_id),
            int(r.instrument_version_id),
        )
        for r in rows
    ]


def one_unit(conn: Connection, unit_id: int, basis: str = "preliminary") -> Unit | None:
    """One unit under the basis, or None when it does not contribute (not finalized for
    official, not required, or held)."""
    term = conn.execute(
        text("SELECT term_id FROM reporting_unit WHERE id = :u"), {"u": unit_id}
    ).scalar_one()
    found = units(conn, [int(term)], basis, unit_ids=[unit_id])
    return found[0] if found else None


def section_clo_evidence(conn: Connection, unit_id: int) -> list[Reached]:
    """The preliminary E(CLO) pairs of one unit (I-6 section preview)."""
    unit = one_unit(conn, unit_id)
    return [] if unit is None else unit_clo_evidence(conn, unit)


def program_paths(conn: Connection, program_id: int, unit: Unit) -> set[tuple[int, int]]:
    """The (CLO, PLO) pairs through which the program reaches the unit's CLOs: its own
    mapping in effect, active and confirmed, the PLO active, and the course in the program's
    curriculum, all at the unit's term and revision (§8.1 steps 1 and 4; BR-R14)."""
    rows = conn.execute(
        text(
            "SELECT m.clo_id, m.plo_id FROM clo_plo_mapping m"  # noqa: S608
            " JOIN clo c ON c.id = m.clo_id AND c.course_id = :course"
            " JOIN clo_plo_mapping_version v ON v.id = "
            + in_effect_sql("clo_plo_mapping_version", "x", "m.id")
            + " JOIN plo_version pv ON pv.id = "
            + in_effect_sql("plo_version", "y", "m.plo_id")
            + " JOIN program_course pc ON pc.program_id = m.program_id AND pc.course_id = :course"
            " JOIN program_course_version iv ON iv.id = "
            + in_effect_sql("program_course_version", "w", "pc.id")
            + " WHERE m.program_id = :p AND v.active = 1 AND v.confirmation = 'confirmed'"
            " AND pv.status = 'active' AND iv.active = 1"
        ),
        {"p": program_id, "course": unit.course_id, "seq": unit.seq, "rev": unit.asof},
    ).all()
    return {(int(r.clo_id), int(r.plo_id)) for r in rows}


def path_versions(conn: Connection, program_id: int, unit: Unit) -> dict[str, list[int]]:
    """The version identifiers behind `program_paths` for one unit: the CLO→PLO mapping,
    PLO and curriculum-inclusion versions in effect at its term and revision (a snapshot's
    manifest records them, architecture §10.4)."""
    rows = conn.execute(
        text(
            "SELECT v.id AS mapping_version_id, pv.id AS plo_version_id,"  # noqa: S608
            " iv.id AS inclusion_version_id FROM clo_plo_mapping m"
            " JOIN clo c ON c.id = m.clo_id AND c.course_id = :course"
            " JOIN clo_plo_mapping_version v ON v.id = "
            + in_effect_sql("clo_plo_mapping_version", "x", "m.id")
            + " JOIN plo_version pv ON pv.id = "
            + in_effect_sql("plo_version", "y", "m.plo_id")
            + " JOIN program_course pc ON pc.program_id = m.program_id AND pc.course_id = :course"
            " JOIN program_course_version iv ON iv.id = "
            + in_effect_sql("program_course_version", "w", "pc.id")
            + " WHERE m.program_id = :p AND v.active = 1 AND v.confirmation = 'confirmed'"
            " AND pv.status = 'active' AND iv.active = 1"
        ),
        {"p": program_id, "course": unit.course_id, "seq": unit.seq, "rev": unit.asof},
    ).all()
    return {
        "clo_plo_mapping_versions": sorted({int(r.mapping_version_id) for r in rows}),
        "plo_versions": sorted({int(r.plo_version_id) for r in rows}),
        "curriculum_versions": sorted({int(r.inclusion_version_id) for r in rows}),
    }


def frequencies(conn: Connection, ids: list[int]) -> dict[int, list[tuple[Decimal, int]]]:
    out: dict[int, list[tuple[Decimal, int]]] = {}
    if not ids:
        return out
    for f in conn.execute(
        text(
            "SELECT evidence_version_id, raw_score, obs_count FROM score_frequency"
            " WHERE evidence_version_id IN :ids ORDER BY evidence_version_id, raw_score"
        ).bindparams(bindparam("ids", expanding=True)),
        {"ids": ids},
    ).all():
        out.setdefault(int(f.evidence_version_id), []).append(
            (Decimal(f.raw_score), int(f.obs_count))
        )
    return out


def exclusions(conn: Connection, ids: list[int]) -> dict[str, int]:
    """Excluded observations by reason over the evidence versions (AC-29.5)."""
    if not ids:
        return {}
    return {
        r.reason: int(r.n)
        for r in conn.execute(
            text(
                "SELECT reason, SUM(obs_count) AS n FROM exclusion_count"
                " WHERE evidence_version_id IN :ids GROUP BY reason ORDER BY reason"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": ids},
        ).all()
    }


def datasets(
    conn: Connection,
    reached: list[Reached],
    *,
    course: str | dict[int, str],
    unit: str | dict[int, str],
) -> dict[int, Dataset]:
    """Engine datasets for the evidence versions reached, keyed by version id, with their
    exact raw-score frequencies (database design §8.2) and their sources (MR-41). The
    instrument is identified by its id, so the report maps it back to its name."""
    freqs = frequencies(conn, sorted({r.evidence_version_id for r in reached}))
    out: dict[int, Dataset] = {}
    for r in reached:
        if r.evidence_version_id in out:
            continue
        out[r.evidence_version_id] = Dataset.of(
            f"ev:{r.evidence_version_id}",
            r.max_score,
            freqs.get(r.evidence_version_id, []),
            minimum=r.min_score,
            source=Source(
                instrument=f"instrument:{r.instrument_id}",
                component=f"component:{r.component_id}",
                course=course if isinstance(course, str) else course[r.course_id],
                unit=unit if isinstance(unit, str) else unit[r.unit_id],
                mode=Mode(r.selection_mode),
                group_graded=r.group_graded,
            ),
        )
    return out
