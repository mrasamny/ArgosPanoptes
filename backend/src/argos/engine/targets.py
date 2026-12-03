"""Targets (MR-38; BR-R11) and performance categories (MR-44).

Three independent measures, compared exactly; meeting one never implies another.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from argos.engine.configuration import CategorySet, Configuration
from argos.engine.evidence import Pool
from argos.engine.statistics import at_or_above


@dataclass(frozen=True)
class TargetEvaluation:
    mean_target: Fraction
    mean_met: bool
    observation_threshold: Fraction
    at_or_above_share: Fraction
    """0 – 1."""
    percentage_target: Fraction
    """0 – 100."""
    percentage_met: bool


def evaluate_targets(pool: Pool, configuration: Configuration) -> TargetEvaluation | None:
    """Compare attainment and the share at or above the threshold with their targets.

    None when N = 0: there is nothing to compare (MR-10).
    """
    attainment = pool.attainment
    if attainment is None:
        return None
    share = Fraction(at_or_above(pool.distribution, configuration.observation_threshold), pool.n)
    return TargetEvaluation(
        mean_target=configuration.mean_target,
        mean_met=attainment >= configuration.mean_target,
        observation_threshold=configuration.observation_threshold,
        at_or_above_share=share,
        percentage_target=configuration.percentage_target,
        percentage_met=share * 100 >= configuration.percentage_target,
    )


@dataclass(frozen=True)
class CategoryShare:
    label: str
    lower_bound: Fraction
    count: int
    share: Fraction
    """0 – 1."""


def category_shares(pool: Pool, categories: CategorySet) -> tuple[CategoryShare, ...] | None:
    """The share of observations in each category, from the exact pooled distribution,
    never from histogram bins (MR-44). Ascending by lower bound. None when N = 0.
    """
    n = pool.n
    if n == 0:
        return None
    counts = {c.label: 0 for c in categories.categories}
    for value, count in pool.distribution.items:
        counts[categories.category_of(value).label] += count
    return tuple(
        CategoryShare(c.label, c.lower_bound, counts[c.label], Fraction(counts[c.label], n))
        for c in categories.categories
    )
