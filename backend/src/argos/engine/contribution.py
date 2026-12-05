"""Contribution analysis and warnings (MR-41 – MR-43; BR-R13).

Dataset, instrument and course shares are exclusive groupings of an outcome's distinct
observations. CLOs are only listed: their contributions overlap and are never shares
(MR-42, AC-25.3). Warnings are rule-based indicators and never change attainment.
Reporting-unit shares are post-MVP (MR-41).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction

from argos.engine.configuration import Configuration
from argos.engine.evidence import Dataset, Mode, Pool, Source


@dataclass(frozen=True)
class DatasetShare:
    key: str
    n: int
    mean: Fraction | None
    share: Fraction | None
    """N(d)/ΣN, 0 – 1; None when ΣN = 0."""


@dataclass(frozen=True)
class InstrumentShare:
    instrument: str
    mode: Mode | None
    components: int
    """Distinct components of the instrument in E(o): its mapped items in Items mode."""
    n: int
    share: Fraction | None
    warning: bool
    group_graded: bool


@dataclass(frozen=True)
class CourseShare:
    course: str
    n: int
    share: Fraction | None
    warning: bool


@dataclass(frozen=True)
class Contribution:
    datasets: tuple[DatasetShare, ...]
    instruments: tuple[InstrumentShare, ...]
    courses: tuple[CourseShare, ...]
    clos: tuple[str, ...]
    """Contributing CLOs: those sharing at least one valid observation with the outcome,
    listed without percentages (MR-41, MR-42)."""
    dichotomous_n: int
    dichotomous_share: Fraction | None
    """Observations from datasets whose valid observations are all 0.00 or 5.00 (D-082)."""

    @property
    def group_graded(self) -> tuple[str, ...]:
        return tuple(i.instrument for i in self.instruments if i.group_graded)


def _share(n: int, total: int) -> Fraction | None:
    return Fraction(n, total) if total else None


def _flag(share: Fraction | None, threshold_percent: Fraction) -> bool:
    return share is not None and share * 100 >= threshold_percent


def _source(dataset: Dataset) -> Source:
    if dataset.source is None:
        raise ValueError(f"contribution analysis needs the source of dataset {dataset.key}")
    return dataset.source


def _groups(datasets: Iterable[Dataset], by: Callable[[Source], str]) -> dict[str, list[Dataset]]:
    groups: dict[str, list[Dataset]] = {}
    for d in datasets:
        groups.setdefault(by(_source(d)), []).append(d)
    return dict(sorted(groups.items()))


def contribution(
    pool: Pool,
    configuration: Configuration,
    clo_pools: Mapping[str, Pool] | None = None,
) -> Contribution:
    """Analyse what drives an outcome's result. Every dataset must carry its source."""
    total = pool.n
    instruments = []
    for key, members in _groups(pool.datasets, lambda s: s.instrument).items():
        modes = {_source(d).mode for d in members}
        if len(modes) != 1:
            raise ValueError(f"instrument {key} has datasets with different selection modes")
        n = sum(d.n for d in members)
        share = _share(n, total)
        instruments.append(
            InstrumentShare(
                instrument=key,
                mode=modes.pop(),
                components=len({_source(d).component for d in members}),
                n=n,
                share=share,
                warning=_flag(share, configuration.instrument_share_threshold),
                group_graded=any(_source(d).group_graded for d in members),
            )
        )
    courses = []
    for key, members in _groups(pool.datasets, lambda s: s.course).items():
        n = sum(d.n for d in members)
        share = _share(n, total)
        courses.append(
            CourseShare(key, n, share, _flag(share, configuration.course_share_threshold))
        )
    # A CLO contributes only through a shared dataset with valid observations, so a
    # mapped CLO whose evidence is all N = 0 is listed in coverage, not here (REV-030).
    valid = {d.key for d in pool.datasets if d.n > 0}
    clos = tuple(sorted(clo for clo, p in (clo_pools or {}).items() if valid & set(p.keys)))
    dichotomous_n = sum(d.n for d in pool.datasets if d.dichotomous)
    return Contribution(
        datasets=tuple(
            DatasetShare(d.key, d.n, d.distribution.mean, _share(d.n, total)) for d in pool.datasets
        ),
        instruments=tuple(instruments),
        courses=tuple(courses),
        clos=clos,
        dichotomous_n=dichotomous_n,
        dichotomous_share=_share(dichotomous_n, total),
    )
