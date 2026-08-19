"""GS1/EPCIS-compatible product batches and trace events."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "product_batches",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("food_id", sa.String(36), sa.ForeignKey("foods.id"), nullable=False),
        sa.Column("lot_code", sa.String(120), nullable=False),
        sa.Column("best_before", sa.Date()),
        sa.Column("source", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_product_batches_food_id", "product_batches", ["food_id"])
    op.create_index("ix_product_batches_lot_code", "product_batches", ["lot_code"])
    op.create_table(
        "trace_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("batch_id", sa.String(36), sa.ForeignKey("product_batches.id"), nullable=False),
        sa.Column("event_type", sa.String(60), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location", sa.String(200)),
        sa.Column("source", sa.String(120), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_trace_events_batch_id", "trace_events", ["batch_id"])
    op.create_index("ix_trace_events_event_type", "trace_events", ["event_type"])
    op.create_index("ix_trace_events_event_time", "trace_events", ["event_time"])


def downgrade() -> None:
    op.drop_table("trace_events")
    op.drop_table("product_batches")