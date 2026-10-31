"""Immutable v1 input snapshots and experimental predictions."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_snapshots"
down_revision = None
branch_labels = None
depends_on = None

PROFILES = ("hardware_profiles", "model_artifacts", "runtime_profiles", "workload_profiles")


def columns():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("data", postgresql.JSONB(), nullable=False),
    ]


def upgrade():
    for table in PROFILES:
        op.create_table(table, *columns())
    op.create_table(
        "predictions",
        *columns(),
        sa.Column("comparison_id", sa.Uuid(), nullable=True),
        sa.Column("hardware_id", sa.Uuid(), sa.ForeignKey("hardware_profiles.id"), nullable=False),
        sa.Column("model_id", sa.Uuid(), sa.ForeignKey("model_artifacts.id"), nullable=False),
        sa.Column("runtime_id", sa.Uuid(), sa.ForeignKey("runtime_profiles.id"), nullable=False),
        sa.Column("workload_id", sa.Uuid(), sa.ForeignKey("workload_profiles.id"), nullable=False),
        sa.Column("estimator_version", sa.String(40), nullable=False),
        sa.Column("evidence_level", sa.String(20), nullable=False),
        sa.CheckConstraint(
            "evidence_level IN ('experimental', 'calibrated', 'measured')",
            name="prediction_evidence_level",
        ),
    )
    for name in ("comparison_id", "hardware_id", "model_id", "runtime_id", "workload_id"):
        op.create_index(f"ix_predictions_{name}", "predictions", [name])


def downgrade():
    op.drop_table("predictions")
    for table in reversed(PROFILES):
        op.drop_table(table)
