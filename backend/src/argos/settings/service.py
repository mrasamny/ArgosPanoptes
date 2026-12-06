"""Institutional targets and thresholds (BR-R11 – BR-R13; AC-24.4, AC-25.5; database design
§5.9; UI design §10.7).

Each setting is a series of immutable versions. A change appends a version effective
from a chosen term, stamped with a revision from the global clock, and is audited with
the value it replaces and the new value (AC-24.4, AC-25.5). Nothing is edited in place,
so a finalized result keeps the values it was finalized with (I-8), and a threshold
change never alters official attainment (the engine reads thresholds only for flags).

The version in effect for a term (database design §6.1) is the one with the greatest
(effective sequence, version number) whose effective sequence is at most the term's —
a session uses its parent term's sequence (AC-05.1) — and whose revision is at most the
bound (the current revision for preliminary results).

Program and outcome overrides of the three target measures (AC-07.3, AC-07.5) arrive with
PLOs in I-3; I-2 manages the institution-wide values.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any

from sqlalchemy import Connection, Engine, text

from argos.audit import service as audit
from argos.db.revision import current_revision, versioning
from argos.errors import Invalid
from argos.terms.service import effective_sequence

# Display order and allowed ranges (database design §5.9: the CHECK constraint).
SETTINGS: dict[str, tuple[str, Decimal, Decimal | None]] = {
    "mean_target": ("Mean target", Decimal(0), Decimal(5)),
    "observation_threshold": ("Observation threshold", Decimal(0), Decimal(5)),
    "percentage_target": ("Percentage target (%)", Decimal(0), Decimal(100)),
    "diagnostic_difference_threshold": ("Diagnostic difference threshold", Decimal(0), Decimal(5)),
    "low_n_threshold": ("Low-N threshold (observations)", Decimal(1), None),
    "instrument_share_threshold": ("Instrument share warning (%)", Decimal(0), Decimal(100)),
    "course_share_threshold": ("Course share warning (%)", Decimal(0), Decimal(100)),
}


@dataclass(frozen=True)
class SettingVersion:
    id: int
    setting_key: str
    version_no: int
    effective_from_term_id: int | None
    effective_from_code: str | None
    effective_from_seq: int | None
    revision_no: int
    value: Decimal


def parse_value(key: str, raw: str | int | Decimal) -> Decimal:
    """An exact value in the setting's range, with at most four decimals (DECIMAL(9,4))."""
    if key not in SETTINGS:
        raise Invalid(f"Unknown setting {key!r}.")
    if isinstance(raw, (float, bool)):
        raise Invalid("Send the value as a decimal string.")
    try:
        value = Decimal(str(raw).strip())
    except InvalidOperation as err:
        raise Invalid("The value is not a number.") from err
    if not value.is_finite() or value.as_tuple().exponent < -4:  # type: ignore[operator]
        raise Invalid("The value has at most four decimal places.")
    _, low, high = SETTINGS[key]
    if value < low or (high is not None and value > high):
        bound = f"between {low} and {high}" if high is not None else f"at least {low}"
        raise Invalid(f"The value must be {bound}.")
    if key == "low_n_threshold" and value != value.to_integral_value():
        raise Invalid("The low-N threshold is a whole number of observations.")
    return value


def versions(conn: Connection) -> list[SettingVersion]:
    rows = conn.execute(
        text(
            "SELECT s.id, s.setting_key, s.version_no, s.effective_from_term_id, t.code,"
            " s.effective_from_seq, s.revision_no, s.value FROM setting_value s"
            " LEFT JOIN term t ON t.id = s.effective_from_term_id"
            " WHERE s.scope_type = 'institution'"
            " ORDER BY s.setting_key, s.effective_from_seq IS NOT NULL, s.effective_from_seq,"
            " s.version_no"
        )
    ).all()
    return [SettingVersion(*r) for r in rows]


def _in_effect(
    conn: Connection, key: str, sequence: int | None, revision: int
) -> SettingVersion | None:
    row = conn.execute(
        text(
            "SELECT s.id, s.setting_key, s.version_no, s.effective_from_term_id, t.code,"
            " s.effective_from_seq, s.revision_no, s.value FROM setting_value s"
            " LEFT JOIN term t ON t.id = s.effective_from_term_id"
            " WHERE s.setting_key = :k AND s.scope_type = 'institution'"
            " AND (s.effective_from_seq IS NULL OR s.effective_from_seq <= :seq)"
            " AND s.revision_no <= :rev"
            " ORDER BY COALESCE(s.effective_from_seq, -2147483648) DESC, s.version_no DESC"
            " LIMIT 1"
        ),
        {"k": key, "seq": sequence if sequence is not None else -2147483648, "rev": revision},
    ).one_or_none()
    return None if row is None else SettingVersion(*row)


def resolve(
    conn: Connection, term_id: int, revision: int | None = None
) -> dict[str, SettingVersion]:
    """The institutional version of every setting in effect for a term or session."""
    sequence = effective_sequence(conn, term_id)
    bound = current_revision(conn) if revision is None else revision
    resolved = {}
    for key in SETTINGS:
        version = _in_effect(conn, key, sequence, bound)
        if version is None:  # the seeded defaults always exist (migration 0002)
            raise RuntimeError(f"no institutional value for {key}")
        resolved[key] = version
    return resolved


def engine_values(resolved: dict[str, SettingVersion]) -> dict[str, Any]:
    """The resolved values as exact engine inputs (`argos.engine.Configuration.of`)."""
    return {
        key: int(v.value) if key == "low_n_threshold" else Fraction(v.value)
        for key, v in resolved.items()
    }


def change(
    engine: Engine,
    *,
    actor: audit.Actor,
    request_id: str,
    key: str,
    value: str | int | Decimal,
    effective_from_term_id: int,
) -> int:
    """Append a new institutional version effective from a term; returns its revision.
    Audited with the value it replaces for that term and the new value."""
    new_value = parse_value(key, value)
    with versioning(engine, "setting_change", actor.user_id) as rev:
        conn = rev.connection
        term = conn.execute(
            text("SELECT sequence, code FROM term WHERE id = :i"), {"i": effective_from_term_id}
        ).one_or_none()
        if term is None:
            raise Invalid("The term does not exist.")
        if term.sequence is None:
            raise Invalid("A setting takes effect from a term, not a session.")
        replaced = _in_effect(conn, key, term.sequence, rev.revision_no)
        version_no = int(
            conn.execute(
                text(
                    "SELECT COALESCE(MAX(version_no), 0) + 1 FROM setting_value"
                    " WHERE setting_key = :k AND scope_type = 'institution'"
                ),
                {"k": key},
            ).scalar_one()
        )
        conn.execute(
            text(
                "INSERT INTO setting_value (setting_key, scope_type, version_no,"
                " effective_from_term_id, effective_from_seq, revision_no, value)"
                " VALUES (:k, 'institution', :v, :t, :s, :r, :val)"
            ),
            {
                "k": key,
                "v": version_no,
                "t": effective_from_term_id,
                "s": term.sequence,
                "r": rev.revision_no,
                "val": new_value,
            },
        )
        audit.write(
            conn,
            actor=actor,
            action="setting_changed",
            entity_type="setting",
            entity_id=key,
            request_id=request_id,
            revision_no=rev.revision_no,
            previous=None
            if replaced is None
            else {"value": replaced.value, "version_no": replaced.version_no},
            new={
                "value": new_value,
                "version_no": version_no,
                "effective_from_term": term.code,
                "scope": "institution",
            },
        )
        return rev.revision_no
