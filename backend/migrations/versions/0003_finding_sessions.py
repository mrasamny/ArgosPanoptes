"""Findings record whether the report they interpret included the term's sessions (D-133;
REV-043 I9-002; database design v1.1 §5.10).

Revision ID: 0003
Revises: 0002
"""

from __future__ import annotations

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # NULL for findings on a section's CLO or a finalized report, whose scope is the section
    # or the snapshot; TRUE or FALSE for findings on a live course or program report.
    op.execute("ALTER TABLE finding ADD COLUMN with_sessions BOOL NULL AFTER term_id")
    # Earlier rows did not record it and are read as "without sessions". Only synthetic
    # development data predates this migration: I-9 was not yet approved.
    op.execute(
        "UPDATE finding SET with_sessions = FALSE"
        " WHERE snapshot_id IS NULL AND finding_level <> 'section_clo'"
    )
    op.execute(
        "ALTER TABLE finding ADD CONSTRAINT ck_finding_sessions CHECK ("
        " (snapshot_id IS NULL AND finding_level <> 'section_clo') = (with_sessions IS NOT NULL))"
    )


def downgrade() -> None:
    raise NotImplementedError("Production migrations are forward-only (database design §13).")
