"""Normalization of raw scores to the 0 – 5 scale (MR-01 – MR-04; BR-R01)."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from argos.engine.numbers import Number, exact

FIVE = Fraction(5)
ZERO = Fraction(0)


class NonAssessable(ValueError):
    """A component whose maximum is missing or zero, or not above its minimum (MR-04)."""


@dataclass(frozen=True)
class Scale:
    """A component's maximum and minimum. Build it with `Scale.of`, which validates."""

    maximum: Fraction
    minimum: Fraction = ZERO

    @classmethod
    def of(cls, maximum: Number | None, minimum: Number = 0) -> Scale:
        if maximum is None:
            raise NonAssessable("the component has no maximum score")
        top, bottom = exact(maximum), exact(minimum)
        if top <= 0:
            raise NonAssessable("the component's maximum score is zero or less")
        if bottom < 0:
            # M-1.0 defines min–max only for a minimum above zero (MR-02).
            raise NonAssessable("the component's minimum score is below zero")
        if top <= bottom:
            raise NonAssessable("the component's maximum is not above its minimum")
        return cls(top, bottom)


@dataclass(frozen=True)
class Normalized:
    """One normalized observation, with whether the cap or the floor applied (MR-03)."""

    value: Fraction
    capped: bool = False
    floored: bool = False


def normalize(raw: Number, scale: Scale) -> Normalized:
    """x = (r − a)/(m − a) × 5, capped at 5 and floored at 0 per observation.

    With a minimum of 0 this is r/m × 5 (MR-01); with a minimum above 0 it is min–max
    (MR-02). The raw value itself is never changed (MR-03).
    """
    x = (exact(raw) - scale.minimum) / (scale.maximum - scale.minimum) * FIVE
    if x > FIVE:
        return Normalized(FIVE, capped=True)
    if x < ZERO:
        return Normalized(ZERO, floored=True)
    return Normalized(x)
