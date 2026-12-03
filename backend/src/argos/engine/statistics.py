"""Descriptive statistics of a distribution (MR-29 – MR-31; BR-R10).

- Quantiles: Hyndman–Fan type 7, exact. When h is an integer, Q(p) = x₍h₎ (MR-30).
- Standard deviation: population SD. The variance is exact; its square root is taken with
  `decimal` at 34 significant digits (architecture §10.1), and used only for display.
- Thresholds are inclusive and compared exactly.
- No inferential statistics are produced (MR-33).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction

from argos.engine.evidence import Distribution, Pool
from argos.engine.numbers import Number, exact

SD_PRECISION = 34


def _order_statistic(distribution: Distribution, k: int) -> Fraction:
    """x₍k₎, the k-th smallest observation (1-based), read from the frequency table."""
    seen = 0
    for value, count in distribution.items:
        seen += count
        if k <= seen:
            return value
    raise IndexError(f"there is no observation {k} of {distribution.n}")


def quantile(distribution: Distribution, p: Number) -> Fraction:
    """Hyndman–Fan type 7: h = (N − 1)p + 1; Q = x₍⌊h⌋₎ + (h − ⌊h⌋)(x₍⌊h⌋+1₎ − x₍⌊h⌋₎)."""
    q = exact(p)
    if not 0 <= q <= 1:
        raise ValueError("p must be between 0 and 1")
    if distribution.n == 0:
        raise ValueError("no statistic is calculable without observations (MR-10)")
    h = (distribution.n - 1) * q + 1
    j = math.floor(h)
    below = _order_statistic(distribution, j)
    if h == j:
        return below  # no next observation is used (MR-30)
    return below + (h - j) * (_order_statistic(distribution, j + 1) - below)


def population_variance(distribution: Distribution) -> Fraction:
    """Σf(x − A)²/N, exact."""
    mean = distribution.mean
    if mean is None:
        raise ValueError("no statistic is calculable without observations (MR-10)")
    squares = sum((count * (value - mean) ** 2 for value, count in distribution.items), Fraction(0))
    return squares / distribution.n


def population_sd(distribution: Distribution) -> Decimal:
    """σ = √(Σf(x − A)²/N) at 34 significant digits."""
    variance = population_variance(distribution)
    with localcontext(prec=SD_PRECISION):
        return (Decimal(variance.numerator) / Decimal(variance.denominator)).sqrt()


def at_or_above(distribution: Distribution, threshold: Number) -> int:
    """Observations ≥ threshold, compared exactly (inclusive; MR-30)."""
    limit = exact(threshold)
    return sum(count for value, count in distribution.items if value >= limit)


@dataclass(frozen=True)
class Statistics:
    """MR-29 for one distribution. Counts are observations, never students (MR-32)."""

    n: int
    datasets: int
    mean: Fraction
    median: Fraction
    q1: Fraction
    q3: Fraction
    sd: Decimal
    minimum: Fraction
    maximum: Fraction
    frequencies: tuple[tuple[Fraction, int], ...]
    observation_threshold: Fraction
    at_or_above: int

    @property
    def at_or_above_share(self) -> Fraction:
        """The share of observations at or above the observation threshold (0 – 1)."""
        return Fraction(self.at_or_above, self.n)


def describe(pool: Pool, observation_threshold: Number) -> Statistics | None:
    """The statistics of a pooled distribution, or None when N = 0 (MR-10)."""
    d = pool.distribution
    mean = d.mean
    if mean is None:
        return None
    return Statistics(
        n=d.n,
        datasets=len(pool.datasets),
        mean=mean,
        median=quantile(d, Fraction(1, 2)),
        q1=quantile(d, Fraction(1, 4)),
        q3=quantile(d, Fraction(3, 4)),
        sd=population_sd(d),
        minimum=d.items[0][0],
        maximum=d.items[-1][0],
        frequencies=d.items,
        observation_threshold=exact(observation_threshold),
        at_or_above=at_or_above(d, observation_threshold),
    )


def histogram(distribution: Distribution, edges: Sequence[Number]) -> tuple[int, ...]:
    """Counts per bin [e₀, e₁), …, [eₖ₋₁, eₖ]: a display aid only (MR-31).

    Means are never computed from bins.
    """
    bounds = [exact(e) for e in edges]
    if len(bounds) < 2 or any(b <= a for a, b in itertools.pairwise(bounds)):
        raise ValueError("histogram edges must be at least two strictly increasing values")
    counts = [0] * (len(bounds) - 1)
    for value, count in distribution.items:
        if not bounds[0] <= value <= bounds[-1]:
            raise ValueError(f"value {value} is outside the histogram's range")
        index = next((i for i in range(len(counts)) if value < bounds[i + 1]), len(counts) - 1)
        counts[index] += count
    return tuple(counts)
