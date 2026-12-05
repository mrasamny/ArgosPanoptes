"""Result states, coverage, configured values and what a result records.

MR-26 (AC-23.1 at engine level), MR-40, MR-44; engine-level parts of AC-24.4 and
AC-26.3 – AC-26.5 (plan §10.2b).
"""

from __future__ import annotations

import dataclasses
from fractions import Fraction as F

import pytest

from argos.engine import (
    DEFAULT_CONFIGURATION,
    METHODOLOGY_VERSION,
    CategorySet,
    Configuration,
    ConflictingEvidence,
    Coverage,
    Dataset,
    Mode,
    Status,
    outcome_result,
    pool,
)
from argos.engine.contribution import Contribution, CourseShare, DatasetShare, InstrumentShare
from argos.engine.diagnostic import CloEntry, Diagnostic
from argos.engine.result import OutcomeResult
from argos.engine.statistics import Statistics
from argos.engine.targets import CategoryShare, TargetEvaluation
from tests.engine.helpers import nt, src


def test_mr_26_the_four_states() -> None:
    assessed, empty = [nt("a", 10, 40)], [Dataset.of("e", 10, {})]
    assert outcome_result([]).status is Status.NOT_ASSESSED
    assert outcome_result(empty).status is Status.INSUFFICIENT_EVIDENCE
    partial = outcome_result(assessed, mapped_clos={"1": assessed, "2": empty})
    assert partial.status is Status.INCOMPLETE_COVERAGE
    assert partial.attainment == 4  # still calculated and shown
    assert partial.coverage == Coverage(assessed=1, mapped=2)
    full = outcome_result(assessed, mapped_clos={"1": assessed})
    assert full.status is Status.CALCULATED
    # A calculated result below target is still "calculated".
    low = outcome_result([nt("low", 10, 10)])
    assert low.status is Status.CALCULATED
    assert low.targets is not None and not low.targets.mean_met
    # A PLO with mapped CLOs but no evidence at all is not assessed.
    assert outcome_result([], mapped_clos={"1": []}).status is Status.NOT_ASSESSED


def test_mr_26_expected_designations() -> None:
    a, b = [nt("a", 10, 40)], [nt("b", 10, 30)]
    result = outcome_result(a + b, mapped_clos={"1": a, "2": b}, expected_clos={"1", "3"})
    assert result.coverage == Coverage(assessed=2, mapped=2, expected_assessed=1, expected=2)
    assert result.status is Status.INCOMPLETE_COVERAGE
    met = outcome_result(a + b, mapped_clos={"1": a, "2": b}, expected_clos={"1"})
    assert met.status is Status.CALCULATED


def test_mr_41_an_unassessed_clo_is_not_listed_as_contributing() -> None:
    """REV-030 I1-001: a mapped CLO whose shared evidence has N = 0 stays in coverage
    and the diagnostic but is not a contributing CLO (MR-41, AC-25.1)."""
    assessed = [nt("a", 10, 40, src("Exam", "Q1"))]
    empty = [Dataset.of("e", 10, {}, source=src("Lab", "L1"))]
    result = outcome_result(assessed + empty, mapped_clos={"1": assessed, "2": empty})
    assert result.coverage == Coverage(assessed=1, mapped=2)
    assert result.diagnostic is not None
    assert [(c.clo, c.assessed) for c in result.diagnostic.clos] == [("1", True), ("2", False)]
    assert result.contribution is not None
    assert result.contribution.clos == ("1",)
    # A CLO with one empty and one valid shared dataset still contributes.
    mixed = assessed + empty
    both = outcome_result(mixed, mapped_clos={"1": assessed, "2": mixed})
    assert both.contribution is not None
    assert both.contribution.clos == ("1", "2")


def test_targets_are_independent_measures() -> None:
    # Mean 3.50 meets the mean target, but only 50% are at or above 3.00.
    d = Dataset.of("split", 5, {2: 10, 5: 10})
    targets = outcome_result([d]).targets
    assert targets is not None
    assert targets.mean_met and not targets.percentage_met
    assert targets.at_or_above_share == F(1, 2)


def test_mr_40_a_result_records_the_values_it_used() -> None:
    config = Configuration.of(
        mean_target=F(15, 4),
        observation_threshold=F(5, 2),
        percentage_target=70,
        categories=CategorySet.of([("Not yet", 0), ("Proficient", F(7, 2))]),
    )
    result = outcome_result([nt("b", 4, 13), nt("a", 4, 12)], config)
    assert result.methodology_version == METHODOLOGY_VERSION == "M-1.0"
    assert result.record() == {
        "methodology_version": "M-1.0",
        "mean_target": "15/4",
        "observation_threshold": "5/2",
        "percentage_target": "70",
        "diagnostic_difference_threshold": "1/2",
        "low_n_threshold": 10,
        "instrument_share_threshold": "50",
        "course_share_threshold": "60",
        "categories": [
            {"label": "Not yet", "lower_bound": "0"},
            {"label": "Proficient", "lower_bound": "7/2"},
        ],
        "datasets": [{"key": "a"}, {"key": "b"}],
    }


def test_default_configuration_matches_the_methodology() -> None:
    c = DEFAULT_CONFIGURATION
    assert (c.mean_target, c.observation_threshold, c.percentage_target) == (F(7, 2), 3, 75)
    assert (c.diagnostic_difference_threshold, c.low_n_threshold) == (F(1, 2), 10)
    assert (c.instrument_share_threshold, c.course_share_threshold) == (50, 60)
    assert [(x.label, x.lower_bound) for x in c.categories.categories] == [
        ("Below", 0),
        ("Approaching", 2),
        ("Meets", 3),
        ("Exceeds", 4),
    ]
    assert Configuration.of() == c


@pytest.mark.parametrize(
    "kwargs",
    [
        {"mean_target": F(51, 10)},
        {"mean_target": -1},
        {"observation_threshold": 6},
        {"percentage_target": 101},
        {"diagnostic_difference_threshold": -1},
        {"low_n_threshold": 0},
        {"instrument_share_threshold": 101},
        {"course_share_threshold": -1},
    ],
)
def test_configured_values_are_range_checked(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Configuration.of(**kwargs)


def test_low_n_threshold_must_be_an_integer() -> None:
    with pytest.raises(TypeError):
        Configuration.of(low_n_threshold=F(5, 2))
    with pytest.raises(TypeError):
        Configuration.of(low_n_threshold=True)


@pytest.mark.parametrize(
    "categories",
    [
        [],
        [("A", 1)],
        [("A", 0), ("B", 3), ("C", 2)],
        [("A", 0), ("B", 3), ("C", 3)],
        [("A", 0), ("B", 6)],
        [("A", 0), ("A", 3)],
        [("A", 0), (" ", 3)],
    ],
)
def test_mr_44_category_sets_must_cover_0_to_5_once(categories: list[tuple[str, int]]) -> None:
    with pytest.raises(ValueError):
        CategorySet.of(categories)


def test_a_category_can_start_at_5() -> None:
    top = CategorySet.of([("Rest", 0), ("Perfect", 5)])
    assert top.category_of(F(5)).label == "Perfect"
    assert top.category_of(F(4999, 1000)).label == "Rest"
    with pytest.raises(ValueError):
        top.category_of(F(6))


def test_one_key_cannot_name_two_datasets() -> None:
    with pytest.raises(ConflictingEvidence):
        pool([nt("same", 10, 40), nt("same", 10, 30)])


def test_frequency_rows_are_validated() -> None:
    with pytest.raises(ValueError):
        Dataset.of("d", 10, [(1, 1), (1, 2)])
    with pytest.raises(ValueError):
        Dataset.of("d", 10, {1: 0})
    with pytest.raises(ValueError):
        Dataset.of("d", 10, {1: True})
    with pytest.raises(ValueError):
        Dataset.of("", 10, {1: 1})


def test_contribution_needs_sources_and_consistent_modes() -> None:
    assert outcome_result([nt("bare", 10, 40)]).contribution is None
    a = nt("a", 10, 40, src("exam", "q1", mode=Mode.ITEMS))
    b = nt("b", 10, 40, src("exam", "total", mode=Mode.TOTAL))
    with pytest.raises(ValueError):
        outcome_result([a, b])


def test_shares_are_absent_without_observations() -> None:
    result = outcome_result([Dataset.of("e", 10, {}, source=src("exam", "q1"))])
    c = result.contribution
    assert c is not None
    assert c.dichotomous_share is None
    assert all(i.share is None and not i.warning for i in c.instruments)
    assert all(x.share is None and not x.warning for x in c.courses)
    assert result.categories is None


# --- Engine-level parts of AC-26.3 – AC-26.5 ----------------------------------------------

RESULT_TYPES = [
    OutcomeResult,
    Statistics,
    TargetEvaluation,
    CategoryShare,
    Contribution,
    DatasetShare,
    InstrumentShare,
    CourseShare,
    Diagnostic,
    CloEntry,
    Coverage,
]


def _names(cls: type) -> set[str]:
    fields = {f.name for f in dataclasses.fields(cls)}
    properties = {n for n, v in vars(cls).items() if isinstance(v, property)}
    return fields | properties


def test_ac_26_3_counts_are_observations_never_students() -> None:
    for cls in RESULT_TYPES:
        assert not any("student" in name for name in _names(cls)), cls.__name__


def test_ac_26_5_no_inferential_statistics() -> None:
    forbidden = ("confidence", "interval", "p_value", "pvalue", "significan", "standard_error")
    for cls in RESULT_TYPES:
        for name in _names(cls):
            assert not any(word in name for word in forbidden), (cls.__name__, name)
