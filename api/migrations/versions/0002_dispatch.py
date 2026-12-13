"""Dispatch queue and transaction lock."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    timestamp = sa.DateTime().with_variant(DATETIME(fsp=6), "mysql")
    worker = sa.String(255).with_variant(sa.String(255, collation="utf8mb4_bin"), "mysql")
    lock = op.create_table(
        "dispatch_lock", sa.Column("id", sa.Integer, primary_key=True, autoincrement=False)
    )
    op.bulk_insert(lock, [{"id": 1}])
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.String(255), nullable=False),
        sa.Column("location", sa.String(255), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("claimed_by", worker),
        sa.Column("last_worker_id", worker),
        sa.Column("last_failed_by", worker),
        sa.Column("last_fail_reason", sa.String(255)),
        sa.Column("lease_expires_at", timestamp),
        sa.Column("created_at", timestamp, nullable=False),
        sa.Column("available_at", timestamp, nullable=False),
        sa.Column("active_worker", worker, sa.Computed(
            "CASE WHEN status = 'CLAIMED' THEN claimed_by END"
        )),
    )
    op.create_index("ix_tasks_queue", "tasks", ["status", "available_at", "created_at"])
    op.create_index("uq_tasks_active_worker", "tasks", ["active_worker"], unique=True)


def downgrade() -> None:
    op.drop_table("tasks")
    op.drop_table("dispatch_lock")
