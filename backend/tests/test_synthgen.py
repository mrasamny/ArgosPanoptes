"""The synthetic data generator skeleton (implementation plan §6.3)."""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from synthgen import generate


def test_same_seed_same_data() -> None:
    assert generate(7).to_json() == generate(7).to_json()
    assert generate(7).to_json() != generate(8).to_json()


def test_no_student_level_data() -> None:
    text = generate(3).to_json().lower()
    for word in ("student_id", "email", "sis", "canvas_user", "first_name", "last_name"):
        assert word not in text


def test_distributions_are_frequency_tables_within_range() -> None:
    for section in generate(5).sections:
        for instrument in section.instruments:
            for component in instrument.components:
                lo, hi = Decimal(component.min_score), Decimal(component.max_score)
                assert all(lo <= Decimal(raw) <= hi for raw in component.frequencies)
                assert sum(component.frequencies.values()) <= section.eligible_students
                assert all(count > 0 for count in component.frequencies.values())


def test_includes_small_sections_for_withholding_cases() -> None:
    eligible = [s.eligible_students for s in generate(11, courses=8).sections]
    assert any(n < 5 for n in eligible) and any(n >= 5 for n in eligible)


def test_section_numbers_keep_leading_zeros() -> None:
    assert {s.number for s in generate(1).sections} == {"01", "02"}
    json.loads(generate(1).to_json())
