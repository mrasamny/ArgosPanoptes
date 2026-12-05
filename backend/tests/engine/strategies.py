"""Hypothesis strategies for synthetic evidence. Synthetic data only."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from hypothesis import strategies as st

from argos.engine import Dataset, Distribution, Mode, Source

MAXIMA = [Decimal(1), Decimal(2), Decimal(4), Decimal(10), Decimal("0.55"), Decimal(100)]
INSTRUMENTS = {"exam": Mode.ITEMS, "lab": Mode.TOTAL, "survey": None}


@st.composite
def frequencies(draw: st.DrawFn, maximum: Decimal, min_size: int = 0) -> dict[Fraction, int]:
    """Raw scores from 10% below zero to 20% above the maximum (cap and floor included)."""
    steps = st.integers(min_value=-2, max_value=24).map(lambda k: Fraction(maximum) * k / 20)
    counts = st.integers(min_value=1, max_value=40)
    return draw(st.dictionaries(steps, counts, min_size=min_size, max_size=8))


@st.composite
def dataset(draw: st.DrawFn, key: str, min_size: int = 0) -> Dataset:
    maximum = draw(st.sampled_from(MAXIMA))
    minimum = draw(st.sampled_from([0, 1])) if maximum > 1 else 0
    instrument = draw(st.sampled_from(sorted(INSTRUMENTS)))
    source = Source(
        instrument=instrument,
        component=key,
        course=draw(st.sampled_from(["CSC 201", "CSC 310"])),
        unit="unit",
        mode=INSTRUMENTS[instrument],
        group_graded=draw(st.booleans()),
    )
    return Dataset.of(
        key, maximum, draw(frequencies(maximum, min_size)), minimum=minimum, source=source
    )


@st.composite
def evidence(draw: st.DrawFn, min_datasets: int = 0, max_datasets: int = 6) -> list[Dataset]:
    """Datasets with distinct keys."""
    count = draw(st.integers(min_value=min_datasets, max_value=max_datasets))
    return [draw(dataset(f"d{i}")) for i in range(count)]


@st.composite
def distributions(draw: st.DrawFn) -> Distribution:
    """Non-empty normalized distributions on the 0 – 5 scale."""
    values = st.integers(min_value=0, max_value=60).map(lambda k: Fraction(k, 12))
    pairs = draw(
        st.dictionaries(values, st.integers(min_value=1, max_value=30), min_size=1, max_size=10)
    )
    return Distribution.of(pairs.items())
