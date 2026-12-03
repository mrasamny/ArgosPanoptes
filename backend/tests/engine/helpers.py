"""Building synthetic datasets for engine tests. Synthetic data only."""

from __future__ import annotations

from fractions import Fraction

from argos.engine import Dataset, Mode, Source


def nt(key: str, n: int, t: Fraction | int, source: Source | None = None) -> Dataset:
    """A dataset with N observations summing to T: N observations of T/N on a 0 – 5 scale.

    The engine normalizes x/5 × 5 = x, so N and T are exactly as given.
    """
    return Dataset.of(key, 5, {Fraction(t) / n: n}, source=source)


def src(
    instrument: str,
    component: str,
    course: str = "CSC 201",
    unit: str = "CSC 201-01",
    mode: Mode | None = Mode.ITEMS,
    group_graded: bool = False,
) -> Source:
    return Source(instrument, component, course, unit, mode, group_graded)
