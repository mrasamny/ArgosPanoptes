"""The evidence part of the BR-R08 purge (database design §7.2; architecture §9.1).

- **Hold** (step 1): a held unit is excluded from every result (resolution reads
  `purge_hold`) and refuses new evidence until the purge completes.
- **Delete** (step 3): every evidence version, dataset, submission (with its fingerprint)
  and eligibility declaration of the unit. Frequencies and exclusion counts cascade.
  Instruments, components and mappings remain: they hold no values.
- **Withheld record**: reason `purged_after_correction`, the instruments, the requester, and
  the purge ID; no count or score (AC-15.1, AC-16.5).

The deletes succeed only inside the purge transaction, while its guard row exists
(database design §6.2); the orchestrator (`ops.purge`) owns that transaction.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, text
from sqlalchemy.exc import NoResultFound

from argos.audit import service as audit
from argos.errors import Conflict

HELD = (
    "A correction removing this section's evidence is being recorded. The section is hidden"
    " from all results, and its evidence cannot change until the correction is recorded."
)


def hold_of(conn: Connection, unit_id: int) -> Any:
    return conn.execute(
        text(
            "SELECT reporting_unit_id, HEX(purge_id) AS purge_id, ledger_sequence, requested_by,"
            " requested_at FROM purge_hold WHERE reporting_unit_id = :u"
        ),
        {"u": unit_id},
    ).one_or_none()


def require_not_held(conn: Connection, unit_id: int) -> None:
    if hold_of(conn, unit_id) is not None:
        raise Conflict(HELD)


def holds(conn: Connection) -> list[Any]:
    """Every held unit, oldest first."""
    return list(
        conn.execute(
            text(
                "SELECT reporting_unit_id, LOWER(HEX(purge_id)) AS purge_id, ledger_sequence,"
                " requested_by, requested_at FROM purge_hold ORDER BY requested_at, ledger_sequence"
            )
        ).all()
    )


def place_hold(
    conn: Connection,
    unit_id: int,
    purge_id: str,
    sequence: int,
    requested_by: int,
    requested_at: datetime,
) -> bool:
    """Place the provisional hold; False if this purge already holds the unit. Another
    purge's hold on the unit is a Conflict (one correction at a time)."""
    found = hold_of(conn, unit_id)
    if found is not None:
        if str(found.purge_id).lower() == purge_id:
            return False
        raise Conflict(HELD)
    conn.execute(
        text(
            "INSERT INTO purge_hold (reporting_unit_id, purge_id, ledger_sequence, requested_by,"
            " requested_at) VALUES (:u, UNHEX(:p), :s, :by, :at)"
        ),
        {"u": unit_id, "p": purge_id, "s": sequence, "by": requested_by, "at": requested_at},
    )
    return True


def release_hold(conn: Connection, unit_id: int) -> None:
    conn.execute(text("DELETE FROM purge_hold WHERE reporting_unit_id = :u"), {"u": unit_id})


def retained(conn: Connection, unit_id: int) -> bool:
    return (
        conn.execute(
            text("SELECT 1 FROM evidence_version WHERE reporting_unit_id = :u LIMIT 1"),
            {"u": unit_id},
        ).first()
        is not None
    )


def contents(conn: Connection, unit_id: int) -> dict[str, list[int]]:
    """The dataset and version IDs the intent names (architecture §9.1, `intent`)."""
    return {
        "dataset_ids": [
            int(i)
            for i in conn.execute(
                text("SELECT id FROM evidence_dataset WHERE reporting_unit_id = :u ORDER BY id"),
                {"u": unit_id},
            ).scalars()
        ],
        "version_ids": [
            int(i)
            for i in conn.execute(
                text("SELECT id FROM evidence_version WHERE reporting_unit_id = :u ORDER BY id"),
                {"u": unit_id},
            ).scalars()
        ],
    }


def instrument_names(conn: Connection, unit_id: int) -> list[str]:
    """The current names of the unit's instruments, for the withheld record (AC-15.1)."""
    return list(
        conn.execute(
            text(
                "SELECT iv.name FROM instrument i JOIN instrument_version iv"
                " ON iv.instrument_id = i.id AND iv.version_no = ("
                "  SELECT MAX(x.version_no) FROM instrument_version x"
                "  WHERE x.instrument_id = i.id)"
                " WHERE i.reporting_unit_id = :u ORDER BY iv.name"
            ),
            {"u": unit_id},
        ).scalars()
    )


def delete_evidence(conn: Connection, unit_id: int) -> None:
    """Database design §7.2: versions (cascading to frequencies and exclusions), datasets,
    submissions (fingerprints, DB-07) and declarations. Only inside the guarded purge."""
    for table in (
        "evidence_version",
        "evidence_dataset",
        "evidence_submission",
        "eligibility_declaration",
    ):
        conn.execute(
            text(f"DELETE FROM {table} WHERE reporting_unit_id = :u"),  # noqa: S608
            {"u": unit_id},
        )


def record_withheld(
    conn: Connection, unit_id: int, names: Sequence[str], recorded_by: int, purge_id: str
) -> int:
    return int(
        conn.execute(
            text(
                "INSERT INTO withheld_record (reporting_unit_id, reason, instrument_names,"
                " recorded_by, recorded_at, purge_id) VALUES (:u, 'purged_after_correction',"
                " :n, :by, UTC_TIMESTAMP(6), UNHEX(:p))"
            ),
            {"u": unit_id, "n": json.dumps(list(names)), "by": recorded_by, "p": purge_id},
        ).lastrowid
    )


def applied(conn: Connection) -> dict[str, int]:
    """purge ID → ledger sequence, for every purge applied (read by replay)."""
    return {
        str(r.purge_id): int(r.ledger_sequence)
        for r in conn.execute(
            text("SELECT LOWER(HEX(purge_id)) AS purge_id, ledger_sequence FROM purges_applied")
        ).all()
    }


def mark_applied(conn: Connection, purge_id: str, unit_id: int, sequence: int) -> None:
    conn.execute(
        text(
            "INSERT INTO purges_applied (purge_id, reporting_unit_id, ledger_sequence, applied_at)"
            " VALUES (UNHEX(:p), :u, :s, UTC_TIMESTAMP(6))"
        ),
        {"p": purge_id, "u": unit_id, "s": sequence},
    )


def last_purge(conn: Connection, unit_id: int) -> Any:
    """The unit's latest applied purge, if any: when it was applied."""
    return conn.execute(
        text(
            "SELECT LOWER(HEX(purge_id)) AS purge_id, applied_at FROM purges_applied"
            " WHERE reporting_unit_id = :u ORDER BY applied_at DESC LIMIT 1"
        ),
        {"u": unit_id},
    ).one_or_none()


def unit_scope(conn: Connection, unit_id: int) -> Any:
    """The unit's course, term and the term's parent (a session's base term)."""
    return conn.execute(
        text(
            "SELECT ru.id, ru.course_id, ru.term_id, t.parent_term_id FROM reporting_unit ru"
            " JOIN term t ON t.id = ru.term_id WHERE ru.id = :u"
        ),
        {"u": unit_id},
    ).one()


def identity(conn: Connection, unit_id: int) -> dict[str, int | str | None]:
    """What the intent records to recognize the unit at replay (see `matching_intents`): its
    course, term and section or group, and **when it was created** (its audited creation
    event, to the microsecond)."""
    row = conn.execute(
        text(
            "SELECT course_id, term_id, section_id, section_group_id FROM reporting_unit"
            " WHERE id = :u"
        ),
        {"u": unit_id},
    ).one()
    created = audit.unit_created_at(conn, unit_id)
    return {
        "course_id": int(row.course_id),
        "term_id": int(row.term_id),
        "section_id": None if row.section_id is None else int(row.section_id),
        "section_group_id": None if row.section_group_id is None else int(row.section_group_id),
        "created_at": None if created is None else created.strftime("%Y-%m-%dT%H:%M:%S.%f"),
    }


def matching_intents(conn: Connection, intents: dict[str, dict[str, Any]]) -> set[str]:
    """The purge IDs of the intents whose unit is in the database **as the same unit**: the
    ID, the course, term and section or group, and the creation time all agree (REV-045
    I10-001). Keyed by intent, not by unit ID (REV-046 I10-001): an old intent and a later
    intent can name the same unit ID, and only the one whose identity matches may act.

    A database restored from before a unit existed restores the earlier auto-increment
    counters, so a section created afterwards can take every one of the old unit's IDs. It
    cannot take its creation time: it is created after the restore, so after the intent.
    An intent that does not record a creation time never acts (fail safe)."""
    out: set[str] = set()
    found: dict[int, dict[str, Any] | None] = {}
    for purge_id, payload in intents.items():
        unit_id = int(payload["unit_id"])
        recorded = payload.get("unit")
        if not isinstance(recorded, dict) or not recorded.get("created_at"):
            continue
        if unit_id not in found:
            try:
                found[unit_id] = identity(conn, unit_id)
            except NoResultFound:
                found[unit_id] = None
        if found[unit_id] is not None and recorded == found[unit_id]:
            out.add(purge_id)
    return out
