"""The methodology version and the configured values a result uses (MR-38 – MR-40, MR-43,
MR-44).

Configured values are settings, not rules: changing one never creates a methodology
version. Each result records the values it used, so a finalized result keeps them
(MR-40; AC-24.4). Resolving a value through institution → program → outcome and by term
is the `settings` module's job; the engine receives the resolved values.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable
from dataclasses import dataclass, field
from fractions import Fraction

from argos.engine.numbers import Number, exact, rational_string

METHODOLOGY_VERSION = "M-1.0"
"""The approved methodology (D-085)."""

type Record = dict[str, str | int | list[dict[str, str]]]


@dataclass(frozen=True)
class Category:
    """A performance category: a label and an inclusive lower bound (MR-44)."""

    label: str
    lower_bound: Fraction


@dataclass(frozen=True)
class CategorySet:
    """Contiguous categories covering 0 – 5 exactly once, ascending by lower bound.

    The first starts at 0; the last includes 5.00. Build with `CategorySet.of`.
    """

    categories: tuple[Category, ...]

    @classmethod
    def of(cls, categories: Iterable[tuple[str, Number]]) -> CategorySet:
        built = tuple(Category(label, exact(bound)) for label, bound in categories)
        if not built:
            raise ValueError("a category set needs at least one category")
        if built[0].lower_bound != 0:
            raise ValueError("the first category must start at 0")
        bounds = [c.lower_bound for c in built]
        if any(b <= a for a, b in itertools.pairwise(bounds)):
            raise ValueError("lower bounds must strictly increase")
        if bounds[-1] > 5:
            raise ValueError("lower bounds must be at most 5")
        labels = [c.label.strip() for c in built]
        if not all(labels) or len(set(labels)) != len(labels):
            raise ValueError("each category needs a distinct, non-empty label")
        return cls(built)

    def category_of(self, value: Fraction) -> Category:
        """The category containing a normalized value (exact comparison)."""
        if not 0 <= value <= 5:
            raise ValueError(f"{value} is outside the 0 – 5 scale")
        return [c for c in self.categories if c.lower_bound <= value][-1]


DEFAULT_CATEGORIES = CategorySet.of(
    [("Below", 0), ("Approaching", 2), ("Meets", 3), ("Exceeds", 4)]
)
"""The initial set every program starts with (MR-44)."""


def _within(name: str, value: Fraction, low: int, high: int) -> Fraction:
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


@dataclass(frozen=True)
class Configuration:
    """Every configured value a result depends on. Percentages are 0 – 100.

    Defaults are the institutional defaults (MR-38, MR-39, MR-43, MR-44).
    """

    mean_target: Fraction = Fraction(7, 2)
    observation_threshold: Fraction = Fraction(3)
    percentage_target: Fraction = Fraction(75)
    diagnostic_difference_threshold: Fraction = Fraction(1, 2)
    low_n_threshold: int = 10
    instrument_share_threshold: Fraction = Fraction(50)
    course_share_threshold: Fraction = Fraction(60)
    categories: CategorySet = field(default=DEFAULT_CATEGORIES)
    methodology_version: str = METHODOLOGY_VERSION

    @classmethod
    def of(
        cls,
        *,
        mean_target: Number = Fraction(7, 2),
        observation_threshold: Number = 3,
        percentage_target: Number = 75,
        diagnostic_difference_threshold: Number = Fraction(1, 2),
        low_n_threshold: int = 10,
        instrument_share_threshold: Number = 50,
        course_share_threshold: Number = 60,
        categories: CategorySet = DEFAULT_CATEGORIES,
    ) -> Configuration:
        """Validate values with the ranges the settings table enforces (database design)."""
        if isinstance(low_n_threshold, bool) or not isinstance(low_n_threshold, int):
            raise TypeError("the low-N threshold must be an integer")
        if low_n_threshold < 1:
            raise ValueError("the low-N threshold must be at least 1")
        return cls(
            mean_target=_within("the mean target", exact(mean_target), 0, 5),
            observation_threshold=_within(
                "the observation threshold", exact(observation_threshold), 0, 5
            ),
            percentage_target=_within("the percentage target", exact(percentage_target), 0, 100),
            diagnostic_difference_threshold=_within(
                "the diagnostic-difference threshold", exact(diagnostic_difference_threshold), 0, 5
            ),
            low_n_threshold=low_n_threshold,
            instrument_share_threshold=_within(
                "the instrument-share threshold", exact(instrument_share_threshold), 0, 100
            ),
            course_share_threshold=_within(
                "the course-share threshold", exact(course_share_threshold), 0, 100
            ),
            categories=categories,
        )

    def record(self) -> Record:
        """The values themselves, as exact strings, for a result or a manifest (MR-40)."""
        return {
            "methodology_version": self.methodology_version,
            "mean_target": rational_string(self.mean_target),
            "observation_threshold": rational_string(self.observation_threshold),
            "percentage_target": rational_string(self.percentage_target),
            "diagnostic_difference_threshold": rational_string(
                self.diagnostic_difference_threshold
            ),
            "low_n_threshold": self.low_n_threshold,
            "instrument_share_threshold": rational_string(self.instrument_share_threshold),
            "course_share_threshold": rational_string(self.course_share_threshold),
            "categories": [
                {"label": c.label, "lower_bound": rational_string(c.lower_bound)}
                for c in self.categories.categories
            ],
        }


DEFAULT_CONFIGURATION = Configuration()
