"""The report builder's shared parts (architecture §11 step 1; methodology M-1.0).

Every result card at every level comes from one engine call (`argos.engine.outcome_result`,
AC-21.5) and is serialized here. Exact values are sent as rationals beside their display
values, so no client rounds (architecture §10.4); every result records the methodology
version, the configured values it used, and the evidence versions it pooled (AC-22.4,
MR-40). The visibility filter (`reporting.visibility`) then removes what a viewer may not see.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from sqlalchemy import Connection

from argos import engine as calc
from argos.settings import service as settings

LIMITATIONS = (
    "Results describe assessment observations, not students. Students may be counted once per"
    " assessed component. Statistics describe the evidence and are not estimates for a wider"
    " population."
)
"""The required report statement (methodology §4.17; MR-33, AC-26.5)."""

SMALL = 5
"""k: fewer observations than this are a small population (BR-R09)."""


@dataclass
class Source:
    """What a report needs about one instrument, by its engine key."""

    name: str
    course_id: int
    course: str
    unit_id: int
    unit: str


@dataclass
class Names:
    instruments: dict[str, Source] = field(default_factory=dict)
    clos: dict[str, str] = field(default_factory=dict)
    """Engine CLO key → display label ("CSC 201 CLO 1")."""


def configuration(
    conn: Connection,
    term_id: int,
    *,
    program_id: int | None = None,
    plo_id: int | None = None,
    clo_id: int | None = None,
    revision: int | None = None,
) -> calc.Configuration:
    """The values in effect at the term: institutional settings, the outcome's targets
    resolved by BR-R11, and the program's performance categories (the initial set when no
    program applies). Read at `revision` (default: the current one), so an official result
    keeps the values in effect when it was finalized (AC-24.4, AC-28.2)."""
    values: dict[str, Any] = settings.engine_values(settings.resolve(conn, term_id, revision))
    resolved = settings.resolve_targets(
        conn, term_id, program_id=program_id, plo_id=plo_id, clo_id=clo_id, revision=revision
    )
    for key, target in resolved.items():
        values[key] = Fraction(target.value)
    if program_id is not None:
        found = settings.categories_in_effect(conn, program_id, term_id, revision)
        values["categories"] = calc.CategorySet.of(found.categories)
    return calc.Configuration.of(**values)


def fixed(value: Any, places: int = 2) -> str | None:
    return None if value is None else calc.format_fixed(value, places)


def rational(value: Fraction | None) -> str | None:
    return None if value is None else calc.rational_string(value)


def percent(value: Fraction | None) -> str | None:
    return None if value is None else calc.format_percent(value)


def card(result: calc.OutcomeResult, names: Names) -> dict[str, Any]:
    """One result card (UI design §11.2) from one engine result."""
    stats, targets, contrib, diag = (
        result.statistics,
        result.targets,
        result.contribution,
        result.diagnostic,
    )
    cfg = result.configuration
    return {
        "status": result.status.value,
        "attainment": rational(result.attainment),
        "attainment_display": fixed(result.attainment),
        "n": result.n,
        "datasets": len(result.pool.datasets),
        "low_n": 0 < result.n < cfg.low_n_threshold,
        "small_population": 0 < result.n < SMALL,
        "statistics": None
        if stats is None
        else {
            "median": fixed(stats.median),
            "q1": fixed(stats.q1),
            "q3": fixed(stats.q3),
            "sd": fixed(stats.sd),
            "minimum": fixed(stats.minimum),
            "maximum": fixed(stats.maximum),
        },
        "targets": None
        if targets is None
        else {
            "mean_target": fixed(targets.mean_target),
            "mean_met": targets.mean_met,
            "observation_threshold": fixed(targets.observation_threshold),
            "at_or_above_share": percent(targets.at_or_above_share),
            "percentage_target": fixed(targets.percentage_target),
            "percentage_met": targets.percentage_met,
        },
        "categories": [
            {"label": c.label, "count": c.count, "share": percent(c.share)}
            for c in result.categories or ()
        ],
        "distribution": [
            {"value": calc.format_fixed(v), "count": n} for v, n in result.pool.distribution.items
        ],
        "coverage": None
        if result.coverage is None
        else {
            "assessed": result.coverage.assessed,
            "mapped": result.coverage.mapped,
            "expected_assessed": result.coverage.expected_assessed,
            "expected": result.coverage.expected,
        },
        "diagnostic": None
        if diag is None
        else {
            "value": rational(diag.value),
            "value_display": fixed(diag.value),
            "difference_display": fixed(diag.difference),
            "flagged": diag.flagged,
            "difference_threshold": fixed(diag.difference_threshold),
            "low_n_threshold": diag.low_n_threshold,
            "clos": [
                {
                    "clo_id": int(c.clo.split(":")[1]) if c.clo.startswith("clo:") else 0,
                    "clo": names.clos.get(c.clo, c.clo),
                    "n": c.n,
                    "attainment_display": fixed(c.attainment),
                    "low_n": c.low_n,
                }
                for c in diag.clos
            ],
        },
        "contribution": None if contrib is None else _contribution(contrib, cfg, names),
        "configuration": {
            "methodology_version": result.methodology_version,
            "mean_target": fixed(cfg.mean_target),
            "observation_threshold": fixed(cfg.observation_threshold),
            "percentage_target": fixed(cfg.percentage_target),
            "diagnostic_difference_threshold": fixed(cfg.diagnostic_difference_threshold),
            "low_n_threshold": cfg.low_n_threshold,
            "instrument_share_threshold": fixed(cfg.instrument_share_threshold),
            "course_share_threshold": fixed(cfg.course_share_threshold),
            "categories": [
                {"label": c.label, "lower_bound": fixed(c.lower_bound)}
                for c in cfg.categories.categories
            ],
        },
        "evidence_version_ids": [int(k.split(":")[1]) for k in result.pool.keys],
    }


def _contribution(
    contrib: calc.Contribution, cfg: calc.Configuration, names: Names
) -> dict[str, Any]:
    instruments = []
    for i in contrib.instruments:
        src = names.instruments.get(i.instrument)
        instruments.append(
            {
                "name": src.name if src else i.instrument,
                "course_id": src.course_id if src else 0,
                "course": src.course if src else "",
                "unit_id": src.unit_id if src else 0,
                "unit": src.unit if src else "",
                "selection_mode": None if i.mode is None else i.mode.value,
                "components": i.components,
                "n": i.n,
                "share": percent(i.share),
                "warning": i.warning,
                "group_graded": i.group_graded,
            }
        )
    by_code = {s.course: s.course_id for s in names.instruments.values()}
    return {
        "instruments": instruments,
        "courses": [
            {
                "course_id": by_code.get(c.course, 0),
                "course": c.course,
                "n": c.n,
                "share": percent(c.share),
                "warning": c.warning,
            }
            for c in contrib.courses
        ],
        "clos": [names.clos.get(c, c) for c in contrib.clos],
        "dichotomous_share": percent(contrib.dichotomous_share),
        "instrument_threshold": fixed(cfg.instrument_share_threshold),
        "course_threshold": fixed(cfg.course_share_threshold),
    }


def brief(result_card: dict[str, Any]) -> dict[str, Any]:
    """The few values a trace or breakdown node shows (UI design §11.4)."""
    return {
        k: result_card[k]
        for k in ("status", "attainment", "attainment_display", "n", "small_population")
    }
