"""The audit writer and reader.

Rules (database design §5.11, DB-07, §7.3):

- an event is written by the owning module's service, in the same transaction as the
  change it records;
- evidence values (scores, counts, distributions, fingerprints, eligible counts) are never
  passed in: such events carry identifiers only;
- free text is never copied into previous or new values: pass `FREE_TEXT_CHANGED`, which
  is recorded as {"changed": true};
- an event about a reporting unit has no reason (the reason stays in the unit's own row);
- values are JSON with exact numbers as strings (DB-06): floats are refused.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from typing import Any, Literal

from sqlalchemy import Connection, text

ActorKind = Literal["user", "system", "anonymous"]
AuthMethod = Literal["local", "oidc"]


class _FreeTextChanged:
    def __repr__(self) -> str:
        return "FREE_TEXT_CHANGED"


FREE_TEXT_CHANGED = _FreeTextChanged()


class AuditError(ValueError):
    """An audit event that would break the audit rules is refused before it is written."""


def _jsonable(value: Any, path: str) -> Any:
    if value is FREE_TEXT_CHANGED:
        return {"changed": True}
    if value is None or isinstance(value, bool | str | int):
        return value
    if isinstance(value, float):
        raise AuditError(f"{path}: floats are not allowed; use Decimal or a string (DB-06)")
    if isinstance(value, Decimal | Fraction):
        return str(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _jsonable(v, f"{path}.{k}") for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_jsonable(v, f"{path}[{i}]") for i, v in enumerate(value)]
    raise AuditError(f"{path}: unsupported type {type(value).__name__}")


@dataclass(frozen=True)
class Actor:
    kind: ActorKind
    user_id: int | None = None
    auth_method: AuthMethod | None = None

    def __post_init__(self) -> None:
        if (self.kind == "user") != (self.user_id is not None):
            raise AuditError("a user actor needs a user id, and only a user actor has one")


SYSTEM = Actor("system")
ANONYMOUS = Actor("anonymous")


def write(
    conn: Connection,
    *,
    actor: Actor,
    action: str,
    entity_type: str,
    entity_id: str | int,
    request_id: str | None = None,
    reporting_unit_id: int | None = None,
    revision_no: int | None = None,
    previous: dict[str, Any] | None = None,
    new: dict[str, Any] | None = None,
    reason: str | None = None,
) -> int:
    if reporting_unit_id is not None and reason is not None:
        raise AuditError("an event about a reporting unit carries no free-text reason (§7.3)")
    if not action or len(action) > 64 or not entity_type or len(entity_type) > 64:
        raise AuditError("action and entity_type must be 1 to 64 characters")
    result = conn.execute(
        text(
            "INSERT INTO audit_event (occurred_at, actor_kind, actor_user_id, auth_method,"
            " action, entity_type, entity_id, reporting_unit_id, revision_no, previous_values,"
            " new_values, reason, request_id) VALUES (UTC_TIMESTAMP(6), :kind, :uid, :method,"
            " :action, :etype, :eid, :unit, :rev, :prev, :new, :reason, :rid)"
        ),
        {
            "kind": actor.kind,
            "uid": actor.user_id,
            "method": actor.auth_method,
            "action": action,
            "etype": entity_type,
            "eid": str(entity_id),
            "unit": reporting_unit_id,
            "rev": revision_no,
            "prev": None if previous is None else json.dumps(_jsonable(previous, "previous")),
            "new": None if new is None else json.dumps(_jsonable(new, "new")),
            "reason": reason,
            "rid": request_id or str(uuid.uuid4()),
        },
    )
    return int(result.lastrowid)


@dataclass(frozen=True)
class AuditEvent:
    id: int
    occurred_at: datetime
    actor_kind: str
    actor_user_id: int | None
    action: str
    entity_type: str
    entity_id: str
    previous_values: Any
    new_values: Any
    reason: str | None


UNIT_CREATED = ("section_created", "section_group_created")


def unit_created_at(conn: Connection, reporting_unit_id: int) -> datetime | None:
    """When the reporting unit was created, from its creation event. The audit trail is
    append-only and its times are never reused, so this identifies the unit even after a
    database restore lets a later unit take the same IDs (REV-045 I10-001)."""
    found = conn.execute(
        text(
            "SELECT MIN(occurred_at) FROM audit_event WHERE reporting_unit_id = :u"
            " AND action IN ('section_created', 'section_group_created')"
        ),
        {"u": reporting_unit_id},
    ).scalar_one()
    return found if isinstance(found, datetime) else None


def events_for(conn: Connection, entity_type: str, entity_id: str | int) -> list[AuditEvent]:
    rows = conn.execute(
        text(
            "SELECT id, occurred_at, actor_kind, actor_user_id, action, entity_type, entity_id,"
            " previous_values, new_values, reason FROM audit_event"
            " WHERE entity_type = :t AND entity_id = :i ORDER BY occurred_at, id"
        ),
        {"t": entity_type, "i": str(entity_id)},
    ).all()
    return [
        AuditEvent(
            r.id,
            r.occurred_at,
            r.actor_kind,
            r.actor_user_id,
            r.action,
            r.entity_type,
            r.entity_id,
            None if r.previous_values is None else json.loads(r.previous_values),
            None if r.new_values is None else json.loads(r.new_values),
            r.reason,
        )
        for r in rows
    ]


@dataclass(frozen=True)
class AuditFilter:
    """Search criteria for the audit log (AC-34.3; UI design §10.8). All optional."""

    occurred_from: datetime | None = None
    occurred_to: datetime | None = None
    actor_user_id: int | None = None
    action: str | None = None
    entity_type: str | None = None
    entity_id: str | None = None


def search(
    conn: Connection, criteria: AuditFilter, *, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    """Events matching every given criterion, newest first, with the total count."""
    where: list[str] = ["1 = 1"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if criteria.occurred_from is not None:
        where.append("e.occurred_at >= :from_")
        params["from_"] = criteria.occurred_from
    if criteria.occurred_to is not None:
        where.append("e.occurred_at < :to_")
        params["to_"] = criteria.occurred_to
    if criteria.actor_user_id is not None:
        where.append("e.actor_user_id = :actor")
        params["actor"] = criteria.actor_user_id
    if criteria.action:
        where.append("e.action = :action")
        params["action"] = criteria.action
    if criteria.entity_type:
        where.append("e.entity_type = :etype")
        params["etype"] = criteria.entity_type
    if criteria.entity_id:
        where.append("e.entity_id = :eid")
        params["eid"] = criteria.entity_id
    clause = " AND ".join(where)
    # `clause` joins constant fragments only; every value is a bound parameter.
    count_sql = f"SELECT COUNT(*) FROM audit_event e WHERE {clause}"  # noqa: S608
    total = conn.execute(text(count_sql), params).scalar_one()
    select_sql = (
        "SELECT e.id, e.occurred_at, e.actor_kind, e.actor_user_id,"  # noqa: S608
        " u.display_name AS actor_name, e.auth_method, e.action, e.entity_type, e.entity_id,"
        " e.reporting_unit_id, e.revision_no, e.previous_values, e.new_values, e.reason,"
        " e.request_id FROM audit_event e LEFT JOIN user_account u ON u.id = e.actor_user_id"
        f" WHERE {clause} ORDER BY e.occurred_at DESC, e.id DESC"
        " LIMIT :limit OFFSET :offset"
    )
    rows = conn.execute(text(select_sql), params).all()
    events = []
    for r in rows:
        event = dict(r._mapping)
        for key in ("previous_values", "new_values"):
            if event[key] is not None:
                event[key] = json.loads(event[key])
        events.append(event)
    return events, int(total)


def actions(conn: Connection) -> list[str]:
    """The distinct actions recorded, for the search form."""
    return list(
        conn.execute(text("SELECT DISTINCT action FROM audit_event ORDER BY action")).scalars()
    )
