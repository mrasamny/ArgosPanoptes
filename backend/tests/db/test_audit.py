"""The audit writer (US-34; AC-34.1 base; AC-34.2; database design §5.11, §7.3)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import Connection

from argos.audit.service import (
    ANONYMOUS,
    FREE_TEXT_CHANGED,
    Actor,
    AuditError,
    events_for,
    write,
)
from tests.db import seed

pytestmark = pytest.mark.db


def test_records_user_time_entity_action_and_values(conn: Connection) -> None:
    uid = seed.user(conn)
    write(
        conn,
        actor=Actor("user", uid, "local"),
        action="update",
        entity_type="program",
        entity_id=4_200_000_042,  # no real program has this id; other tests audit programs
        previous={"name": "Computer Science", "target": Decimal("3.50")},
        new={"name": "Computing", "target": Decimal("3.75")},
    )
    [event] = events_for(conn, "program", 4_200_000_042)
    assert event.actor_user_id == uid
    assert event.action == "update"
    assert event.occurred_at is not None
    assert event.previous_values == {"name": "Computer Science", "target": "3.50"}
    assert event.new_values == {"name": "Computing", "target": "3.75"}


def test_free_text_is_never_copied(conn: Connection) -> None:
    write(
        conn,
        actor=ANONYMOUS,
        action="update",
        entity_type="finding",
        entity_id="free-text-test",  # not a real finding's id: findings exist from I-9
        previous={"body": FREE_TEXT_CHANGED},
        new={"body": FREE_TEXT_CHANGED},
    )
    [event] = events_for(conn, "finding", "free-text-test")
    assert event.new_values == {"body": {"changed": True}}


def test_floats_are_refused(conn: Connection) -> None:
    with pytest.raises(AuditError):
        write(conn, actor=ANONYMOUS, action="x", entity_type="y", entity_id=1, new={"value": 3.5})


def test_unit_event_cannot_carry_a_reason(conn: Connection) -> None:
    with pytest.raises(AuditError):
        write(
            conn,
            actor=ANONYMOUS,
            action="reopen",
            entity_type="unit_assessment",
            entity_id=1,
            reporting_unit_id=1,
            reason="N=4 mean=3.1234",
        )


def test_actor_consistency() -> None:
    with pytest.raises(AuditError):
        Actor("user")
    with pytest.raises(AuditError):
        Actor("system", 5)
