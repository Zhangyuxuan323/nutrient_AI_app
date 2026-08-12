"""Relational image scan confirmation and correction records."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("scan_jobs", sa.Column("image_deleted_at", sa.DateTime(timezone=True)))
    op.create_table(
        "scan_confirmations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "scan_job_id", sa.String(36), sa.ForeignKey("scan_jobs.id"), nullable=False, unique=True
        ),
        sa.Column("selected_food_id", sa.String(36), sa.ForeignKey("foods.id"), nullable=False),
        sa.Column("suggested_food_id", sa.String(36), sa.ForeignKey("foods.id")),
        sa.Column(
            "meal_item_id",
            sa.String(36),
            sa.ForeignKey("meal_items.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("portion_g", sa.Numeric(10, 3), nullable=False),
        sa.Column("identity_corrected", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("scan_confirmations")
    op.drop_column("scan_jobs", "image_deleted_at")
