"""Shift assistant history."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision = "0003"
down_revision = "0002"


def upgrade():
    timestamp = sa.DateTime().with_variant(DATETIME(fsp=6), "mysql")
    op.create_table(
        "assistant_log",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("created_at", timestamp, nullable=False),
        sa.Column("question", sa.String(1000), nullable=False),
        sa.Column("intent", sa.JSON, nullable=False),
        sa.Column("proposed_ids", sa.JSON, nullable=False),
        sa.Column("confirmed_ids", sa.JSON, nullable=False),
        sa.Column("confirmed_at", timestamp),
    )


def downgrade():
    op.drop_table("assistant_log")
