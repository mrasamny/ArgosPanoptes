"""Reference data: methodology M-1.0 and the institutional settings (database design §5.9).

The break-glass Administrator is created by the command-line tool at deployment,
never by a migration, so no credential is in the repository (database design §13).

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# Institutional defaults (SRS AC-07.3, BR-R11 – BR-R13; methodology M-1.0).
INSTITUTIONAL_SETTINGS = {
    "mean_target": "3.5000",
    "observation_threshold": "3.0000",
    "percentage_target": "75.0000",
    "diagnostic_difference_threshold": "0.5000",
    "low_n_threshold": "10.0000",
    "instrument_share_threshold": "50.0000",
    "course_share_threshold": "60.0000",
}


def upgrade() -> None:
    op.execute("SELECT last_revision_no FROM revision_clock WHERE id = 1 FOR UPDATE")
    op.execute("UPDATE revision_clock SET last_revision_no = last_revision_no + 1 WHERE id = 1")
    op.execute(
        "INSERT INTO revision (revision_no, recorded_at, actor_user_id, kind) "
        "SELECT last_revision_no, UTC_TIMESTAMP(6), NULL, 'reference_data' "
        "FROM revision_clock WHERE id = 1"
    )
    op.execute(
        "INSERT INTO methodology_version (code, approved_by_decision, effective_from_term_id, "
        "effective_from_seq, created_at) VALUES ('M-1.0', 'D-085', NULL, NULL, UTC_TIMESTAMP(6))"
    )
    for key, value in INSTITUTIONAL_SETTINGS.items():
        op.execute(
            "INSERT INTO setting_value (setting_key, scope_type, version_no, "
            "effective_from_term_id, effective_from_seq, revision_no, value) "
            f"SELECT '{key}', 'institution', 1, NULL, NULL, last_revision_no, {value} "
            "FROM revision_clock WHERE id = 1"
        )


def downgrade() -> None:
    raise NotImplementedError("Production migrations are forward-only (database design §13).")
