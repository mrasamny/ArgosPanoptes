"""Exact numbers and their presentation (MR-05, MR-30; BR-R10).

Every calculation uses `Fraction`. Binary floating point is refused at the boundary, so a
value such as 0.44/0.55 × 5 is exactly 4 (AC-21.4). Rounding happens only when a value is
displayed: half-up to two decimals, applied to the exact value (AC-26.6).
"""

from __future__ import annotations

import math
import re
from decimal import Decimal
from fractions import Fraction

type Number = int | Decimal | Fraction
"""An exact input: an integer, a stored DECIMAL, or a fraction. Never a float."""

_RATIONAL = re.compile(r"-?\d+(/[1-9]\d*)?")


def exact(value: Number) -> Fraction:
    """Return `value` as an exact fraction, refusing floats and non-finite decimals."""
    if isinstance(value, bool) or not isinstance(value, int | Decimal | Fraction):
        raise TypeError(
            f"exact arithmetic needs an int, Decimal or Fraction, not {type(value).__name__}"
        )
    if isinstance(value, Decimal) and not value.is_finite():
        raise ValueError(f"{value} is not a finite number")
    return Fraction(value)


def round_half_up(value: Number, places: int = 2) -> Fraction:
    """Round the exact value half-up (half away from zero) to `places` decimals."""
    if places < 0:
        raise ValueError("places must be zero or more")
    x = exact(value)
    scale = 10**places
    magnitude = math.floor(abs(x) * scale + Fraction(1, 2))
    return Fraction(magnitude if x >= 0 else -magnitude, scale)


def format_fixed(value: Number, places: int = 2) -> str:
    """Display a value rounded half-up to `places` decimals: 3.125 → "3.13"."""
    scaled = round_half_up(value, places) * 10**places
    units = int(scaled)  # exact: the rounded value has at most `places` decimals
    sign = "-" if units < 0 else ""
    whole, part = divmod(abs(units), 10**places)
    return f"{sign}{whole}.{part:0{places}d}" if places else f"{sign}{whole}"


def format_percent(share: Number, places: int = 2) -> str:
    """Display a share (0 – 1) as a percentage: 25/28 → "89.29%"."""
    return f"{format_fixed(exact(share) * 100, places)}%"


def rational_string(value: Fraction) -> str:
    """Serialize an exact value for a snapshot (architecture §10.4): "177/45", "4"."""
    return str(value)


def parse_rational(text: str) -> Fraction:
    """Read a value written by `rational_string`."""
    if not _RATIONAL.fullmatch(text):
        raise ValueError(f"not a rational string: {text!r}")
    return Fraction(text)
