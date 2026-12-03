"""The equal-weighted CLO diagnostic of a PLO (MR-39; BR-R12).

The unweighted mean of the course-level pooled attainment of each mapped CLO with at least
one valid observation. It is a separate value, always labelled diagnostic, and never
replaces official attainment (AC-24.3). Its thresholds change only its flag and markers.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from argos.engine.configuration import Configuration
from argos.engine.evidence import Pool


@dataclass(frozen=True)
class CloEntry:
    clo: str
    n: int
    """Observations (MR-32)."""
    attainment: Fraction | None
    """Course-level pooled attainment; None when the CLO is not assessed."""
    low_n: bool
    """N is above 0 and below the low-N threshold. The CLO still counts (AC-24.2)."""

    @property
    def assessed(self) -> bool:
        return self.n > 0


@dataclass(frozen=True)
class Diagnostic:
    clos: tuple[CloEntry, ...]
    value: Fraction | None
    """None when no mapped CLO is assessed."""
    official: Fraction | None
    difference: Fraction | None
    """|official − diagnostic|, exact."""
    flagged: bool
    difference_threshold: Fraction
    low_n_threshold: int
    label: Literal["diagnostic"] = "diagnostic"

    @property
    def assessed(self) -> int:
        """n in "n of m mapped CLOs assessed"."""
        return sum(1 for c in self.clos if c.assessed)

    @property
    def mapped(self) -> int:
        """m in "n of m mapped CLOs assessed"."""
        return len(self.clos)


def diagnostic(
    official: Fraction | None, clo_pools: Mapping[str, Pool], configuration: Configuration
) -> Diagnostic:
    """Compute the diagnostic from each mapped CLO's course-level pool.

    `clo_pools` holds every CLO mapped to the PLO, assessed or not. A CLO with no valid
    observations is excluded from the mean and counted as not assessed (AC-24.2).
    """
    threshold = configuration.low_n_threshold
    entries = tuple(
        CloEntry(
            clo=key,
            n=clo_pools[key].n,
            attainment=clo_pools[key].attainment,
            low_n=0 < clo_pools[key].n < threshold,
        )
        for key in sorted(clo_pools)
    )
    assessed = [c.attainment for c in entries if c.attainment is not None]
    value = sum(assessed, Fraction(0)) / len(assessed) if assessed else None
    difference = abs(official - value) if official is not None and value is not None else None
    return Diagnostic(
        clos=entries,
        value=value,
        official=official,
        difference=difference,
        flagged=difference is not None
        and difference >= configuration.diagnostic_difference_threshold,
        difference_threshold=configuration.diagnostic_difference_threshold,
        low_n_threshold=threshold,
    )
