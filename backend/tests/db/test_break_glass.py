"""The break-glass Administrator tool (database design §13)."""

from __future__ import annotations

import pytest
from sqlalchemy import Connection, text

from argos.identity.break_glass import create_break_glass
from argos.identity.passwords import PasswordRejected
from tests.db import seed

pytestmark = pytest.mark.db


def test_creates_one_audited_administrator(conn: Connection) -> None:
    conn.execute(text("UPDATE user_account SET is_break_glass = FALSE"))  # isolation
    uid = create_break_glass(
        conn, f"bg-{seed.tag()}", "Break glass", "A-synthetic-break-glass-passphrase"
    )
    role = conn.execute(
        text("SELECT role, access, scope_type FROM role_assignment WHERE user_id = :u"), {"u": uid}
    ).one()
    assert tuple(role) == ("administrator", "manage", "institution")
    assert (
        conn.execute(
            text(
                "SELECT COUNT(*) FROM audit_event WHERE action ="
                " 'break_glass_created' AND entity_id = :u"
            ),
            {"u": str(uid)},
        ).scalar_one()
        == 1
    )
    with pytest.raises(RuntimeError, match="already exists"):
        create_break_glass(conn, f"bg-{seed.tag()}", "Second", "Another-synthetic-passphrase")


def test_refuses_a_weak_password(conn: Connection) -> None:
    conn.execute(text("UPDATE user_account SET is_break_glass = FALSE"))
    with pytest.raises(PasswordRejected):
        create_break_glass(conn, f"bg-{seed.tag()}", "Break glass", "password1234")
