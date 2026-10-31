"""Protect reproducibility by making snapshots append-only at the database boundary."""

from alembic import op

revision = "0002_snapshot_guards"
down_revision = "0001_snapshots"
branch_labels = None
depends_on = None

TABLES = (
    "hardware_profiles",
    "model_artifacts",
    "runtime_profiles",
    "workload_profiles",
    "predictions",
)


def upgrade():
    op.execute("""
        CREATE FUNCTION reject_snapshot_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Snapshots are append-only' USING ERRCODE = '55000';
        END;
        $$
    """)
    for table in TABLES:
        op.execute(f"""CREATE TRIGGER snapshot_append_only BEFORE UPDATE OR DELETE ON {table}
                       FOR EACH ROW EXECUTE FUNCTION reject_snapshot_mutation()""")
        op.execute(f"""CREATE TRIGGER snapshot_no_truncate BEFORE TRUNCATE ON {table}
                       FOR EACH STATEMENT EXECUTE FUNCTION reject_snapshot_mutation()""")


def downgrade():
    for table in TABLES:
        op.execute(f"DROP TRIGGER snapshot_append_only ON {table}")
        op.execute(f"DROP TRIGGER snapshot_no_truncate ON {table}")
    op.execute("DROP FUNCTION reject_snapshot_mutation()")
