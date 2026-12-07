"""Instruments, components, evidence datasets and versions, eligibility declarations and
withheld records (US-12 – US-17; database design §5.6, §7.1; architecture §8.2, §9; I-5).

- **Only anonymous payloads enter** (`payload.py`): no file, no identifier, no row order.
- **Small units (BR-R07).** A unit with no declaration, or fewer than 5 eligible students,
  keeps no evidence. The browser sends a withheld notice naming the instruments, and only a
  withheld record is written (AC-15.1). A payload carrying distributions for such a unit is
  refused before anything is written (AC-13.11).
- **Identity (architecture §9).** (unit, instrument key, component key, administration).
  An instrument of the anonymous inputs is identified by its user-confirmed key.
- **Reimport (AC-16.1, AC-16.2).** An identical fingerprint adds nothing. A changed
  instrument is classified by field group and, on the user's explicit choice, either
  replaces the saved evidence with new versions or adds a separate administration.
- **Append-only.** Evidence versions, frequencies, exclusions, datasets, submissions and
  declarations are never updated (triggers, DB-11; AC-16.4). Every write runs under the
  revision clock (ADR-013) and is audited with identifiers only: no score, count,
  distribution, fingerprint or eligible count reaches the audit log (DB-07).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import Connection, Engine, bindparam, text

from argos.audit import service as audit
from argos.db.revision import versioning
from argos.engine import METHODOLOGY_VERSION, Dataset, format_fixed
from argos.errors import Conflict, Invalid, NotFound
from argos.evidence import payload as pl

WRITABLE = ("not_started", "in_progress", "returned")
"""Evidence can be added while the assessment is a draft (UI design §6.2): not after it is
submitted or finalized (AC-16.4), and not while it is marked not required."""


@dataclass(frozen=True)
class Context:
    actor: audit.Actor
    request_id: str


# --- The unit -------------------------------------------------------------------------------

_UNIT_SELECT = (
    "SELECT ru.id, ru.unit_kind, ru.section_id, ru.section_group_id, ru.course_id,"
    " ru.term_id, t.code AS term_code, t.name AS term_name, co.subject,"
    " co.number AS course_number, co.title AS course_title,"
    " co.responsible_program_id IS NULL AS pending_assignment,"
    " s.section_number, g.label AS group_label, ua.status"
    " FROM reporting_unit ru JOIN course co ON co.id = ru.course_id"
    " JOIN term t ON t.id = ru.term_id"
    " LEFT JOIN section s ON s.id = ru.section_id"
    " LEFT JOIN section_group g ON g.id = ru.section_group_id"
    " JOIN unit_assessment ua ON ua.reporting_unit_id = ru.id AND ua.cycle_no = ("
    "  SELECT MAX(x.cycle_no) FROM unit_assessment x WHERE x.reporting_unit_id = ru.id)"
)


def _label(row: Any) -> str:
    course = f"{row.subject} {row.course_number}"
    if row.unit_kind == "section":
        return f"{course}-{row.section_number}"
    return f"{course} {row.group_label}"


def _unit_item(conn: Connection, row: Any) -> dict[str, Any]:
    if row.unit_kind == "section":
        where, value = "si.section_id = :v", row.section_id
    else:
        where, value = "s.section_group_id = :v", row.section_group_id
    instructors = [
        {"id": int(r.id), "display_name": r.display_name, "username": r.username}
        for r in conn.execute(
            text(
                "SELECT DISTINCT u.id, u.display_name, u.username FROM section_instructor si"  # noqa: S608
                " JOIN section s ON s.id = si.section_id"
                " JOIN user_account u ON u.id = si.user_id WHERE "
                + where
                + " ORDER BY u.display_name"
            ),
            {"v": value},
        ).all()
    ]
    return {
        "id": int(row.id),
        "unit_kind": row.unit_kind,
        "label": _label(row),
        "course_id": int(row.course_id),
        "subject": row.subject,
        "course_number": row.course_number,
        "course_title": row.course_title,
        "pending_assignment": bool(row.pending_assignment),
        "term_id": int(row.term_id),
        "term_code": row.term_code,
        "term_name": row.term_name,
        "section_id": row.section_id,
        "section_group_id": row.section_group_id,
        "status": row.status,
        "instructors": instructors,
    }


def get_unit(conn: Connection, unit_id: int) -> dict[str, Any]:
    row = conn.execute(text(_UNIT_SELECT + " WHERE ru.id = :u"), {"u": unit_id}).one_or_none()
    if row is None:
        raise NotFound("The section does not exist.")
    return _unit_item(conn, row)


def my_units(conn: Connection, user_id: int) -> list[dict[str, Any]]:
    """The units the user teaches: their sections, and the groups those sections are in
    (a group's instructors are its sections' instructors), and units whose assessment was
    reassigned to them (AC-27.6), newest term first."""
    rows = conn.execute(
        text(
            _UNIT_SELECT + " WHERE ru.section_id IN (SELECT section_id FROM section_instructor"  # noqa: S608
            " WHERE user_id = :u) OR ru.section_group_id IN (SELECT s2.section_group_id"
            " FROM section s2 JOIN section_instructor si2 ON si2.section_id = s2.id"
            " WHERE si2.user_id = :u AND s2.section_group_id IS NOT NULL)"
            " OR ua.responsible_instructor_id = :u"
            " ORDER BY t.start_date DESC, co.subject, co.number, ru.unit_kind DESC,"
            " s.section_number, g.label"
        ),
        {"u": user_id},
    ).all()
    counts = _instrument_counts(conn, [int(r.id) for r in rows])
    return [{**_unit_item(conn, r), "instruments": counts.get(int(r.id), 0)} for r in rows]


def _instrument_counts(conn: Connection, unit_ids: list[int]) -> dict[int, int]:
    if not unit_ids:
        return {}
    return {
        int(r.reporting_unit_id): int(r.n)
        for r in conn.execute(
            text(
                "SELECT reporting_unit_id, COUNT(DISTINCT instrument_id) AS n"
                " FROM evidence_dataset WHERE reporting_unit_id IN :ids"
                " GROUP BY reporting_unit_id"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": unit_ids},
        ).all()
    }


def unit_status(conn: Connection, unit_id: int, *, lock: bool = False) -> Any:
    row = conn.execute(
        text(
            "SELECT id, status FROM unit_assessment WHERE reporting_unit_id = :u"  # noqa: S608
            " ORDER BY cycle_no DESC LIMIT 1" + (" FOR UPDATE" if lock else "")
        ),
        {"u": unit_id},
    ).one_or_none()
    if row is None:
        raise NotFound("The section does not exist.")
    return row


def require_writable(row: Any) -> None:
    if row.status == "not_required":
        raise Conflict(
            "This section's assessment is marked not required. A Director can make it"
            " required again before evidence is added."
        )
    if row.status == "finalized":
        raise Conflict(
            "This assessment is finalized, so its evidence cannot change. A Director of the"
            " responsible program or an Administrator can reopen it (AC-16.4)."
        )
    if row.status not in WRITABLE:
        raise Conflict(
            "This assessment has been submitted, so its evidence cannot change. Your Director"
            " can return it to you for changes."
        )


# --- Saved evidence (read) ------------------------------------------------------------------

_CURRENT_VERSION = (
    "ev.version_no = (SELECT MAX(x.version_no) FROM evidence_version x"
    " WHERE x.dataset_id = ev.dataset_id)"
)


def _frequencies(conn: Connection, version_ids: list[int]) -> dict[int, list[tuple[Decimal, int]]]:
    out: dict[int, list[tuple[Decimal, int]]] = {}
    if version_ids:
        for r in conn.execute(
            text(
                "SELECT evidence_version_id, raw_score, obs_count FROM score_frequency"
                " WHERE evidence_version_id IN :ids ORDER BY raw_score"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": version_ids},
        ).all():
            out.setdefault(int(r.evidence_version_id), []).append(
                (Decimal(r.raw_score), int(r.obs_count))
            )
    return out


def _exclusions(conn: Connection, version_ids: list[int]) -> dict[int, list[tuple[str, int]]]:
    out: dict[int, list[tuple[str, int]]] = {}
    if version_ids:
        for r in conn.execute(
            text(
                "SELECT evidence_version_id, reason, obs_count FROM exclusion_count"
                " WHERE evidence_version_id IN :ids ORDER BY reason"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": version_ids},
        ).all():
            out.setdefault(int(r.evidence_version_id), []).append((r.reason, int(r.obs_count)))
    return out


def _distribution(
    maximum: Decimal, minimum: Decimal, frequencies: Sequence[tuple[Decimal, int]]
) -> list[dict[str, Any]]:
    """Normalized values, rounded half-up for display (BR-R10), with their counts."""
    if not frequencies:
        return []
    dataset = Dataset.of("view", maximum, frequencies, minimum=minimum)
    shown: dict[str, int] = {}
    for value, count in dataset.distribution.items:
        label = format_fixed(value)
        shown[label] = shown.get(label, 0) + count
    ordered = sorted(shown.items(), key=lambda kv: Decimal(kv[0]))
    return [{"value": v, "count": c} for v, c in ordered]


def unit_evidence(conn: Connection, unit_id: int) -> dict[str, Any]:
    """The unit's saved evidence: instruments at their current version, current components,
    and each dataset's current version, with the latest declaration and withheld records.
    Full-detail viewers only (BR-R09)."""
    instruments = conn.execute(
        text(
            "SELECT i.id, i.source, i.external_id, i.user_key, iv.version_no, iv.evidence_type,"
            " iv.selection_mode, iv.group_graded, iv.name, iv.instrument_type,"
            " iv.assessment_date, iv.max_score FROM instrument i"
            " JOIN instrument_version iv ON iv.instrument_id = i.id AND iv.version_no = ("
            "  SELECT MAX(x.version_no) FROM instrument_version x WHERE x.instrument_id = i.id)"
            " WHERE i.reporting_unit_id = :u ORDER BY iv.name, i.id"
        ),
        {"u": unit_id},
    ).all()
    components = conn.execute(
        text(
            "SELECT id, instrument_id, component_key, level, component_type, title"
            " FROM component WHERE reporting_unit_id = :u AND retired_at IS NULL"
            " ORDER BY component_key"
        ),
        {"u": unit_id},
    ).all()
    versions = conn.execute(
        text(
            "SELECT ev.id, ev.dataset_id, d.component_id, d.administration_no, ev.version_no,"  # noqa: S608
            " ev.max_score, ev.min_score, ev.n_valid, ev.capped_count, ev.floored_count,"
            " ev.rules_version, ev.created_at, sub.file_format, sub.classification"
            " FROM evidence_version ev JOIN evidence_dataset d ON d.id = ev.dataset_id"
            " JOIN evidence_submission sub ON sub.id = ev.submission_id"
            " WHERE ev.reporting_unit_id = :u AND "
            + _CURRENT_VERSION
            + " ORDER BY d.administration_no"
        ),
        {"u": unit_id},
    ).all()
    ids = [int(v.id) for v in versions]
    freqs, excls = _frequencies(conn, ids), _exclusions(conn, ids)
    by_component: dict[int, list[dict[str, Any]]] = {}
    for v in versions:
        f = freqs.get(int(v.id), [])
        by_component.setdefault(int(v.component_id), []).append(
            {
                "dataset_id": int(v.dataset_id),
                "administration_no": int(v.administration_no),
                "version_no": int(v.version_no),
                "max_score": pl.canonical_decimal(Decimal(v.max_score)),
                "min_score": pl.canonical_decimal(Decimal(v.min_score)),
                "n": int(v.n_valid),
                "capped_count": int(v.capped_count),
                "floored_count": int(v.floored_count),
                "exclusions": [{"reason": r, "count": c} for r, c in excls.get(int(v.id), [])],
                "frequencies": [{"score": pl.canonical_decimal(s), "count": c} for s, c in f],
                "distribution": _distribution(Decimal(v.max_score), Decimal(v.min_score), f),
                "rules_version": v.rules_version,
                "saved_at": v.created_at,
                "file_format": v.file_format,
                "classification": v.classification,
            }
        )
    comps_by_instrument: dict[int, list[dict[str, Any]]] = {}
    for c in components:
        comps_by_instrument.setdefault(int(c.instrument_id), []).append(
            {
                "id": int(c.id),
                "key": c.component_key,
                "title": c.title,
                "level": c.level,
                "component_type": c.component_type,
                "datasets": by_component.get(int(c.id), []),
            }
        )
    declaration = conn.execute(
        text(
            "SELECT d.version_no, d.basis, d.eligible_count, d.declared_at, u.display_name"
            " FROM eligibility_declaration d JOIN user_account u ON u.id = d.declared_by"
            " WHERE d.reporting_unit_id = :u ORDER BY d.version_no DESC LIMIT 1"
        ),
        {"u": unit_id},
    ).one_or_none()
    withheld = conn.execute(
        text(
            "SELECT w.id, w.reason, w.instrument_names, w.recorded_at, u.display_name"
            " FROM withheld_record w JOIN user_account u ON u.id = w.recorded_by"
            " WHERE w.reporting_unit_id = :u ORDER BY w.recorded_at DESC, w.id DESC"
        ),
        {"u": unit_id},
    ).all()
    return {
        "instruments": [
            {
                "id": int(i.id),
                "key": i.user_key or i.external_id,
                "source": i.source,
                "version_no": int(i.version_no),
                "name": i.name,
                "instrument_type": i.instrument_type,
                "assessment_date": i.assessment_date,
                "evidence_type": i.evidence_type,
                "selection_mode": i.selection_mode,
                "group_graded": bool(i.group_graded),
                "max_score": None
                if i.max_score is None
                else pl.canonical_decimal(Decimal(i.max_score)),
                "components": comps_by_instrument.get(int(i.id), []),
            }
            for i in instruments
        ],
        "declaration": None
        if declaration is None
        else {
            "version_no": int(declaration.version_no),
            "basis": declaration.basis,
            "eligible_count": int(declaration.eligible_count),
            "declared_at": declaration.declared_at,
            "declared_by": declaration.display_name,
        },
        "withheld": [
            {
                "id": int(w.id),
                "reason": w.reason,
                "instrument_names": json.loads(w.instrument_names),
                "recorded_at": w.recorded_at,
                "recorded_by": w.display_name,
            }
            for w in withheld
        ],
    }


def dataset_versions(conn: Connection, unit_id: int, dataset_id: int) -> list[dict[str, Any]]:
    """Every version of one dataset, newest first: what replaced what, and when."""
    rows = conn.execute(
        text(
            "SELECT ev.version_no, ev.n_valid, ev.max_score, ev.min_score, ev.rules_version,"
            " ev.created_at, sub.file_format, sub.classification, u.display_name"
            " FROM evidence_version ev JOIN evidence_submission sub ON sub.id = ev.submission_id"
            " JOIN user_account u ON u.id = sub.submitted_by"
            " WHERE ev.dataset_id = :d AND ev.reporting_unit_id = :u ORDER BY ev.version_no DESC"
        ),
        {"d": dataset_id, "u": unit_id},
    ).all()
    if not rows:
        raise NotFound("The dataset does not exist.")
    return [
        {
            "version_no": int(r.version_no),
            "n": int(r.n_valid),
            "max_score": pl.canonical_decimal(Decimal(r.max_score)),
            "min_score": pl.canonical_decimal(Decimal(r.min_score)),
            "rules_version": r.rules_version,
            "saved_at": r.created_at,
            "file_format": r.file_format,
            "classification": r.classification,
            "saved_by": r.display_name,
        }
        for r in rows
    ]


# --- The state an incoming instrument is compared with --------------------------------------


def _find_instrument(conn: Connection, unit_id: int, key: str) -> int | None:
    found = conn.execute(
        text(
            "SELECT id FROM instrument WHERE reporting_unit_id = :u"
            " AND identity_key = CONCAT('user:', :k)"
        ),
        {"u": unit_id, "k": key},
    ).scalar_one_or_none()
    return None if found is None else int(found)


def _latest_administration(conn: Connection, instrument_id: int) -> int:
    value = conn.execute(
        text("SELECT MAX(administration_no) FROM evidence_dataset WHERE instrument_id = :i"),
        {"i": instrument_id},
    ).scalar_one_or_none()
    return int(value or 1)


def _stored(conn: Connection, instrument_id: int) -> pl.StoredInstrument:
    head = conn.execute(
        text(
            "SELECT evidence_type, group_graded FROM instrument_version WHERE instrument_id = :i"
            " ORDER BY version_no DESC LIMIT 1"
        ),
        {"i": instrument_id},
    ).one()
    administration = _latest_administration(conn, instrument_id)
    rows = conn.execute(
        text(
            "SELECT c.component_key, c.title, c.level, c.component_type, ev.id AS version_id,"  # noqa: S608
            " ev.max_score, ev.min_score, ev.capped_count, ev.floored_count"
            " FROM component c LEFT JOIN evidence_dataset d ON d.component_id = c.id"
            "  AND d.administration_no = :a"
            " LEFT JOIN evidence_version ev ON ev.dataset_id = d.id AND "
            + _CURRENT_VERSION
            + " WHERE c.instrument_id = :i AND c.retired_at IS NULL"
        ),
        {"i": instrument_id, "a": administration},
    ).all()
    ids = [int(r.version_id) for r in rows if r.version_id is not None]
    freqs, excls = _frequencies(conn, ids), _exclusions(conn, ids)
    components = []
    for r in rows:
        if r.version_id is None:
            definition = scores = None
        else:
            definition = {
                "level": r.level,
                "type": r.component_type,
                "max": pl.canonical_decimal(Decimal(r.max_score)),
                "min": pl.canonical_decimal(Decimal(r.min_score)),
            }
            scores = {
                "frequencies": [
                    [pl.canonical_decimal(s), c] for s, c in freqs.get(int(r.version_id), [])
                ],
                "exclusions": [[x, c] for x, c in excls.get(int(r.version_id), [])],
                "capped": int(r.capped_count),
                "floored": int(r.floored_count),
            }
        components.append(
            pl.StoredComponent(
                key=r.component_key,
                title=r.title,
                level=r.level,
                component_type=r.component_type,
                definition=definition,
                scores=scores,
            )
        )
    latest = conn.execute(
        text(
            "SELECT s.fingerprint, d.basis, d.eligible_count FROM evidence_submission s"
            " JOIN eligibility_declaration d ON d.id = s.eligibility_declaration_id"
            " WHERE s.instrument_id = :i ORDER BY s.id DESC LIMIT 1"
        ),
        {"i": instrument_id},
    ).one_or_none()
    return pl.StoredInstrument(
        evidence_type=head.evidence_type,
        group_graded=bool(head.group_graded),
        components=tuple(components),
        latest_fingerprint=None if latest is None else bytes(latest.fingerprint),
        latest_eligibility=None if latest is None else (latest.basis, int(latest.eligible_count)),
    )


def _check_unit_count(conn: Connection, unit_id: int, payload: pl.Payload) -> None:
    """The declaration is the unit's: it may not be lower than the N of any dataset that
    stays current after the write (AC-14.4). Only the latest administration of an
    instrument in the payload is superseded by it, and only when the payload does not add
    a separate administration; every other current dataset, including earlier
    administrations of the same instrument, is checked (review finding I5-001). A preview
    sent before the user chooses is checked as a replacement; the save checks the choice."""
    if payload.eligible_count is None:
        return
    superseded = {
        pl.same_key(i.key) for i in payload.instruments if i.on_change != "new_administration"
    }
    rows = conn.execute(
        text(
            "SELECT ev.n_valid, c.title, i.user_key, i.external_id, d.administration_no,"  # noqa: S608
            " (SELECT MAX(x.administration_no) FROM evidence_dataset x"
            "  WHERE x.instrument_id = i.id) AS latest_administration"
            " FROM evidence_version ev"
            " JOIN evidence_dataset d ON d.id = ev.dataset_id"
            " JOIN component c ON c.id = d.component_id AND c.retired_at IS NULL"
            " JOIN instrument i ON i.id = ev.instrument_id"
            " WHERE ev.reporting_unit_id = :u AND " + _CURRENT_VERSION + " ORDER BY ev.n_valid DESC"
        ),
        {"u": unit_id},
    ).all()
    for r in rows:
        if (
            pl.same_key(r.user_key or r.external_id or "") in superseded
            and r.administration_no == r.latest_administration
        ):
            continue
        if payload.eligible_count < int(r.n_valid):
            administration = (
                f" (administration {int(r.administration_no)})"
                if int(r.latest_administration) > 1
                else ""
            )
            raise Invalid(
                "The number of eligible students cannot be lower than the"
                f" {int(r.n_valid)} scores already saved for {r.title}{administration}."
            )
        return


# --- Preview --------------------------------------------------------------------------------


def _change_item(instrument: pl.Instrument, change: pl.Change) -> dict[str, Any]:
    return {
        "key": instrument.key,
        "name": instrument.name,
        "classification": change.classification,
        "groups": list(change.groups),
        "added": list(change.added),
        "removed": list(change.removed),
        "reclassified": list(change.reclassified),
        "rescaled": list(change.rescaled),
        "rescored": list(change.rescored),
        "instrument_changed": change.instrument_changed,
        "needs_choice": change.is_change,
    }


def preview(conn: Connection, unit_id: int, payload: pl.Payload) -> dict[str, Any]:
    """What the payload would save, without saving anything (AC-13.4, AC-14.7): per
    component N, exclusions by reason, caps and floors and the normalized distribution;
    per instrument, whether it is new, a duplicate or a change, and what changed."""
    require_writable(unit_status(conn, unit_id))
    _check_unit_count(conn, unit_id, payload)
    out = []
    for instrument in payload.instruments:
        found = _find_instrument(conn, unit_id, instrument.key)
        change = pl.classify(payload, instrument, None if found is None else _stored(conn, found))
        components = [pl.preview_component(c) for c in instrument.components]
        out.append(
            {
                **_change_item(instrument, change),
                "components": [
                    {
                        "key": p.key,
                        "title": p.title,
                        "n": p.n,
                        "exclusions": [{"reason": r, "count": c} for r, c in p.exclusions],
                        "capped_count": p.capped_count,
                        "floored_count": p.floored_count,
                        "distribution": [{"value": v, "count": c} for v, c in p.distribution],
                    }
                    for p in components
                ],
            }
        )
    return {"eligible_count": payload.eligible_count, "instruments": out}


# --- Commit ---------------------------------------------------------------------------------


def _declaration(
    conn: Connection, ctx: Context, unit_id: int, payload: pl.Payload, revision_no: int
) -> int:
    """The unit's declaration for this submission: the latest, or a new version when the
    basis or count differs (AC-14.2: audited with the user and time; the count itself is
    never written to the audit log, DB-07)."""
    latest = conn.execute(
        text(
            "SELECT id, version_no, basis, eligible_count FROM eligibility_declaration"
            " WHERE reporting_unit_id = :u ORDER BY version_no DESC LIMIT 1"
        ),
        {"u": unit_id},
    ).one_or_none()
    wanted = (payload.eligibility_basis, payload.eligible_count)
    if latest is not None and (latest.basis, int(latest.eligible_count)) == wanted:
        return int(latest.id)
    version_no = 1 if latest is None else int(latest.version_no) + 1
    declaration_id = int(
        conn.execute(
            text(
                "INSERT INTO eligibility_declaration (reporting_unit_id, version_no, revision_no,"
                " basis, eligible_count, declared_by, declared_at)"
                " VALUES (:u, :v, :r, :b, :n, :by, UTC_TIMESTAMP(6))"
            ),
            {
                "u": unit_id,
                "v": version_no,
                "r": revision_no,
                "b": payload.eligibility_basis,
                "n": payload.eligible_count,
                "by": ctx.actor.user_id,
            },
        ).lastrowid
    )
    audit.write(
        conn,
        actor=ctx.actor,
        action="eligibility_declared",
        entity_type="eligibility_declaration",
        entity_id=declaration_id,
        request_id=ctx.request_id,
        reporting_unit_id=unit_id,
        revision_no=revision_no,
        new={"version_no": version_no, "basis": payload.eligibility_basis},
    )
    return declaration_id


def _selection_mode(instrument: pl.Instrument) -> str:
    """Total mode is the default for a new instrument (UI design §6.1); an instrument with
    only item-level components starts in items mode. The mode is changed in Step 2 (I-6)."""
    return "total" if any(c.level == "total" for c in instrument.components) else "items"


def _descriptive_max(instrument: pl.Instrument) -> Decimal | None:
    """AC-12.5: the instrument's maximum score, when it has exactly one total component."""
    totals = [c for c in instrument.components if c.level == "total"]
    return totals[0].max_score if len(totals) == 1 else None


def _insert_instrument_version(
    conn: Connection,
    instrument_id: int,
    version_no: int,
    revision_no: int,
    instrument: pl.Instrument,
    mode: str,
) -> None:
    conn.execute(
        text(
            "INSERT INTO instrument_version (instrument_id, version_no, revision_no,"
            " evidence_type, selection_mode, group_graded, name, instrument_type,"
            " assessment_date, max_score) VALUES (:i, :v, :r, :et, :m, :gg, :n, :t, :d, :mx)"
        ),
        {
            "i": instrument_id,
            "v": version_no,
            "r": revision_no,
            "et": instrument.evidence_type,
            "m": mode,
            "gg": instrument.group_graded,
            "n": instrument.name,
            "t": instrument.instrument_type,
            "d": instrument.assessment_date,
            "mx": _descriptive_max(instrument),
        },
    )


def _insert_component(
    conn: Connection,
    unit: dict[str, Any],
    instrument_id: int,
    component: pl.Component,
    replaces: int | None = None,
) -> int:
    return int(
        conn.execute(
            text(
                "INSERT INTO component (instrument_id, reporting_unit_id, course_id,"
                " component_key, level, component_type, title, replaces_component_id)"
                " VALUES (:i, :u, :c, :k, :l, :t, :ti, :rep)"
            ),
            {
                "i": instrument_id,
                "u": unit["id"],
                "c": unit["course_id"],
                "k": component.key,
                "l": component.level,
                "t": component.component_type,
                "ti": component.title,
                "rep": replaces,
            },
        ).lastrowid
    )


def _dataset(
    conn: Connection, unit_id: int, instrument_id: int, component_id: int, administration: int
) -> tuple[int, int]:
    """The dataset for (component, administration) and its next version number."""
    found = conn.execute(
        text(
            "SELECT d.id, COALESCE(MAX(ev.version_no), 0) AS last FROM evidence_dataset d"
            " LEFT JOIN evidence_version ev ON ev.dataset_id = d.id"
            " WHERE d.component_id = :c AND d.administration_no = :a GROUP BY d.id"
        ),
        {"c": component_id, "a": administration},
    ).one_or_none()
    if found is not None:
        return int(found.id), int(found.last) + 1
    dataset_id = int(
        conn.execute(
            text(
                "INSERT INTO evidence_dataset (component_id, instrument_id, reporting_unit_id,"
                " administration_no) VALUES (:c, :i, :u, :a)"
            ),
            {"c": component_id, "i": instrument_id, "u": unit_id, "a": administration},
        ).lastrowid
    )
    return dataset_id, 1


def _insert_version(
    conn: Connection,
    unit_id: int,
    instrument_id: int,
    dataset_id: int,
    version_no: int,
    revision_no: int,
    submission_id: int,
    component: pl.Component,
) -> int:
    version_id = int(
        conn.execute(
            text(
                "INSERT INTO evidence_version (dataset_id, instrument_id, reporting_unit_id,"
                " version_no, revision_no, submission_id, max_score, min_score, n_valid,"
                " capped_count, floored_count, rules_version, created_at) VALUES (:d, :i, :u,"
                " :v, :r, :s, :mx, :mn, :n, :cap, :flo, :rules, UTC_TIMESTAMP(6))"
            ),
            {
                "d": dataset_id,
                "i": instrument_id,
                "u": unit_id,
                "v": version_no,
                "r": revision_no,
                "s": submission_id,
                "mx": component.max_score,
                "mn": component.min_score,
                "n": component.n,
                "cap": component.capped_count,
                "flo": component.floored_count,
                "rules": METHODOLOGY_VERSION,
            },
        ).lastrowid
    )
    # AC-13.3: a set of (raw score, count) rows; no order, no link to other components.
    if component.frequencies:
        conn.execute(
            text(
                "INSERT INTO score_frequency (evidence_version_id, raw_score, obs_count)"
                " VALUES (:v, :s, :c)"
            ),
            [{"v": version_id, "s": s, "c": c} for s, c in component.frequencies],
        )
    if component.exclusions:
        conn.execute(
            text(
                "INSERT INTO exclusion_count (evidence_version_id, reason, obs_count)"
                " VALUES (:v, :r, :c)"
            ),
            [{"v": version_id, "r": r, "c": c} for r, c in component.exclusions],
        )
    return version_id


def _current_components(conn: Connection, instrument_id: int) -> dict[str, Any]:
    return {
        pl.same_key(r.component_key): r
        for r in conn.execute(
            text(
                "SELECT id, component_key, level, component_type, title FROM component"
                " WHERE instrument_id = :i AND retired_at IS NULL"
            ),
            {"i": instrument_id},
        ).all()
    }


def _retire(conn: Connection, component_id: int, revision_no: int) -> list[int]:
    """Retire a component and append an inactive version of each of its active mappings,
    as for a mode change (database design §5.6 step 3, DB-11; AC-18.2). Returns the
    mappings removed."""
    conn.execute(
        text(
            "UPDATE component SET retired_at = UTC_TIMESTAMP(6)"
            " WHERE id = :c AND retired_at IS NULL"
        ),
        {"c": component_id},
    )
    return deactivate_mappings(conn, [component_id], revision_no)


ACTIVE_MAPPING = (
    "SELECT m.id, m.component_id, m.clo_id, v.version_no, v.revision_no"
    " FROM component_clo_mapping m"
    " JOIN component_clo_mapping_version v ON v.mapping_id = m.id AND v.version_no = ("
    "  SELECT MAX(x.version_no) FROM component_clo_mapping_version x WHERE x.mapping_id = m.id)"
    " WHERE v.active = 1"
)
"""Each mapping whose latest version is active (component→CLO mappings are not
term-effective: a section's mappings belong to its term; database design §5.7)."""


def deactivate_mappings(conn: Connection, component_ids: list[int], revision_no: int) -> list[int]:
    """Append an inactive version of every active mapping of the components. The mapping
    tables are shared with the mapping module, which sits above this one (architecture
    §5.1); this is the one write evidence makes to them."""
    if not component_ids:
        return []
    rows = conn.execute(
        text(ACTIVE_MAPPING + " AND m.component_id IN :ids ORDER BY m.id").bindparams(
            bindparam("ids", expanding=True)
        ),
        {"ids": component_ids},
    ).all()
    for r in rows:
        conn.execute(
            text(
                "INSERT INTO component_clo_mapping_version (mapping_id, version_no, revision_no,"
                " active) VALUES (:m, :v, :r, FALSE)"
            ),
            {"m": r.id, "v": int(r.version_no) + 1, "r": revision_no},
        )
    return [int(r.id) for r in rows]


def _version_differs(conn: Connection, dataset_id: int, component: pl.Component) -> bool:
    latest = conn.execute(
        text(
            "SELECT id, max_score, min_score, capped_count, floored_count FROM evidence_version"
            " WHERE dataset_id = :d ORDER BY version_no DESC LIMIT 1"
        ),
        {"d": dataset_id},
    ).one_or_none()
    if latest is None:
        return True
    vid = int(latest.id)
    saved = (
        pl.canonical_decimal(Decimal(latest.max_score)),
        pl.canonical_decimal(Decimal(latest.min_score)),
        [[pl.canonical_decimal(s), c] for s, c in _frequencies(conn, [vid]).get(vid, [])],
        [[r, c] for r, c in _exclusions(conn, [vid]).get(vid, [])],
        int(latest.capped_count),
        int(latest.floored_count),
    )
    scores = component.scores()
    incoming = (
        pl.canonical_decimal(component.max_score),
        pl.canonical_decimal(component.min_score),
        scores["frequencies"],
        scores["exclusions"],
        scores["capped"],
        scores["floored"],
    )
    return saved != incoming


def _save_instrument(
    conn: Connection,
    ctx: Context,
    unit: dict[str, Any],
    payload: pl.Payload,
    instrument: pl.Instrument,
    change: pl.Change,
    instrument_id: int | None,
    declaration_id: int,
    revision_no: int,
) -> dict[str, Any]:
    unit_id = unit["id"]
    created = instrument_id is None
    if instrument_id is None:
        instrument_id = int(
            conn.execute(
                text(
                    "INSERT INTO instrument (reporting_unit_id, course_id, source, user_key,"
                    " created_at) VALUES (:u, :c, 'external', :k, UTC_TIMESTAMP(6))"
                ),
                {"u": unit_id, "c": unit["course_id"], "k": instrument.key},
            ).lastrowid
        )
        _insert_instrument_version(
            conn, instrument_id, 1, revision_no, instrument, _selection_mode(instrument)
        )
        administration = 1
    else:
        administration = _latest_administration(conn, instrument_id)
        if change.classification != "eligibility_correction" and (
            instrument.on_change == "new_administration"
        ):
            administration += 1
        head = conn.execute(
            text(
                "SELECT id, version_no, selection_mode, name, instrument_type, assessment_date,"
                " max_score FROM instrument_version WHERE instrument_id = :i"
                " ORDER BY version_no DESC LIMIT 1"
            ),
            {"i": instrument_id},
        ).one()
        if change.instrument_changed:
            # Evidence type and the group-graded flag affect results: a new version.
            _insert_instrument_version(
                conn,
                instrument_id,
                int(head.version_no) + 1,
                revision_no,
                instrument,
                head.selection_mode,
            )
        else:
            descriptive = {
                "name": instrument.name,
                "instrument_type": instrument.instrument_type,
                "assessment_date": instrument.assessment_date,
                "max_score": _descriptive_max(instrument),
            }
            if any(
                (
                    Decimal(getattr(head, k))
                    if k == "max_score" and getattr(head, k) is not None
                    else getattr(head, k)
                )
                != v
                for k, v in descriptive.items()
            ):
                # Descriptive columns only: edited in place (database design §5.6).
                conn.execute(
                    text(
                        "UPDATE instrument_version SET name = :name,"
                        " instrument_type = :instrument_type,"
                        " assessment_date = :assessment_date, max_score = :max_score"
                        " WHERE id = :id"
                    ),
                    {**descriptive, "id": head.id},
                )
    submission_id = int(
        conn.execute(
            text(
                "INSERT INTO evidence_submission (reporting_unit_id, instrument_id, revision_no,"
                " file_format, payload_schema_version, fingerprint, classification,"
                " attempt_policy, declined_items, eligibility_declaration_id,"
                " single_section_attested, submitted_by, submitted_at) VALUES (:u, :i, :r, :f,"
                " :sv, :fp, :cl, NULL, '[]', :d, FALSE, :by, UTC_TIMESTAMP(6))"
            ),
            {
                "u": unit_id,
                "i": instrument_id,
                "r": revision_no,
                "f": payload.file_format,
                "sv": payload.schema_version,
                "fp": pl.fingerprint(payload, instrument),
                "cl": "new_administration"
                if not created
                and instrument.on_change == "new_administration"
                and change.classification != "eligibility_correction"
                else change.classification,
                "d": declaration_id,
                "by": ctx.actor.user_id,
            },
        ).lastrowid
    )
    version_ids: list[int] = []
    retired: list[int] = []
    removed_mappings: list[int] = []
    new_components: list[int] = []
    if change.classification != "eligibility_correction":
        current = _current_components(conn, instrument_id)
        incoming = {pl.same_key(c.key) for c in instrument.components}
        if instrument.on_change != "new_administration":
            # The payload is the whole instrument: a component left out is removed (DB-11).
            for key, row in current.items():
                if key not in incoming:
                    removed_mappings += _retire(conn, int(row.id), revision_no)
                    retired.append(int(row.id))
        for component in instrument.components:
            row = current.get(pl.same_key(component.key))
            if row is not None and (row.level, row.component_type) != (
                component.level,
                component.component_type,
            ):
                # Level and type never change in place: retire, then replace (DB-11).
                removed_mappings += _retire(conn, int(row.id), revision_no)
                retired.append(int(row.id))
                component_id = _insert_component(
                    conn, unit, instrument_id, component, replaces=int(row.id)
                )
                new_components.append(component_id)
            elif row is None:
                component_id = _insert_component(conn, unit, instrument_id, component)
                new_components.append(component_id)
            else:
                component_id = int(row.id)
                if row.title != component.title:
                    conn.execute(
                        text("UPDATE component SET title = :t WHERE id = :c"),
                        {"t": component.title, "c": component_id},
                    )
            dataset_id, version_no = _dataset(
                conn, unit_id, instrument_id, component_id, administration
            )
            if version_no == 1 or _version_differs(conn, dataset_id, component):
                version_ids.append(
                    _insert_version(
                        conn,
                        unit_id,
                        instrument_id,
                        dataset_id,
                        version_no,
                        revision_no,
                        submission_id,
                        component,
                    )
                )
    audit.write(
        conn,
        actor=ctx.actor,
        action="evidence_saved",
        entity_type="evidence_submission",
        entity_id=submission_id,
        request_id=ctx.request_id,
        reporting_unit_id=unit_id,
        revision_no=revision_no,
        new={
            "instrument_id": instrument_id,
            "instrument_created": created,
            "file_format": payload.file_format,
            "classification": change.classification,
            "administration_no": administration,
            "evidence_version_ids": version_ids,
            "new_component_ids": new_components,
            "retired_component_ids": retired,
            "removed_mapping_ids": removed_mappings,
        },
    )
    return {
        "key": instrument.key,
        "name": instrument.name,
        "instrument_id": instrument_id,
        "classification": change.classification,
        "outcome": "saved",
        "administration_no": administration,
    }


def start(conn: Connection, ctx: Context, unit_id: int, status: Any) -> None:
    """The first evidence or mapping saved starts the assessment (UI design §6.2)."""
    if status.status != "not_started":
        return
    conn.execute(
        text(
            "UPDATE unit_assessment SET status = 'in_progress', row_version = row_version + 1"
            " WHERE id = :i"
        ),
        {"i": status.id},
    )
    conn.execute(
        text(
            "INSERT INTO assessment_event (unit_assessment_id, event_kind, from_status, to_status,"
            " actor_id, occurred_at) VALUES (:a, 'transition', 'not_started', 'in_progress', :u,"
            " UTC_TIMESTAMP(6))"
        ),
        {"a": status.id, "u": ctx.actor.user_id},
    )
    audit.write(
        conn,
        actor=ctx.actor,
        action="assessment_started",
        entity_type="unit_assessment",
        entity_id=int(status.id),
        request_id=ctx.request_id,
        reporting_unit_id=unit_id,
        previous={"status": "not_started"},
        new={"status": "in_progress"},
    )


def commit(engine: Engine, ctx: Context, unit_id: int, payload: pl.Payload) -> dict[str, Any]:
    """Save the payload (architecture §8.2, "POST commit"): validate again under the clock,
    skip exact duplicates, require the user's choice for each changed instrument, then
    append versions. One revision for the whole submission."""
    with versioning(engine, "evidence", ctx.actor.user_id) as rev:
        conn = rev.connection
        status = unit_status(conn, unit_id, lock=True)
        require_writable(status)
        _check_unit_count(conn, unit_id, payload)
        unit = get_unit(conn, unit_id)
        plans = []
        undecided = []
        for instrument in payload.instruments:
            found = _find_instrument(conn, unit_id, instrument.key)
            change = pl.classify(
                payload, instrument, None if found is None else _stored(conn, found)
            )
            if (
                change.is_change
                and change.classification != "eligibility_correction"
                and (instrument.on_change is None)
            ):
                undecided.append(instrument.name)
            plans.append((instrument, change, found))
        if undecided:
            # AC-16.2: a changed instrument is replaced, or added as a separate
            # administration, only on the user's explicit choice.
            raise Conflict(
                "Choose whether to replace the saved scores or add a separate administration"
                f" for: {', '.join(undecided)}."
            )
        results = []
        declaration_id: int | None = None
        for instrument, change, found in plans:
            if change.classification == "duplicate":
                # AC-16.1. A declared separate administration with identical scores is
                # classified 'new_administration' instead and is saved (I5-002).
                results.append(
                    {
                        "key": instrument.key,
                        "name": instrument.name,
                        "instrument_id": found,
                        "classification": "duplicate",
                        "outcome": "unchanged",
                        "administration_no": None,
                    }
                )
                continue
            if declaration_id is None:
                declaration_id = _declaration(conn, ctx, unit_id, payload, rev.revision_no)
            results.append(
                _save_instrument(
                    conn,
                    ctx,
                    unit,
                    payload,
                    instrument,
                    change,
                    found,
                    declaration_id,
                    rev.revision_no,
                )
            )
        if declaration_id is not None:
            start(conn, ctx, unit_id, status)
        return {"revision_no": rev.revision_no, "instruments": results}


# --- Withheld evidence (BR-R07; AC-15.1) ----------------------------------------------------


def withhold(engine: Engine, ctx: Context, unit_id: int, instrument_names: Sequence[str]) -> int:
    """Record that the unit's evidence was withheld: the unit, the instruments named, the
    reason, the user and the date. No count, score or N exists to store (AC-15.1)."""
    names = pl.names(instrument_names)
    if not names:
        raise Invalid("Name at least one instrument.")
    with versioning(engine, "evidence_withheld", ctx.actor.user_id) as rev:
        conn = rev.connection
        status = unit_status(conn, unit_id, lock=True)
        require_writable(status)
        retained = conn.execute(
            text("SELECT 1 FROM evidence_version WHERE reporting_unit_id = :u LIMIT 1"),
            {"u": unit_id},
        ).first()
        if retained is not None:
            # A correction below 5 removes all of the unit's evidence (BR-R08). That flow,
            # with its confirmation, ledger and snapshot reissue, is I-10.
            raise Conflict(
                "This section already has saved evidence. A correction that shows fewer than 5"
                " eligible students removes all of it; that correction is not yet available."
                " Contact an Administrator."
            )
        record_id = int(
            conn.execute(
                text(
                    "INSERT INTO withheld_record (reporting_unit_id, reason, instrument_names,"
                    " recorded_by, recorded_at) VALUES (:u, 'fewer_than_5', :n, :by,"
                    " UTC_TIMESTAMP(6))"
                ),
                {"u": unit_id, "n": json.dumps(names), "by": ctx.actor.user_id},
            ).lastrowid
        )
        audit.write(
            conn,
            actor=ctx.actor,
            action="evidence_withheld",
            entity_type="withheld_record",
            entity_id=record_id,
            request_id=ctx.request_id,
            reporting_unit_id=unit_id,
            revision_no=rev.revision_no,
            new={"reason": "fewer_than_5"},
        )
        start(conn, ctx, unit_id, status)
        return record_id
