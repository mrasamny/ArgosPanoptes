"""The anonymous evidence payload: validation, canonical form, fingerprint and the
classification of a change (architecture §8.2, §9; database design §7.1; I-5).

The payload is the only way evidence enters the system. It carries, per reporting unit,
instruments and their components with raw-score frequencies, exclusion counts by reason,
capped and floored counts, and the eligibility basis and count. It carries **no identifier,
no row and no row order** (AC-13.3): frequencies are a set, sorted here before anything
else sees them.

This module is pure: no database, no HTTP. The API validates the JSON shape (unknown
fields are refused, not ignored); `build()` applies the rules of the data.

**Fingerprint (AC-16.3; architecture §9).** SHA-256 over a canonical serialization of the
sanitized payload for one unit and one instrument: sorted keys and components, exact
decimals as strings, no insignificant whitespace. `FINGERPRINT_FIELDS` marks every payload
field as included or excluded; a test fails if a field of the API schema has no marking.
Included: every field that can affect a result, a retention decision or a disclosure.
Excluded: labels, descriptive fields, the input route and the user's choice for a change.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from argos.engine import Dataset, NonAssessable, Scale, format_fixed, normalize

SCHEMA_VERSION = 1
K_MIN = 5
"""BR-R07: units with fewer than 5 eligible students retain no evidence. Fixed (AC-15.5)."""

FILE_FORMATS = ("standard_csv", "manual")
"""The anonymous inputs of I-5 (US-14). Canvas formats arrive with their adapters (I-11)."""

LEVEL_TYPES = {
    "total": ("score", "rubric_total"),
    "item": ("question", "rubric_criterion"),
}
INSTRUMENT_TYPES = ("exam", "quiz", "assignment", "project", "rubric", "other")
EVIDENCE_TYPES = ("direct", "indirect")
EXCLUSION_REASONS = (
    "test_student",
    "withdrawn",
    "excused",
    "missing",
    "ungraded",
    "no_score",
    "non_numeric",
)
ON_CHANGE = ("replace", "new_administration")

# Every field of the payload, by path, and whether it enters the fingerprint (architecture
# §9: "the payload schema marks each field as included or excluded").
FINGERPRINT_FIELDS: dict[str, bool] = {
    "schema_version": True,
    "file_format": False,  # the input route; the same evidence by another route is a duplicate
    "eligibility": True,
    "eligibility.basis": True,
    "eligibility.count": True,
    "instruments": True,
    "instruments[].key": True,  # the instrument identity (user-confirmed key)
    "instruments[].name": False,  # descriptive label
    "instruments[].instrument_type": False,  # descriptive
    "instruments[].assessment_date": False,  # descriptive
    "instruments[].evidence_type": True,  # only direct evidence counts (AC-12.3)
    "instruments[].group_graded": True,  # disclosed with results (BR-R13)
    "instruments[].on_change": False,  # the user's choice, not evidence
    "instruments[].components": True,
    "instruments[].components[].key": True,
    "instruments[].components[].title": False,  # descriptive label
    "instruments[].components[].level": True,
    "instruments[].components[].component_type": True,
    "instruments[].components[].max_score": True,
    "instruments[].components[].min_score": True,
    "instruments[].components[].frequencies": True,
    "instruments[].components[].frequencies[].score": True,
    "instruments[].components[].frequencies[].count": True,
    "instruments[].components[].exclusions": True,
    "instruments[].components[].exclusions[].reason": True,
    "instruments[].components[].exclusions[].count": True,
    "instruments[].components[].capped_count": True,
    "instruments[].components[].floored_count": True,
}

_DECIMAL = re.compile(r"^-?\d{1,8}(\.\d{1,6})?$")
"""DECIMAL(14,6): at most 8 integer and 6 fractional digits (AC-17.5: exact decimals)."""


class PayloadError(ValueError):
    """The payload breaks a rule of the data. The message never quotes a score."""


class WithheldRequired(PayloadError):
    """The payload carries distributions for a unit with no declaration or fewer than 5
    eligible students (AC-13.11, BR-R07). Nothing is kept; the browser sends a withheld
    notice instead."""


def parse_decimal(text: str, label: str) -> Decimal:
    value = text.strip() if isinstance(text, str) else ""
    if not _DECIMAL.match(value):
        raise PayloadError(
            f"{label} must be a number with at most 8 digits before and 6 after the point."
        )
    return Decimal(value)


def canonical_decimal(value: Decimal) -> str:
    """One string per value: 7.50 and 7.5 are the same score."""
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "0") else text


def same_key(value: str) -> str:
    """Keys compare trimmed and case-insensitively, as the database collation does."""
    return " ".join(value.split()).casefold()


@dataclass(frozen=True)
class Component:
    key: str
    title: str
    level: str
    component_type: str
    max_score: Decimal
    min_score: Decimal
    frequencies: tuple[tuple[Decimal, int], ...]
    """(raw score, count), sorted by score, each score once; raw scores stay uncapped."""
    exclusions: tuple[tuple[str, int], ...]
    """(reason, count), sorted by reason (BR-R02)."""
    capped_count: int
    floored_count: int

    @property
    def n(self) -> int:
        """Valid observations: the component's N."""
        return sum(count for _, count in self.frequencies)

    def scores(self) -> dict[str, Any]:
        """The fields of the "scores" group (architecture §9)."""
        return {
            "frequencies": [[canonical_decimal(s), c] for s, c in self.frequencies],
            "exclusions": [[r, c] for r, c in self.exclusions],
            "capped": self.capped_count,
            "floored": self.floored_count,
        }

    def definition(self) -> dict[str, Any]:
        """The fields of the "definition" group."""
        return {
            "level": self.level,
            "type": self.component_type,
            "max": canonical_decimal(self.max_score),
            "min": canonical_decimal(self.min_score),
        }


@dataclass(frozen=True)
class Instrument:
    key: str
    name: str
    instrument_type: str
    assessment_date: date | None
    evidence_type: str
    group_graded: bool
    components: tuple[Component, ...]
    """Sorted by key."""
    on_change: str | None = None

    def component(self, key: str) -> Component | None:
        return next((c for c in self.components if same_key(c.key) == same_key(key)), None)


@dataclass(frozen=True)
class Payload:
    schema_version: int
    file_format: str
    eligibility_basis: str
    eligible_count: int | None
    instruments: tuple[Instrument, ...]

    @property
    def largest_n(self) -> tuple[int, str]:
        """The largest component N and that component's title."""
        best = (0, "")
        for instrument in self.instruments:
            for c in instrument.components:
                if c.n > best[0]:
                    best = (c.n, c.title)
        return best


def _merge(pairs: Iterable[tuple[Any, int]]) -> dict[Any, int]:
    merged: dict[Any, int] = {}
    for key, count in pairs:
        merged[key] = merged.get(key, 0) + count
    return merged


def _component(raw: Mapping[str, Any], where: str) -> Component:
    key = " ".join(str(raw["key"]).split())
    title = " ".join(str(raw.get("title") or key).split())
    if not key:
        raise PayloadError(f"{where}: a component needs a key.")
    level, ctype = raw["level"], raw["component_type"]
    if ctype not in LEVEL_TYPES[level]:
        raise PayloadError(f"{where} ({title}): a {level}-level component cannot be a {ctype}.")
    maximum = parse_decimal(raw["max_score"], f"{where} ({title}): the maximum")
    minimum = parse_decimal(raw.get("min_score") or "0", f"{where} ({title}): the minimum")
    try:
        scale = Scale.of(maximum, minimum)
    except NonAssessable as err:
        # AC-17.3: a component with a maximum of 0 or no maximum is not assessable.
        raise PayloadError(f"{where} ({title}) is not assessable: {err}.") from err
    frequencies = _merge(
        (parse_decimal(f["score"], f"{where} ({title}): a score"), int(f["count"]))
        for f in raw.get("frequencies", ())
    )
    exclusions = _merge((e["reason"], int(e["count"])) for e in raw.get("exclusions", ()))
    if any(c < 1 for c in [*frequencies.values(), *exclusions.values()]):
        raise PayloadError(f"{where} ({title}): every count must be at least 1.")
    ordered = tuple(sorted(frequencies.items()))
    # BR-R01: raw values are stored uncapped; the caps and floors applied are counted. The
    # counts sent must agree with the scores sent.
    capped = sum(c for s, c in ordered if normalize(s, scale).capped)
    floored = sum(c for s, c in ordered if normalize(s, scale).floored)
    if (raw["capped_count"], raw["floored_count"]) != (capped, floored):
        raise PayloadError(
            f"{where} ({title}): the capped and floored counts do not match the scores."
        )
    return Component(
        key=key,
        title=title,
        level=level,
        component_type=ctype,
        max_score=maximum,
        min_score=minimum,
        frequencies=ordered,
        exclusions=tuple(sorted(exclusions.items())),
        capped_count=capped,
        floored_count=floored,
    )


def _instrument(raw: Mapping[str, Any], index: int) -> Instrument:
    key = " ".join(str(raw["key"]).split())
    name = " ".join(str(raw.get("name") or key).split())
    where = f"Instrument {index + 1} ({name})"
    if not key:
        raise PayloadError(f"Instrument {index + 1}: an instrument needs a key.")
    components = [_component(c, where) for c in raw["components"]]
    seen: set[str] = set()
    for c in components:
        if same_key(c.key) in seen:
            raise PayloadError(f"{where}: the component {c.title} appears twice.")
        seen.add(same_key(c.key))
    return Instrument(
        key=key,
        name=name,
        instrument_type=raw["instrument_type"],
        assessment_date=raw.get("assessment_date"),
        evidence_type=raw["evidence_type"],
        group_graded=bool(raw["group_graded"]),
        components=tuple(sorted(components, key=lambda c: same_key(c.key))),
        on_change=raw.get("on_change"),
    )


def build(data: Mapping[str, Any]) -> Payload:
    """Apply the rules of the data to a payload whose shape the API has validated.

    Raises `PayloadError` for an inconsistent payload, and `WithheldRequired` when the
    unit's declared count is missing or below 5 (checked after the largest-N rule, so a
    declaration of 3 with 4 scores is refused as inconsistent, AC-14.3)."""
    if data["schema_version"] != SCHEMA_VERSION:
        raise PayloadError(f"This payload schema version is not supported ({SCHEMA_VERSION}).")
    instruments = [_instrument(raw, i) for i, raw in enumerate(data["instruments"])]
    seen: set[str] = set()
    for instrument in instruments:
        if same_key(instrument.key) in seen:
            raise PayloadError(f"The instrument {instrument.name} appears twice.")
        seen.add(same_key(instrument.key))
    eligibility = data["eligibility"]
    payload = Payload(
        schema_version=data["schema_version"],
        file_format=data["file_format"],
        eligibility_basis=eligibility["basis"],
        eligible_count=eligibility.get("count"),
        instruments=tuple(sorted(instruments, key=lambda i: same_key(i.key))),
    )
    check_declaration(payload.eligible_count, *payload.largest_n)
    return payload


def check_declaration(count: int | None, largest_n: int, title: str) -> None:
    """AC-14.3, AC-14.4, AC-14.7: a declared count below the largest component N is
    inconsistent; no declaration, or fewer than 5, means the evidence is withheld."""
    if count is not None and count < largest_n:
        raise PayloadError(
            f"The number of eligible students cannot be lower than the {largest_n} scores"
            f" entered for {title}."
        )
    if count is None or count < K_MIN:
        raise WithheldRequired(
            "Evidence for fewer than 5 eligible students, or without a declared count, is not"
            " kept. Record it as withheld instead."
        )


def canonical(payload: Payload, instrument: Instrument) -> dict[str, Any]:
    """The included fields for one unit and one instrument, in canonical form."""
    return {
        "schema_version": payload.schema_version,
        "eligibility": {"basis": payload.eligibility_basis, "count": payload.eligible_count},
        "instrument": {
            "key": same_key(instrument.key),
            "evidence_type": instrument.evidence_type,
            "group_graded": instrument.group_graded,
            "components": [
                {"key": same_key(c.key), **c.definition(), **c.scores()}
                for c in instrument.components
            ],
        },
    }


def fingerprint(payload: Payload, instrument: Instrument) -> bytes:
    """SHA-256 of the canonical form (AC-16.3: computed from sanitized data only)."""
    serialized = json.dumps(
        canonical(payload, instrument), sort_keys=True, separators=(",", ":"), ensure_ascii=True
    )
    return hashlib.sha256(serialized.encode("ascii")).digest()


# --- Classification of a change (architecture §9; AC-16.1, AC-16.2) -------------------------


@dataclass(frozen=True)
class StoredComponent:
    """A current component and its current version at the instrument's latest
    administration (None when it has no evidence there)."""

    key: str
    title: str
    level: str
    component_type: str
    definition: dict[str, Any] | None
    scores: dict[str, Any] | None


@dataclass(frozen=True)
class StoredInstrument:
    evidence_type: str
    group_graded: bool
    components: tuple[StoredComponent, ...]
    latest_fingerprint: bytes | None
    latest_eligibility: tuple[str, int] | None
    """The basis and count of the declaration the latest submission used."""


@dataclass(frozen=True)
class Change:
    """What an incoming instrument changes, compared with what is saved."""

    classification: str
    """'new', 'duplicate', 'new_administration', 'score_revision', 'definition_revision',
    'eligibility_correction' or 'combined' (database design §5.6)."""
    groups: tuple[str, ...] = ()
    """The groups that differ: 'scores', 'definition', 'eligibility'."""
    added: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    reclassified: tuple[str, ...] = ()
    """Components whose level or type changed: replaced by a new component (DB-11)."""
    rescaled: tuple[str, ...] = ()
    """Components whose maximum or minimum changed."""
    rescored: tuple[str, ...] = ()
    """Components whose scores, exclusions, caps or floors changed."""
    instrument_changed: bool = False
    """Evidence type or the group-graded flag changed: a new instrument version."""

    @property
    def is_change(self) -> bool:
        return self.classification not in ("new", "duplicate")


def classify(payload: Payload, instrument: Instrument, stored: StoredInstrument | None) -> Change:
    if stored is None:
        return Change("new")
    if stored.latest_fingerprint == fingerprint(payload, instrument):
        if instrument.on_change == "new_administration":
            # The user declared that the assessment was given again, and the scores happen
            # to match: a separate administration, not a duplicate (AC-16.2; owner
            # decision on review finding I5-002).
            return Change("new_administration")
        return Change("duplicate")  # AC-16.1: nothing is added
    saved = {same_key(c.key): c for c in stored.components}
    incoming = {same_key(c.key): c for c in instrument.components}
    added = tuple(incoming[k].title for k in sorted(incoming.keys() - saved.keys()))
    removed = tuple(saved[k].title for k in sorted(saved.keys() - incoming.keys()))
    reclassified, rescaled, rescored = [], [], []
    for k in sorted(incoming.keys() & saved.keys()):
        new, old = incoming[k], saved[k]
        if (new.level, new.component_type) != (old.level, old.component_type):
            reclassified.append(new.title)
            continue
        if old.definition is None or old.definition != new.definition():
            rescaled.append(new.title)
        if old.scores is None or old.scores != new.scores():
            rescored.append(new.title)
    instrument_changed = (instrument.evidence_type, instrument.group_graded) != (
        stored.evidence_type,
        stored.group_graded,
    )
    groups = []
    if rescored:
        groups.append("scores")
    if added or removed or reclassified or rescaled or instrument_changed:
        groups.append("definition")
    eligibility = (payload.eligibility_basis, payload.eligible_count)
    if stored.latest_eligibility != eligibility:
        groups.append("eligibility")
    groups = sorted(set(groups))
    if len(groups) > 1:
        classification = "combined"
    elif groups == ["definition"]:
        classification = "definition_revision"
    elif groups == ["eligibility"]:
        classification = "eligibility_correction"
    else:
        classification = "score_revision"
    return Change(
        classification=classification,
        groups=tuple(groups),
        added=added,
        removed=removed,
        reclassified=tuple(reclassified),
        rescaled=tuple(rescaled),
        rescored=tuple(rescored),
        instrument_changed=instrument_changed,
    )


@dataclass(frozen=True)
class Preview:
    """The normalized view of one component, for the preview (AC-13.4): N, exclusions by
    reason, caps and floors, and the normalized distribution. Nothing is stored."""

    key: str
    title: str
    n: int
    exclusions: tuple[tuple[str, int], ...]
    capped_count: int
    floored_count: int
    distribution: tuple[tuple[str, int], ...] = field(default_factory=tuple)
    """(normalized value rounded half-up to 2 places, count)."""


def preview_component(component: Component) -> Preview:
    dataset = Dataset.of(
        component.key,
        component.max_score,
        component.frequencies,
        minimum=component.min_score,
    )
    shown: dict[str, int] = {}
    for value, count in dataset.distribution.items:
        label = format_fixed(value)
        shown[label] = shown.get(label, 0) + count
    return Preview(
        key=component.key,
        title=component.title,
        n=component.n,
        exclusions=component.exclusions,
        capped_count=component.capped_count,
        floored_count=component.floored_count,
        distribution=tuple(sorted(shown.items(), key=lambda kv: Decimal(kv[0]))),
    )


def names(instruments: Sequence[str]) -> list[str]:
    """Instrument names for a withheld record: trimmed, unique, in the order given."""
    out: list[str] = []
    for raw in instruments:
        name = " ".join(raw.split())
        if name and name not in out:
            out.append(name)
    return out
