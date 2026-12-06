"""The section result model: preliminary CLO results for one reporting unit (I-6; AC-20.1;
UI design §6.7, §14.2; architecture §10.1).

Every value comes from the I-1 engine, the same code that will compute official results
(`argos.engine.outcome_result`): the section's E(CLO) from single-section resolution, the
institutional settings in effect at the unit's term, the CLO's own targets where set
(BR-R11, AC-08.3), and the responsible program's performance categories (the initial set
while the course is pending assignment). The model is labelled preliminary throughout; it is
not official until the unit is finalized (AC-29.1, I-8).

Exact values are sent as rationals beside their display values, so a client never rounds
(architecture §10.4). The full-detail visibility of a section report (BR-R09) is the
caller's permission; the visibility filter for other viewers is I-7.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from sqlalchemy import Connection, text

from argos import engine as calc
from argos.evidence import service as evidence
from argos.mapping import service as mapping
from argos.resolution import service as resolution
from argos.settings import service as settings


def _configuration(conn: Connection, term_id: int, clo_id: int, program_id: int | None) -> Any:
    values = settings.engine_values(settings.resolve(conn, term_id))
    for key, target in settings.resolve_targets(conn, term_id, clo_id=clo_id).items():
        values[key] = Fraction(target.value)
    if program_id is not None:
        found = settings.categories_in_effect(conn, program_id, term_id)
        values["categories"] = calc.CategorySet.of(found.categories)
    return calc.Configuration.of(**values)


def _fixed(value: Any, places: int = 2) -> str | None:
    return None if value is None else calc.format_fixed(value, places)


def _rational(value: Fraction | None) -> str | None:
    return None if value is None else calc.rational_string(value)


def _outcome(result: calc.OutcomeResult, names: dict[str, str]) -> dict[str, Any]:
    stats = result.statistics
    targets = result.targets
    contribution = result.contribution
    return {
        "status": result.status.value,
        "attainment": _rational(result.attainment),
        "attainment_display": _fixed(result.attainment),
        "n": result.n,
        "datasets": len(result.pool.datasets),
        "low_n": 0 < result.n < result.configuration.low_n_threshold,
        "statistics": None
        if stats is None
        else {
            "median": _fixed(stats.median),
            "q1": _fixed(stats.q1),
            "q3": _fixed(stats.q3),
            "sd": _fixed(stats.sd),
            "minimum": _fixed(stats.minimum),
            "maximum": _fixed(stats.maximum),
        },
        "targets": None
        if targets is None
        else {
            "mean_target": _fixed(targets.mean_target),
            "mean_met": targets.mean_met,
            "observation_threshold": _fixed(targets.observation_threshold),
            "at_or_above_share": calc.format_percent(targets.at_or_above_share),
            "percentage_target": _fixed(targets.percentage_target),
            "percentage_met": targets.percentage_met,
        },
        "categories": [
            {"label": c.label, "count": c.count, "share": calc.format_percent(c.share)}
            for c in result.categories or ()
        ],
        "distribution": [
            {"value": calc.format_fixed(v), "count": n} for v, n in result.pool.distribution.items
        ],
        "contribution": []
        if contribution is None
        else [
            {
                "instrument": names.get(i.instrument, i.instrument),
                "selection_mode": None if i.mode is None else i.mode.value,
                "components": i.components,
                "n": i.n,
                "share": None if i.share is None else calc.format_percent(i.share),
                "warning": i.warning,
                "group_graded": i.group_graded,
            }
            for i in contribution.instruments
        ],
        "methodology_version": result.methodology_version,
    }


def section_preview(conn: Connection, unit_id: int) -> dict[str, Any]:
    """Preliminary CLO attainment, N, distribution and contribution by instrument for every
    CLO of the unit's course in effect at its term (AC-20.1). A CLO with no evidence is
    "not assessed", never 0 (MR-10, MR-26)."""
    unit = evidence.get_unit(conn, unit_id)
    program_id = conn.execute(
        text("SELECT responsible_program_id FROM course WHERE id = :c"),
        {"c": unit["course_id"]},
    ).scalar_one_or_none()
    reached = resolution.section_clo_evidence(conn, unit_id)
    data = resolution.datasets(
        conn,
        reached,
        course=f"{unit['subject']} {unit['course_number']}",
        unit=unit["label"],
    )
    names = {f"instrument:{r.instrument_id}": r.instrument_name for r in reached}
    clos = []
    for clo in mapping.clos_in_effect(conn, unit_id):
        own = [data[r.evidence_version_id] for r in reached if r.clo_id == clo["clo_id"]]
        configuration = _configuration(conn, unit["term_id"], clo["clo_id"], program_id)
        result = calc.outcome_result(own, configuration)
        clos.append({**clo, **_outcome(result, names)})
    return {"preliminary": True, "unit_id": unit_id, "label": unit["label"], "clos": clos}
