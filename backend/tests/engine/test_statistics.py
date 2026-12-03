"""Statistics against reference implementations (plan §6.2; MR-29, MR-30; BR-R10).

References: Python's `statistics` module, which keeps Fractions exact. Its `quantiles`
with `method="inclusive"` is Hyndman–Fan type 7. A second, naive type-7 implementation
over the expanded, sorted observations checks arbitrary p.
"""

from __future__ import annotations

import math
import statistics as reference
from decimal import Decimal
from fractions import Fraction as F

import pytest
from hypothesis import given
from hypothesis import strategies as st

from argos.engine import (
    Distribution,
    at_or_above,
    histogram,
    population_sd,
    population_variance,
    quantile,
)
from tests.engine.strategies import distributions


def expand(d: Distribution) -> list[F]:
    return [value for value, count in d.items for _ in range(count)]


def naive_type_7(xs: list[F], p: F) -> F:
    """Hyndman & Fan (1996), definition 7, on a sorted list, 1-based."""
    h = (len(xs) - 1) * p + 1
    lo = math.floor(h)
    hi = min(lo + 1, len(xs))
    return xs[lo - 1] + (h - lo) * (xs[hi - 1] - xs[lo - 1])


@given(distributions())
def test_quartiles_match_the_inclusive_reference(d: Distribution) -> None:
    q1, median, q3 = reference.quantiles(expand(d), n=4, method="inclusive")
    assert (quantile(d, F(1, 4)), quantile(d, F(1, 2)), quantile(d, F(3, 4))) == (q1, median, q3)
    assert quantile(d, F(1, 2)) == reference.median(expand(d))


@given(distributions(), st.fractions(min_value=0, max_value=1, max_denominator=1000))
def test_any_quantile_matches_a_naive_type_7(d: Distribution, p: F) -> None:
    assert quantile(d, p) == naive_type_7(expand(d), p)


@given(distributions())
def test_quantile_extremes_are_minimum_and_maximum(d: Distribution) -> None:
    assert quantile(d, 0) == d.items[0][0]
    assert quantile(d, 1) == d.items[-1][0]


@given(distributions())
def test_population_variance_and_sd_match_the_reference(d: Distribution) -> None:
    variance = population_variance(d)
    assert variance == reference.pvariance(expand(d))  # exact
    sd = population_sd(d)
    assert math.isclose(float(sd), math.sqrt(variance), rel_tol=1e-12, abs_tol=1e-15)
    assert abs(F(sd) ** 2 - variance) < F(1, 10**30)


@given(distributions(), st.integers(min_value=0, max_value=60).map(lambda k: F(k, 12)))
def test_threshold_counts_are_inclusive_and_exact(d: Distribution, threshold: F) -> None:
    assert at_or_above(d, threshold) == sum(1 for x in expand(d) if x >= threshold)


def test_mr_30_a_single_observation() -> None:
    d = Distribution.of([(F(5, 2), 1)])
    assert quantile(d, F(1, 4)) == quantile(d, F(1, 2)) == quantile(d, F(3, 4)) == F(5, 2)
    assert population_sd(d) == Decimal(0)


def test_mr_30_integer_h_uses_no_next_observation() -> None:
    # N = 5, p = 1/2: h = 3 exactly, so Q = x₍₃₎.
    d = Distribution.of([(F(1), 1), (F(2), 1), (F(3), 1), (F(4), 1), (F(5), 1)])
    assert quantile(d, F(1, 2)) == 3
    # N = 4, p = 1/2: h = 2.5, so Q = x₍₂₎ + 0.5 (x₍₃₎ − x₍₂₎).
    d4 = Distribution.of([(F(1), 1), (F(2), 1), (F(4), 1), (F(5), 1)])
    assert quantile(d4, F(1, 2)) == 3


def test_no_statistic_without_observations() -> None:
    empty = Distribution()
    with pytest.raises(ValueError):
        quantile(empty, F(1, 2))
    with pytest.raises(ValueError):
        population_variance(empty)
    with pytest.raises(ValueError):
        quantile(Distribution.of([(F(1), 1)]), F(3, 2))


def test_histogram_rejects_bad_edges_and_values_out_of_range() -> None:
    d = Distribution.of([(F(5), 1)])
    assert histogram(d, [0, 5]) == (1,)
    with pytest.raises(ValueError):
        histogram(d, [0])
    with pytest.raises(ValueError):
        histogram(d, [0, 3, 3])
    with pytest.raises(ValueError):
        histogram(d, [0, 4])
