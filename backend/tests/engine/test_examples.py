"""The methodology's worked examples 2 – 12 and the SRS examples, as fixtures.

Every expected value is derived by hand and recorded as an exact fraction (plan §6.2,
NFR-TST-001). AC-17.4, AC-22.1, AC-24.1 – AC-24.4, AC-25.2, AC-25.5, AC-25.6, AC-26.1.
"""

from __future__ import annotations

from fractions import Fraction as F

import pytest

from argos.engine import (
    Configuration,
    Dataset,
    Mode,
    OutcomeResult,
    Status,
    format_fixed,
    format_percent,
    histogram,
    outcome_result,
    pool,
)
from tests.engine.helpers import nt, src

# --- Example 2 / Example 12: CSC 201-01, CLO 2 -------------------------------------------

MIDTERM_Q3 = Dataset.of("midterm-q3", 4, {4: 12, 3: 10, 2: 5, 0: 3})
LAB_2 = Dataset.of("lab-2", 20, {20: 9, 16: 11, 12: 6, 8: 2})
PROJECT_DESIGN = Dataset.of("project-design", 4, {4: 8, 3: 14, 2: 6, 1: 2}, minimum=1)


def test_example_2_several_instruments_contributing_to_a_clo() -> None:
    assert (MIDTERM_Q3.n, MIDTERM_Q3.total) == (30, F(110))
    assert (LAB_2.n, LAB_2.total) == (28, F(111))
    assert (PROJECT_DESIGN.n, PROJECT_DESIGN.total) == (30, F(290, 3))
    clo = pool([MIDTERM_Q3, LAB_2, PROJECT_DESIGN])
    assert (clo.n, clo.total, clo.attainment) == (88, F(953, 3), F(953, 264))
    assert format_fixed(F(953, 264)) == "3.61"
    # The average of the three component means (wrong) is 3.62.
    means = [F(110, 30), F(111, 28), F(290, 90)]
    assert format_fixed(sum(means, F(0)) / 3) == "3.62"


def test_example_12_pooled_distribution_reproduces_attainment() -> None:
    result = outcome_result([MIDTERM_Q3, LAB_2, PROJECT_DESIGN])
    stats = result.statistics
    assert stats is not None
    assert stats.frequencies == (
        (F(0), 5),
        (F(5, 3), 6),
        (F(2), 2),
        (F(5, 2), 5),
        (F(3), 6),
        (F(10, 3), 14),
        (F(15, 4), 10),
        (F(4), 11),
        (F(5), 29),
    )
    assert stats.mean == result.attainment == F(953, 264)
    assert (stats.median, stats.q1, stats.q3) == (F(15, 4), F(3), F(5))
    assert format_fixed(stats.sd) == "1.35"
    assert (stats.minimum, stats.maximum) == (F(0), F(5))
    assert stats.at_or_above == 70
    assert format_percent(stats.at_or_above_share) == "79.55%"
    # Histogram bins are a display aid; their midpoint mean is wrong (MR-31, AC-26.4).
    bins = histogram(result.pool.distribution, [0, 1, 2, 3, 4, 5])
    assert bins == (5, 6, 7, 30, 40)
    midpoints = [F(1, 2), F(3, 2), F(5, 2), F(7, 2), F(9, 2)]
    binned = sum((m * c for m, c in zip(midpoints, bins, strict=True)), F(0)) / 88
    assert format_fixed(binned) == "3.57"
    assert binned != stats.mean


# --- Example 3: several sections ----------------------------------------------------------


def test_example_3_course_pools_unrounded_section_sums() -> None:
    s01, s02 = nt("csc201-01", 12, 41), nt("csc201-02", 35, 101)
    course = pool([s01, s02])
    assert (course.n, course.total, course.attainment) == (47, F(142), F(142, 47))
    assert format_fixed(F(142, 47)) == "3.02"
    assert format_fixed((F(41, 12) + F(101, 35)) / 2) == "3.15"  # average of means (wrong)
    assert format_fixed((12 * F("3.42") + 35 * F("2.89")) / 47) == "3.03"  # rounded (wrong)


# --- Example 4: several CLOs, no overlap; the diagnostic ----------------------------------


def test_example_4_plo_and_diagnostic_below_the_flag() -> None:
    clo1 = [nt("csc201", 100, 450)]
    clo2 = [nt("csc310", 20, 50)]
    clo3 = [nt("csc405", 80, 300)]
    result = outcome_result(
        clo1 + clo2 + clo3, mapped_clos={"CLO 1": clo1, "CLO 2": clo2, "CLO 3": clo3}
    )
    assert (result.n, result.attainment) == (200, F(4))
    d = result.diagnostic
    assert d is not None
    assert d.value == F(43, 12)
    assert format_fixed(F(43, 12)) == "3.58"
    assert d.difference == F(5, 12)
    assert format_fixed(F(5, 12)) == "0.42"
    assert not d.flagged


# --- Example 5 / AC-22.1: evidence mapped to several CLOs of the same PLO -----------------

Q1 = nt("Q1", 20, 80)
Q2 = nt("Q2", 20, 60)


def test_example_5_ac_22_1_a_dataset_on_two_paths_counts_once() -> None:
    clo1, clo2 = [Q1], [Q1, Q2]
    assert pool(clo1).attainment == F(4)
    assert pool(clo2).attainment == F(7, 2)
    plo = outcome_result(clo1 + clo2, mapped_clos={"CLO 1": clo1, "CLO 2": clo2})
    assert (plo.n, plo.pool.total, plo.attainment) == (40, F(140), F(7, 2))
    assert plo.pool.keys == ("Q1", "Q2")
    # Without deduplication (wrong): Q1 twice and Q2.
    assert F(80 + 80 + 60, 60) == F(11, 3) != plo.attainment
    assert format_fixed(F(11, 3)) == "3.67"


# --- Example 6: a shared course in two programs ------------------------------------------


def test_example_6_shared_course_in_two_programs() -> None:
    a, b, c = nt("A", 40, 150), nt("B", 40, 120), nt("C", 30, 105)
    cs_clo1, cs_clo2 = [a, c], [b, c]
    assert pool(cs_clo1).attainment == F(255, 70)
    assert format_fixed(F(255, 70)) == "3.64"
    assert pool(cs_clo2).attainment == F(225, 70)
    assert format_fixed(F(225, 70)) == "3.21"
    math_m1 = pool(cs_clo1 + cs_clo2)
    assert (math_m1.n, math_m1.attainment) == (110, F(375, 110))
    assert format_fixed(F(375, 110)) == "3.41"
    assert format_fixed(F(480, 140)) == "3.43"  # without deduplication (wrong)


# --- Example 7: several PLOs contributing to an accreditation outcome ---------------------


def test_example_7_accreditation_outcome_from_distinct_evidence() -> None:
    d1, d2, d3 = nt("D1", 50, 200), nt("D2", 30, 90), nt("D3", 20, 40)
    plo1, plo3 = pool([d1, d2]), pool([d2, d3])
    assert (plo1.n, plo1.total, plo1.attainment) == (80, F(290), F(29, 8))
    assert format_fixed(F(29, 8)) == "3.63"
    assert (plo3.n, plo3.total, plo3.attainment) == (50, F(130), F(13, 5))
    x = pool([d1, d2, d2, d3])
    assert (x.n, x.total, x.attainment) == (100, F(330), F(33, 10))
    assert format_fixed((F(29, 8) + F(13, 5)) / 2) == "3.11"  # average of PLOs (wrong)
    assert format_fixed(F(420, 130)) == "3.23"  # D2 counted twice (wrong)


# --- Example 8 / AC-24.1 – AC-24.4 / AC-25.2 / AC-25.5 -----------------------------------


def exam_items(course: str = "CSC 201") -> list[Dataset]:
    """Ten exam questions, each with 30 observations and a mean of 4.50."""
    return [
        nt(f"exam-q{i}", 30, 135, src("exam", f"q{i}", course=course, mode=Mode.ITEMS))
        for i in range(1, 11)
    ]


def capstone(course: str = "CSC 499") -> Dataset:
    return nt("capstone", 30, 60, src("capstone", "total", course=course, mode=Mode.TOTAL))


def example_8(config: Configuration | None = None, same_course: bool = False) -> OutcomeResult:
    exam = exam_items()
    cap = capstone("CSC 201" if same_course else "CSC 499")
    return outcome_result(
        [*exam, cap],
        config or Configuration(),
        mapped_clos={"CLO 1": exam, "CLO 2": [cap]},
    )


def test_ac_24_1_items_mode_official_diagnostic_flag_and_coverage() -> None:
    result = example_8()
    assert (result.n, result.pool.total, result.attainment) == (330, F(1410), F(47, 11))
    assert format_fixed(F(47, 11)) == "4.27"
    d = result.diagnostic
    assert d is not None
    assert d.value == F(13, 4)
    assert format_fixed(d.value) == "3.25"
    assert d.difference == F(45, 44)
    assert format_fixed(F(45, 44)) == "1.02"
    assert d.flagged
    assert (d.assessed, d.mapped) == (2, 2)
    assert result.coverage is not None and result.coverage.complete
    assert result.status is Status.CALCULATED
    assert [(c.clo, c.n, c.attainment, c.low_n) for c in d.clos] == [
        ("CLO 1", 300, F(9, 2), False),
        ("CLO 2", 30, F(2), False),
    ]


def test_ac_24_3_the_diagnostic_is_separate_and_labelled() -> None:
    result = example_8()
    assert result.diagnostic is not None
    assert result.diagnostic.label == "diagnostic"
    assert result.attainment == F(47, 11) != result.diagnostic.value


def test_ac_24_4_thresholds_change_only_the_flag_and_marker_and_are_recorded() -> None:
    config = Configuration.of(diagnostic_difference_threshold=F(11, 10), low_n_threshold=40)
    result = example_8(config)
    d = result.diagnostic
    assert d is not None
    assert not d.flagged
    assert [(c.clo, c.low_n) for c in d.clos] == [("CLO 1", False), ("CLO 2", True)]
    assert result.attainment == F(47, 11)
    assert result.record()["diagnostic_difference_threshold"] == "11/10"
    assert result.record()["low_n_threshold"] == 40
    assert example_8().record()["diagnostic_difference_threshold"] == "1/2"


def test_ac_24_2_low_n_clos_are_marked_and_kept_unassessed_ones_excluded() -> None:
    small = [nt("small", 5, 10)]  # N 5 < 10
    large = [nt("large", 40, 160)]
    empty = [Dataset.of("empty", 10, {})]  # no valid observations
    result = outcome_result(small + large + empty, mapped_clos={"A": small, "B": large, "C": empty})
    d = result.diagnostic
    assert d is not None
    assert [(c.clo, c.assessed, c.low_n) for c in d.clos] == [
        ("A", True, True),
        ("B", True, False),
        ("C", False, False),
    ]
    assert d.value == (F(2) + F(4)) / 2  # C is excluded, not counted as 0
    assert (d.assessed, d.mapped) == (2, 3)
    assert result.status is Status.INCOMPLETE_COVERAGE
    assert result.attainment == F(170, 45)


def test_example_8_total_mode() -> None:
    exam = [nt("exam-total", 30, 135, src("exam", "total", mode=Mode.TOTAL))]
    cap = capstone()
    result = outcome_result([*exam, cap], mapped_clos={"CLO 1": exam, "CLO 2": [cap]})
    assert (result.n, result.attainment) == (60, F(13, 4))
    assert result.diagnostic is not None
    assert result.diagnostic.difference == 0
    assert result.contribution is not None
    by = {i.instrument: i for i in result.contribution.instruments}
    assert by["exam"].share == F(1, 2)
    assert by["exam"].warning  # 50.0% ≥ 50%: the threshold is inclusive


def test_ac_25_2_instrument_and_course_warnings() -> None:
    result = example_8()
    c = result.contribution
    assert c is not None
    by = {i.instrument: i for i in c.instruments}
    assert (by["exam"].mode, by["exam"].components, by["exam"].n) == (Mode.ITEMS, 10, 300)
    assert by["exam"].share == F(10, 11)
    assert format_percent(F(10, 11), 1) == "90.9%"
    assert by["exam"].warning and not by["capstone"].warning
    courses = {x.course: x for x in c.courses}
    assert courses["CSC 201"].share == F(10, 11) and courses["CSC 201"].warning
    assert not courses["CSC 499"].warning
    assert c.clos == ("CLO 1", "CLO 2")
    # Dataset shares are exclusive and sum to 1; CLOs carry no share (AC-25.3).
    assert sum((x.share or 0 for x in c.datasets), F(0)) == 1


def test_ac_25_5_instrument_threshold_95_does_not_flag_and_never_changes_attainment() -> None:
    result = example_8(Configuration.of(instrument_share_threshold=95))
    assert result.contribution is not None
    exam = next(i for i in result.contribution.instruments if i.instrument == "exam")
    assert not exam.warning
    assert result.attainment == example_8().attainment == F(47, 11)
    assert result.record()["instrument_share_threshold"] == "95"


def test_ac_25_6_dichotomous_share() -> None:
    question = Dataset.of("one-point", 1, {0: 12, 1: 18}, source=src("quiz", "q1"))
    others = [
        Dataset.of("lab", 10, {7: 40, 10: 30}, source=src("lab", "total", mode=Mode.TOTAL)),
    ]
    result = outcome_result([question, *others])
    c = result.contribution
    assert c is not None
    assert (result.n, c.dichotomous_n, c.dichotomous_share) == (100, 30, F(30, 100))
    assert format_percent(F(3, 10)) == "30.00%"
    # The lab has a 5.00 and a 3.50, so it is not dichotomous; all-5.00 data would be.
    assert not others[0].dichotomous
    assert Dataset.of("all-full", 1, {1: 4}).dichotomous
    assert not Dataset.of("empty", 1, {}).dichotomous


def test_group_graded_instruments_are_flagged() -> None:
    team = nt("team", 20, 80, src("team project", "total", mode=Mode.TOTAL, group_graded=True))
    solo = nt("solo", 20, 60, src("exam", "total", mode=Mode.TOTAL))
    result = outcome_result([team, solo])
    assert result.contribution is not None
    assert result.contribution.group_graded == ("team project",)


# --- Example 9 / AC-17.4 / AC-26.1: missing and exceptional data --------------------------

# R-02 classification happens in the browser import adapters (architecture §8.1). The
# engine receives the result: the valid raw scores, including the two auto-assigned zeros
# and the earned zero, and never the excluded records.
EXAMPLE_9 = Dataset.of("assignment", 10, {0: 3, 10: 8, 8: 10, 6: 7})


def test_ac_17_4_and_ac_26_1_statistics_and_targets() -> None:
    result = outcome_result([EXAMPLE_9])
    assert (result.n, result.pool.total, result.attainment) == (28, F(101), F(101, 28))
    assert format_fixed(F(101, 28)) == "3.61"
    stats = result.statistics
    assert stats is not None
    assert stats.frequencies == ((F(0), 3), (F(3), 7), (F(4), 10), (F(5), 8))
    assert (stats.median, stats.q1, stats.q3) == (F(4), F(3), F(5))
    assert format_fixed(stats.sd) == "1.45"
    assert (stats.minimum, stats.maximum) == (F(0), F(5))
    assert (stats.at_or_above, stats.at_or_above_share) == (25, F(25, 28))
    assert format_percent(F(25, 28)) == "89.29%"
    targets = result.targets
    assert targets is not None
    assert targets.mean_met and targets.percentage_met
    assert (targets.mean_target, targets.percentage_target) == (F(7, 2), F(75))


def test_example_9_empty_component_and_small_section() -> None:
    empty = Dataset.of("second", 10, {})
    assert outcome_result([empty]).status is Status.INSUFFICIENT_EVIDENCE
    assert outcome_result([]).status is Status.NOT_ASSESSED
    assert pool([EXAMPLE_9, empty]).attainment == F(101, 28)  # never treated as 0
    # A withheld section is never supplied to the engine (MR-11).
    plo2 = pool([nt("csc201", 56, 206)])
    assert format_fixed(plo2.attainment or 0) == "3.68"


# --- Example 10 / Example 11: periods ------------------------------------------------------


def test_example_10_revised_outcome_pooling() -> None:
    fall = pool([nt("fall", 56, 206)])
    spring = pool([nt("csc201-sp", 38, 144), nt("csc330-sp", 25, 70)])
    assert format_fixed(fall.attainment or 0) == "3.68"
    assert spring.attainment == F(214, 63)
    assert format_fixed(F(214, 63)) == "3.40"
    both = pool([*fall.datasets, *spring.datasets])
    assert both.attainment == F(420, 119)
    assert format_fixed(F(420, 119)) == "3.53"


def test_example_11_terms_pool_and_half_up_display() -> None:
    year = pool([nt("fall", 60, 216), nt("spring", 20, 90)])
    assert year.attainment == F(306, 80) == F(3825, 1000)
    assert format_fixed(year.attainment) == "3.83"
    assert format_fixed((F(216, 60) + F(90, 20)) / 2) == "4.05"  # average of terms (wrong)
    with_sessions = pool([nt("01", 30, 120), nt("s80", 15, 45), nt("s81", 12, 42)])
    assert with_sessions.attainment == F(207, 57)
    assert format_fixed(F(207, 57)) == "3.63"
    assert pool([nt("01", 30, 120)]).attainment == 4


def test_mr_25_section_group_counts_once_at_course_level() -> None:
    course = pool([nt("group 01/02", 10, 35), nt("03", 20, 80)])
    assert course.attainment == F(115, 30)
    assert format_fixed(F(115, 30)) == "3.83"


# --- Performance categories (MR-44) --------------------------------------------------------


def test_default_categories_from_the_exact_distribution() -> None:
    result = outcome_result([EXAMPLE_9])
    assert result.categories is not None
    assert [(c.label, c.count, c.share) for c in result.categories] == [
        ("Below", 3, F(3, 28)),
        ("Approaching", 0, F(0)),
        ("Meets", 7, F(7, 28)),
        ("Exceeds", 18, F(18, 28)),
    ]


@pytest.mark.parametrize(
    ("value", "label"),
    [(F(0), "Below"), (F(1999, 1000), "Below"), (F(2), "Approaching"), (F(3), "Meets"),
     (F(3999, 1000), "Meets"), (F(4), "Exceeds"), (F(5), "Exceeds")],
)  # fmt: skip
def test_category_bounds_are_inclusive_lower_bounds(value: F, label: str) -> None:
    assert Configuration().categories.category_of(value).label == label


def test_ac_24_2_low_n_means_strictly_below_the_threshold() -> None:
    at, below = [nt("at", 10, 30)], [nt("below", 9, 27)]
    result = outcome_result(at + below, mapped_clos={"at": at, "below": below})
    assert result.diagnostic is not None
    assert [(c.clo, c.n, c.low_n) for c in result.diagnostic.clos] == [
        ("at", 10, False),
        ("below", 9, True),
    ]
