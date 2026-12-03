"""Normalization, exact arithmetic and display rounding.

AC-17.1 – AC-17.3, AC-21.1, AC-21.4, AC-26.6; methodology Example 1 (MR-01 – MR-05, MR-30).
Expected values are derived by hand and written as exact fractions.
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F

import pytest

from argos.engine import (
    Configuration,
    Dataset,
    NonAssessable,
    Scale,
    Status,
    exact,
    format_fixed,
    format_percent,
    normalize,
    outcome_result,
    parse_rational,
    rational_string,
    round_half_up,
)

# --- Example 1: components with different maximum scores -------------------------------

EXAMPLE_1 = [
    # (raw, maximum, minimum, exact normalized value, capped, floored, displayed)
    (2, 2, 0, F(5), False, False, "5.00"),
    (15, 20, 0, F(15, 4), False, False, "3.75"),
    (85, 100, 0, F(17, 4), False, False, "4.25"),
    (3, 4, 1, F(10, 3), False, False, "3.33"),
    (1, 4, 1, F(0), False, False, "0.00"),
    (11, 10, 0, F(5), True, False, "5.00"),
    (-1, 10, 0, F(0), False, True, "0.00"),
    (Decimal("0.44"), Decimal("0.55"), 0, F(4), False, False, "4.00"),
]


@pytest.mark.parametrize(
    ("raw", "maximum", "minimum", "value", "capped", "floored", "shown"), EXAMPLE_1
)
def test_example_1_normalization(
    raw: Decimal | int,
    maximum: Decimal | int,
    minimum: int,
    value: F,
    capped: bool,
    floored: bool,
    shown: str,
) -> None:
    result = normalize(raw, Scale.of(maximum, minimum))
    assert (result.value, result.capped, result.floored) == (value, capped, floored)
    assert format_fixed(result.value) == shown


def test_ac_17_1_point_score_and_nonzero_minimum_rubric() -> None:
    assert normalize(7, Scale.of(10)).value == F(7, 2)
    rubric = normalize(3, Scale.of(4, 1)).value
    assert rubric == F(10, 3)
    assert format_fixed(rubric) == "3.33"
    # Without min–max the lowest rubric level would be 1.25 (Example 1).
    assert normalize(1, Scale.of(4)).value == F(5, 4)


def test_ac_17_2_extra_credit_is_capped_and_a_penalty_floored_both_counted() -> None:
    d = Dataset.of("ec", 10, {11: 1, -1: 1, 7: 1})
    assert d.frequencies == ((F(-1), 1), (F(7), 1), (F(11), 1))  # raw stored uncapped
    assert d.distribution.items == ((F(0), 1), (F(7, 2), 1), (F(5), 1))
    assert (d.n, d.capped_count, d.floored_count) == (3, 1, 1)


@pytest.mark.parametrize(("maximum", "minimum"), [(0, 0), (None, 0), (-5, 0), (4, 4), (3, 4)])
def test_ac_17_3_a_component_without_a_positive_maximum_is_rejected(
    maximum: int | None, minimum: int
) -> None:
    with pytest.raises(NonAssessable):
        Scale.of(maximum, minimum)
    with pytest.raises(NonAssessable):
        Dataset.of("bad", maximum, {1: 1}, minimum=minimum)


def test_a_negative_minimum_is_not_defined_by_m_1_0() -> None:
    with pytest.raises(NonAssessable):
        Scale.of(10, -1)


def test_ac_21_1_no_observations_is_not_calculable_never_zero() -> None:
    empty = Dataset.of("empty", 10, {})
    assert empty.n == 0
    assert empty.distribution.mean is None
    result = outcome_result([empty])
    assert result.attainment is None
    assert result.status is Status.INSUFFICIENT_EVIDENCE
    assert result.statistics is None and result.targets is None


def test_ac_21_4_exact_attainment_of_four_meets_a_four_threshold() -> None:
    # Binary floating point gets this wrong, which is why the engine refuses floats.
    assert 0.44 / 0.55 * 5 == 3.9999999999999996
    d = Dataset.of("frac", Decimal("0.55"), {Decimal("0.44"): 20})
    result = outcome_result([d], Configuration.of(mean_target=4, observation_threshold=4))
    assert result.attainment == 4
    assert result.targets is not None
    assert result.targets.mean_met
    assert result.targets.at_or_above_share == 1


def test_floats_are_refused() -> None:
    with pytest.raises(TypeError):
        exact(0.44)
    with pytest.raises(TypeError):
        Dataset.of("f", 10, {7.5: 1})
    with pytest.raises(TypeError):
        exact(True)
    with pytest.raises(ValueError):
        exact(Decimal("NaN"))


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        (F(3125, 1000), "3.13"),
        (Decimal("3.135"), "3.14"),
        (F(3135, 1000), "3.14"),
        (F(3825, 1000), "3.83"),
        (F(29, 8), "3.63"),
        (F(101, 28), "3.61"),
        (F(10, 3), "3.33"),
        (F(5, 3), "1.67"),
        (F(0), "0.00"),
        (F(5), "5.00"),
        (F(-1, 1000), "0.00"),
        (F(-5, 1000), "-0.01"),
    ],
)
def test_ac_26_6_half_up_rounding_of_the_exact_value(value: F | Decimal, shown: str) -> None:
    assert format_fixed(value) == shown


def test_ac_26_6_binary_rounding_would_differ() -> None:
    assert round(3.135, 2) == 3.13  # the binary approximation is just below 3.135
    assert format_fixed(Decimal("3.135")) == "3.14"


def test_round_half_up_and_percentages() -> None:
    assert round_half_up(F(3125, 1000)) == F(313, 100)
    assert round_half_up(F(7, 2), 0) == 4
    assert format_fixed(F(7, 2), 0) == "4"
    assert format_percent(F(25, 28)) == "89.29%"
    assert format_percent(F(10, 11)) == "90.91%"
    assert format_percent(F(3, 10)) == "30.00%"
    with pytest.raises(ValueError):
        round_half_up(1, -1)


def test_rational_strings_round_trip() -> None:
    for value in (F(953, 264), F(4), F(-3, 7), F(0)):
        assert parse_rational(rational_string(value)) == value
    assert rational_string(F(953, 264)) == "953/264"
    for bad in ("1.5", "1/0", "a", "", "1/-2"):
        with pytest.raises(ValueError):
            parse_rational(bad)
