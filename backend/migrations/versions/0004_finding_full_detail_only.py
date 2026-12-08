"""Course and CLO findings record whether the result they interpret could be hidden from a
viewer without full detail when they were written (D-135; REV-044 I9-004; database design
v1.2 §5.10). Such findings are shown only to full-detail viewers of the course.

Revision ID: 0004
Revises: 0003
"""

from __future__ import annotations

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE finding ADD COLUMN full_detail_only BOOL NULL AFTER with_sessions")
    # Earlier course and CLO findings are treated as restricted: what their results were is
    # not recorded. Only synthetic development data predates this migration.
    op.execute("UPDATE finding SET full_detail_only = TRUE WHERE finding_level IN ('course','clo')")
    op.execute(
        "ALTER TABLE finding ADD CONSTRAINT ck_finding_full_detail_only CHECK ("
        " (finding_level IN ('course','clo')) = (full_detail_only IS NOT NULL))"
    )


def downgrade() -> None:
    raise NotImplementedError("Production migrations are forward-only (database design §13).")
