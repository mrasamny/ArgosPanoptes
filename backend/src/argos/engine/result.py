"""An outcome's complete result: status (MR-26), statistics, targets, categories,
contribution and, for a PLO, coverage and the diagnostic.

The same function serves a component, an instrument, a section CLO, a course CLO, a PLO
and an accreditation outcome; only the datasets supplied differ (MR-21, AC-21.5, AC-26.2).
Results are immutable values. Each records the methodology version and configured values
it used (MR-40), so recomputing from what a result recorded reproduces it exactly.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction

from argos.engine.configuration import DEFAULT_CONFIGURATION, Configuration, Record
from argos.engine.contribution import Contribution, contribution
from argos.engine.diagnostic import Diagnostic, diagnostic
from argos.engine.evidence import Dataset, Pool, pool
from argos.engine.statistics import Statistics, describe
from argos.engine.targets import CategoryShare, TargetEvaluation, category_shares, evaluate_targets


class Status(StrEnum):
    """MR-26 (AC-23.1)."""

    NOT_ASSESSED = "not_assessed"
    """No eligible dataset reaches the outcome."""
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    """Datasets reach it, but none has a valid observation."""
    INCOMPLETE_COVERAGE = "incomplete_coverage"
    """Attainment is calculated, but a mapped or expected CLO has no valid observations."""
    CALCULATED = "calculated"
    """A calculated attainment, which may be below target."""


@dataclass(frozen=True)
class Coverage:
    """ "assessed CLOs n of m mapped" and, where designated, "n of e expected" (MR-26)."""

    assessed: int
    mapped: int
    expected_assessed: int | None = None
    expected: int | None = None

    @property
    def complete(self) -> bool:
        mapped_ok = self.assessed == self.mapped
        expected_ok = self.expected is None or self.expected_assessed == self.expected
        return mapped_ok and expected_ok


def coverage(clo_pools: Mapping[str, Pool], expected: Collection[str] | None = None) -> Coverage:
    """Count assessed CLOs. An expected CLO with no pool counts as not assessed."""
    assessed = {clo for clo, p in clo_pools.items() if p.n > 0}
    if expected is None:
        return Coverage(len(assessed), len(clo_pools))
    wanted = set(expected)
    return Coverage(len(assessed), len(clo_pools), len(assessed & wanted), len(wanted))


def status(outcome: Pool, cover: Coverage | None = None) -> Status:
    """MR-26: an unassessed CLO never contributes 0; missing evidence is never 0."""
    if not outcome.datasets:
        return Status.NOT_ASSESSED
    if outcome.n == 0:
        return Status.INSUFFICIENT_EVIDENCE
    if cover is not None and not cover.complete:
        return Status.INCOMPLETE_COVERAGE
    return Status.CALCULATED


@dataclass(frozen=True)
class OutcomeResult:
    configuration: Configuration
    pool: Pool
    status: Status
    statistics: Statistics | None
    targets: TargetEvaluation | None
    categories: tuple[CategoryShare, ...] | None
    contribution: Contribution | None
    """None unless every dataset carries its source."""
    coverage: Coverage | None
    """PLO results only."""
    diagnostic: Diagnostic | None
    """PLO results only; separate from, and never replacing, `attainment` (AC-24.3)."""

    @property
    def methodology_version(self) -> str:
        return self.configuration.methodology_version

    @property
    def attainment(self) -> Fraction | None:
        """Official attainment: ΣT/ΣN over the distinct datasets, or None (MR-10)."""
        return self.pool.attainment

    @property
    def n(self) -> int:
        return self.pool.n

    def record(self) -> Record:
        """What the result used: methodology, configured values and evidence (MR-40)."""
        used = self.configuration.record()
        used["datasets"] = [{"key": key} for key in self.pool.keys]
        return used


def outcome_result(
    datasets: Iterable[Dataset],
    configuration: Configuration = DEFAULT_CONFIGURATION,
    *,
    mapped_clos: Mapping[str, Iterable[Dataset]] | None = None,
    expected_clos: Collection[str] | None = None,
) -> OutcomeResult:
    """Compute an outcome's result from E(o).

    For a PLO, `mapped_clos` gives every CLO mapped to it with that CLO's course-level
    E(CLO), assessed or not; coverage and the diagnostic are then computed (MR-39).
    """
    outcome = pool(datasets)
    clo_pools = (
        {clo: pool(members) for clo, members in mapped_clos.items()}
        if mapped_clos is not None
        else None
    )
    cover = coverage(clo_pools, expected_clos) if clo_pools is not None else None
    sourced = all(d.source is not None for d in outcome.datasets)
    return OutcomeResult(
        configuration=configuration,
        pool=outcome,
        status=status(outcome, cover),
        statistics=describe(outcome, configuration.observation_threshold),
        targets=evaluate_targets(outcome, configuration),
        categories=category_shares(outcome, configuration.categories),
        contribution=contribution(outcome, configuration, clo_pools) if sourced else None,
        coverage=cover,
        diagnostic=(
            diagnostic(outcome.attainment, clo_pools, configuration)
            if clo_pools is not None
            else None
        ),
    )
