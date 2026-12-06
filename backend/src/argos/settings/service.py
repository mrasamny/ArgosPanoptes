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

Program, PLO and CLO values of the three target measures (AC-07.3, AC-07.5, AC-08.3) and
programs' performance categories (MR-44) are versioned the same way (I-3).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any

from sqlalchemy import Connection, Engine, bindparam, text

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


# --- Program, PLO and CLO targets (BR-R11; AC-07.3, AC-07.5, AC-08.3; I-3) ----------------

TARGETS = ("mean_target", "observation_threshold", "percentage_target")
SCOPES = ("program", "plo", "clo")
_SCOPE_COLUMN = {"program": "program_id", "plo": "plo_id", "clo": "clo_id"}


@dataclass(frozen=True)
class ResolvedTarget:
    key: str
    value: Decimal
    source: str  # "institution", "program" or the outcome's scope ("plo" or "clo")
    version_no: int


def _scoped_in_effect(
    conn: Connection, key: str, scope: str, scope_id: int, sequence: int, revision: int
) -> Any:
    return conn.execute(
        text(
            "SELECT version_no, value FROM setting_value WHERE setting_key = :k"
            " AND scope_key = :sk AND effective_from_seq <= :seq AND revision_no <= :rev"
            " ORDER BY effective_from_seq DESC, version_no DESC LIMIT 1"
        ),
        {"k": key, "sk": f"{scope}:{scope_id}", "seq": sequence, "rev": revision},
    ).one_or_none()


def resolve_targets(
    conn: Connection,
    term_id: int,
    *,
    program_id: int | None = None,
    plo_id: int | None = None,
    clo_id: int | None = None,
    revision: int | None = None,
) -> dict[str, ResolvedTarget]:
    """BR-R11: each of the three measures resolves separately — the outcome's value in
    effect, else the program's (for a PLO), else the institution's (AC-07.5). A version
    whose value is empty clears that level, so the next applies (AC-07.3). A CLO target
    applies in every program that maps the CLO (AC-08.3), so a CLO has no program level."""
    sequence = effective_sequence(conn, term_id)
    bound_ = current_revision(conn) if revision is None else revision
    institution = resolve(conn, term_id, bound_)
    levels: list[tuple[str, int]] = []
    if plo_id is not None:
        levels.append(("plo", plo_id))
    if clo_id is not None:
        levels.append(("clo", clo_id))
    if program_id is not None and clo_id is None:
        levels.append(("program", program_id))
    resolved = {}
    for key in TARGETS:
        found = None
        for scope, scope_id in levels:
            row = _scoped_in_effect(conn, key, scope, scope_id, sequence, bound_)
            if row is not None and row.value is not None:
                found = ResolvedTarget(key, Decimal(row.value), scope, int(row.version_no))
                break
        resolved[key] = found or ResolvedTarget(
            key, institution[key].value, "institution", institution[key].version_no
        )
    return resolved


def scoped_versions(conn: Connection, scope: str, scope_ids: list[int]) -> list[dict[str, Any]]:
    """The target versions recorded for programs, PLOs or CLOs (history)."""
    if scope not in SCOPES or not scope_ids:
        return []
    keys = [f"{scope}:{i}" for i in scope_ids]
    rows = conn.execute(
        text(
            "SELECT s.setting_key, s.scope_key, s.version_no, s.effective_from_term_id,"
            " t.code AS effective_from_code, s.revision_no, s.value FROM setting_value s"
            " JOIN term t ON t.id = s.effective_from_term_id WHERE s.scope_key IN :keys"
            " ORDER BY s.scope_key, s.setting_key, s.effective_from_seq, s.version_no"
        ).bindparams(bindparam("keys", expanding=True)),
        {"keys": keys},
    ).all()
    return [{**dict(r._mapping), "scope_id": int(r.scope_key.split(":")[1])} for r in rows]


def change_target(
    engine: Engine,
    *,
    actor: audit.Actor,
    request_id: str,
    scope: str,
    scope_id: int,
    key: str,
    value: str | int | Decimal | None,
    effective_from_term_id: int,
) -> int:
    """Append a program, PLO or CLO target version effective from a term; an empty value
    clears it, so the next level applies (AC-07.3). Every change to a target is a new
    version, never an edit (architecture §14). Returns the revision."""
    if scope not in SCOPES:
        raise Invalid("A target belongs to a program, a PLO or a CLO.")
    if key not in TARGETS:
        raise Invalid(
            "Only the mean target, observation threshold and percentage target can be set here."
        )
    new_value = None if value is None or str(value).strip() == "" else parse_value(key, value)
    with versioning(engine, "target_change", actor.user_id) as rev:
        conn = rev.connection
        table = {"program": "program", "plo": "plo", "clo": "clo"}[scope]
        if not conn.execute(
            text(f"SELECT EXISTS (SELECT 1 FROM {table} WHERE id = :i)"),  # noqa: S608
            {"i": scope_id},
        ).scalar():
            raise Invalid(f"The {scope.upper() if scope != 'program' else scope} does not exist.")
        term = conn.execute(
            text("SELECT sequence, code FROM term WHERE id = :i"), {"i": effective_from_term_id}
        ).one_or_none()
        if term is None:
            raise Invalid("The term does not exist.")
        if term.sequence is None:
            raise Invalid("A target takes effect from a term, not a session.")
        replaced = _scoped_in_effect(conn, key, scope, scope_id, term.sequence, rev.revision_no)
        if replaced is not None and replaced.value == new_value:
            raise Invalid("Nothing would change.")
        if replaced is None and new_value is None:
            raise Invalid("There is no value to clear.")
        version_no = int(
            conn.execute(
                text(
                    "SELECT COALESCE(MAX(version_no), 0) + 1 FROM setting_value"
                    " WHERE setting_key = :k AND scope_key = :sk"
                ),
                {"k": key, "sk": f"{scope}:{scope_id}"},
            ).scalar_one()
        )
        conn.execute(
            text(
                f"INSERT INTO setting_value (setting_key, scope_type, {_SCOPE_COLUMN[scope]},"  # noqa: S608
                " version_no, effective_from_term_id, effective_from_seq, revision_no, value)"
                " VALUES (:k, :scope, :sid, :v, :t, :s, :r, :val)"
            ),
            {
                "k": key,
                "scope": scope,
                "sid": scope_id,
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
            action="target_changed",
            entity_type=scope,
            entity_id=scope_id,
            request_id=request_id,
            revision_no=rev.revision_no,
            previous=None if replaced is None else {"value": replaced.value},
            new={
                "setting_key": key,
                "value": new_value,
                "version_no": version_no,
                "effective_from_term": term.code,
            },
        )
        return rev.revision_no


# --- Performance categories (MR-44; D-081) -------------------------------------------------

# The initial set every program starts with, lowest first (MR-44).
INITIAL_CATEGORIES: tuple[tuple[str, Decimal], ...] = (
    ("Below", Decimal("0")),
    ("Approaching", Decimal("2")),
    ("Meets", Decimal("3")),
    ("Exceeds", Decimal("4")),
)


@dataclass(frozen=True)
class CategorySet:
    version_no: int | None  # None: the initial MR-44 set, never changed for the program
    effective_from_code: str | None
    categories: tuple[tuple[str, Decimal], ...]


def categories_in_effect(
    conn: Connection, program_id: int, term_id: int, revision: int | None = None
) -> CategorySet:
    """The program's category set in effect at the term. A program whose Director has not
    recorded a set from that term or earlier uses the initial MR-44 set."""
    sequence = effective_sequence(conn, term_id)
    bound_ = current_revision(conn) if revision is None else revision
    row = conn.execute(
        text(
            "SELECT s.id, s.version_no, t.code FROM category_set s"
            " JOIN term t ON t.id = s.effective_from_term_id WHERE s.program_id = :p"
            " AND s.effective_from_seq <= :seq AND s.revision_no <= :rev"
            " ORDER BY s.effective_from_seq DESC, s.version_no DESC LIMIT 1"
        ),
        {"p": program_id, "seq": sequence, "rev": bound_},
    ).one_or_none()
    if row is None:
        return CategorySet(None, None, INITIAL_CATEGORIES)
    cats = conn.execute(
        text(
            "SELECT label, lower_bound FROM performance_category WHERE category_set_id = :s"
            " ORDER BY ordinal"
        ),
        {"s": row.id},
    ).all()
    return CategorySet(
        int(row.version_no), row.code, tuple((c.label, Decimal(c.lower_bound)) for c in cats)
    )


def parse_categories(items: list[dict[str, Any]]) -> list[tuple[str, Decimal]]:
    """MR-44: contiguous intervals covering 0 – 5 exactly once. Each category has a label
    and an inclusive lower bound; the lowest starts at 0, the highest includes 5.00."""
    if not 2 <= len(items) <= 10:
        raise Invalid("A category set has between 2 and 10 categories.")
    parsed = []
    for item in items:
        label = str(item.get("label") or "").strip()
        if not label or len(label) > 40:
            raise Invalid("Each category needs a label of at most 40 characters.")
        try:
            lower = Decimal(str(item.get("lower_bound")).strip())
        except InvalidOperation as err:
            raise Invalid("Each lower bound is a number.") from err
        if not lower.is_finite() or lower.as_tuple().exponent < -4:  # type: ignore[operator]
            raise Invalid("Lower bounds have at most four decimal places.")
        if lower < 0 or lower >= 5:
            raise Invalid("Lower bounds are at least 0 and below 5.")
        parsed.append((label, lower))
    parsed.sort(key=lambda c: c[1])
    if parsed[0][1] != 0:
        raise Invalid("The lowest category starts at 0.")
    if len({b for _, b in parsed}) != len(parsed):
        raise Invalid("Each category has a different lower bound.")
    if len({label.casefold() for label, _ in parsed}) != len(parsed):
        raise Invalid("Each category has a different label.")
    return parsed


def change_categories(
    engine: Engine,
    *,
    actor: audit.Actor,
    request_id: str,
    program_id: int,
    effective_from_term_id: int,
    categories: list[dict[str, Any]],
) -> int:
    """Record a program's category set effective from a term (MR-44): audited, and never
    changing a finalized result (each result records the set it used, MR-40)."""
    parsed = parse_categories(categories)
    with versioning(engine, "category_change", actor.user_id) as rev:
        conn = rev.connection
        if not conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM program WHERE id = :p)"), {"p": program_id}
        ).scalar():
            raise Invalid("The program does not exist.")
        term = conn.execute(
            text("SELECT sequence, code FROM term WHERE id = :i"), {"i": effective_from_term_id}
        ).one_or_none()
        if term is None:
            raise Invalid("The term does not exist.")
        if term.sequence is None:
            raise Invalid("Categories take effect from a term, not a session.")
        before = categories_in_effect(conn, program_id, effective_from_term_id, rev.revision_no)
        if list(before.categories) == parsed:
            raise Invalid("Nothing would change.")
        version_no = int(
            conn.execute(
                text(
                    "SELECT COALESCE(MAX(version_no), 0) + 1 FROM category_set"
                    " WHERE program_id = :p"
                ),
                {"p": program_id},
            ).scalar_one()
        )
        set_id = conn.execute(
            text(
                "INSERT INTO category_set (program_id, version_no, effective_from_term_id,"
                " effective_from_seq, revision_no) VALUES (:p, :v, :t, :s, :r)"
            ),
            {
                "p": program_id,
                "v": version_no,
                "t": effective_from_term_id,
                "s": term.sequence,
                "r": rev.revision_no,
            },
        ).lastrowid
        for ordinal, (label, lower) in enumerate(parsed, start=1):
            conn.execute(
                text(
                    "INSERT INTO performance_category (category_set_id, ordinal, label,"
                    " lower_bound)"
                    " VALUES (:s, :o, :l, :b)"
                ),
                {"s": set_id, "o": ordinal, "l": label, "b": lower},
            )
        audit.write(
            conn,
            actor=actor,
            action="categories_changed",
            entity_type="program",
            entity_id=program_id,
            request_id=request_id,
            revision_no=rev.revision_no,
            previous={"categories": [[label, b] for label, b in before.categories]},
            new={
                "version_no": version_no,
                "effective_from_term": term.code,
                "categories": [[label, b] for label, b in parsed],
            },
        )
        return rev.revision_no
