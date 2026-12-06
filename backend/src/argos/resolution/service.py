"""Single-section CLO resolution (I-6; database design §8.3, "Section CLO" and
"Preliminary" variants of §8.1; architecture §10.2).

E(CLO) for one reporting unit: the latest version, at or before the as-of revision, of every
dataset of the unit's **direct** instruments whose component has an **active** mapping to
the CLO, the CLO being in effect and active at the unit's term. A unit held for a purge
contributes nothing. The result is a set of evidence-version identifiers, so a dataset
reached through several paths is counted once (BR-R04). Preliminary results use the current
revision; I-7 generalizes this to courses, programs and periods, and I-8 binds a finalized
unit to its finalization revision.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Connection, bindparam, text

from argos.curriculum.common import in_effect_sql, term_sequence
from argos.db.revision import current_revision
from argos.engine import Dataset, Mode, Source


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


def section_clo_evidence(
    conn: Connection, unit_id: int, revision: int | None = None
) -> list[Reached]:
    """Every (evidence version, CLO) pair of the unit. Distinct pairs only."""
    unit = conn.execute(
        text("SELECT term_id FROM reporting_unit WHERE id = :u"), {"u": unit_id}
    ).one()
    params = {
        "u": unit_id,
        "seq": term_sequence(conn, int(unit.term_id)),
        "rev": current_revision(conn) if revision is None else revision,
    }
    rows = conn.execute(
        text(
            "SELECT DISTINCT ev.id AS ev_id, m.clo_id, i.id AS instrument_id, iv.name,"  # noqa: S608
            " iv.selection_mode, iv.group_graded, c.id AS component_id, c.title,"
            " ev.max_score, ev.min_score"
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
            " AND NOT EXISTS (SELECT 1 FROM purge_hold h WHERE h.reporting_unit_id = :u)"
            " ORDER BY ev.id, m.clo_id"
        ),
        params,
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
        )
        for r in rows
    ]


def datasets(
    conn: Connection, reached: list[Reached], *, course: str, unit: str
) -> dict[int, Dataset]:
    """Engine datasets for the evidence versions reached, keyed by version id, with their
    exact raw-score frequencies (database design §8.2) and their sources (MR-41)."""
    ids = sorted({r.evidence_version_id for r in reached})
    if not ids:
        return {}
    freqs: dict[int, list[tuple[Decimal, int]]] = {}
    for f in conn.execute(
        text(
            "SELECT evidence_version_id, raw_score, obs_count FROM score_frequency"
            " WHERE evidence_version_id IN :ids ORDER BY evidence_version_id, raw_score"
        ).bindparams(bindparam("ids", expanding=True)),
        {"ids": ids},
    ).all():
        freqs.setdefault(int(f.evidence_version_id), []).append(
            (Decimal(f.raw_score), int(f.obs_count))
        )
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
                course=course,
                unit=unit,
                mode=Mode(r.selection_mode),
                group_graded=r.group_graded,
            ),
        )
    return out
