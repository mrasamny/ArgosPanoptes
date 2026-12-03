"""Distributions, evidence datasets and the one aggregation primitive.

Architecture §10.1 (ADR-005): every level computes `attain(E)` over a set of distinct
evidence versions. Levels differ only in which E the caller supplies (MR-21, AC-21.5).

- A dataset's identity is its key (its provenance), never its values (MR-20, AC-21.6).
  The same key supplied twice, for example through two mapping paths, counts once.
- Attainment is ΣT/ΣN, exact, and undefined when N = 0 (MR-10, MR-22).
- The pooled distribution is built from the same normalized values, so its mean equals
  attainment by construction (MR-27).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from fractions import Fraction
from functools import cached_property

from argos.engine.normalize import Scale, normalize
from argos.engine.numbers import Number, exact


class ConflictingEvidence(ValueError):
    """Two different datasets were supplied under the same key."""


def _count(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"an observation count must be a positive integer, not {value!r}")
    return value


@dataclass(frozen=True)
class Distribution:
    """A frequency table of normalized values: sorted, each value once, counts ≥ 1."""

    items: tuple[tuple[Fraction, int], ...] = ()

    @classmethod
    def of(cls, pairs: Iterable[tuple[Fraction, int]]) -> Distribution:
        counts: dict[Fraction, int] = {}
        for value, count in pairs:
            counts[value] = counts.get(value, 0) + _count(count)
        return cls(tuple(sorted(counts.items())))

    @property
    def n(self) -> int:
        """The number of observations."""
        return sum(count for _, count in self.items)

    @property
    def total(self) -> Fraction:
        """T: the sum of the normalized values."""
        return sum((value * count for value, count in self.items), Fraction(0))

    @property
    def mean(self) -> Fraction | None:
        """T/N, or None when there are no observations (never 0; MR-10)."""
        n = self.n
        return self.total / n if n else None

    def __add__(self, other: Distribution) -> Distribution:
        return Distribution.of(self.items + other.items)


class Mode(StrEnum):
    """An instrument's selection mode (MR-14)."""

    TOTAL = "total"
    ITEMS = "items"


@dataclass(frozen=True)
class Source:
    """Where a dataset came from, for contribution analysis (MR-41). Never a mapping."""

    instrument: str
    component: str
    course: str
    unit: str
    """The reporting unit: a section or a section group (MR-25)."""
    mode: Mode | None = None
    """None while the instrument has no mappings."""
    group_graded: bool = False


@dataclass(frozen=True)
class Dataset:
    """One evidence version: a component's raw-score frequencies in one reporting unit.

    Build it with `Dataset.of`, which validates and stores the raw scores exactly.
    """

    key: str
    scale: Scale
    frequencies: tuple[tuple[Fraction, int], ...]
    """(raw score, count), sorted by raw score; raw scores are stored uncapped."""
    source: Source | None = field(default=None)

    @classmethod
    def of(
        cls,
        key: str,
        maximum: Number | None,
        frequencies: Mapping[Number, int] | Iterable[tuple[Number, int]],
        *,
        minimum: Number = 0,
        source: Source | None = None,
    ) -> Dataset:
        if not key:
            raise ValueError("a dataset needs a key")
        pairs = frequencies.items() if isinstance(frequencies, Mapping) else frequencies
        seen: dict[Fraction, int] = {}
        for raw, count in pairs:
            value = exact(raw)
            if value in seen:
                raise ValueError(f"raw score {raw} appears twice in dataset {key}")
            seen[value] = _count(count)
        return cls(key, Scale.of(maximum, minimum), tuple(sorted(seen.items())), source)

    @cached_property
    def distribution(self) -> Distribution:
        """The normalized frequency table (MR-01 – MR-03)."""
        return Distribution.of(
            (normalize(raw, self.scale).value, count) for raw, count in self.frequencies
        )

    @property
    def n(self) -> int:
        return self.distribution.n

    @property
    def total(self) -> Fraction:
        return self.distribution.total

    @cached_property
    def capped_count(self) -> int:
        """Observations capped at 5.00; they are counted (MR-03)."""
        return sum(c for raw, c in self.frequencies if normalize(raw, self.scale).capped)

    @cached_property
    def floored_count(self) -> int:
        """Observations floored at 0.00; they are counted (MR-03)."""
        return sum(c for raw, c in self.frequencies if normalize(raw, self.scale).floored)

    @property
    def dichotomous(self) -> bool:
        """True when it has observations and every one is 0.00 or 5.00 (MR-41, D-082)."""
        values = {value for value, _ in self.distribution.items}
        return bool(values) and values <= {Fraction(0), Fraction(5)}


def distinct(datasets: Iterable[Dataset]) -> tuple[Dataset, ...]:
    """E as a set: each key once, sorted by key (MR-20).

    A key supplied again with the same content is the same evidence and is dropped. The
    same key with different content is an error: one key cannot name two versions.
    """
    by_key: dict[str, Dataset] = {}
    for dataset in datasets:
        held = by_key.setdefault(dataset.key, dataset)
        if held != dataset:
            raise ConflictingEvidence(f"two different datasets share the key {dataset.key}")
    return tuple(by_key[key] for key in sorted(by_key))


@dataclass(frozen=True)
class Pool:
    """attain(E): the distinct datasets of one outcome and their pooled distribution."""

    datasets: tuple[Dataset, ...]
    distribution: Distribution

    @property
    def n(self) -> int:
        """ΣN: valid observations (never students; MR-32)."""
        return self.distribution.n

    @property
    def total(self) -> Fraction:
        """ΣT."""
        return self.distribution.total

    @property
    def attainment(self) -> Fraction | None:
        """ΣT/ΣN exactly, or None when ΣN = 0 (MR-10, MR-21)."""
        return self.distribution.mean

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(d.key for d in self.datasets)

    @property
    def capped_count(self) -> int:
        return sum(d.capped_count for d in self.datasets)

    @property
    def floored_count(self) -> int:
        return sum(d.floored_count for d in self.datasets)


def pool(datasets: Iterable[Dataset]) -> Pool:
    """Pool the distinct datasets of E (architecture §10.1)."""
    members = distinct(datasets)
    combined = Distribution.of(pair for d in members for pair in d.distribution.items)
    return Pool(members, combined)
