"""Auditable meal item correction and soft deletion."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("meal_items", sa.Column("deleted_at", sa.DateTime(timezone=True)))
    op.create_table(
        "meal_item_revisions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("meal_item_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("previous_mass_g", sa.Numeric(10, 3), nullable=False),
        sa.Column("new_mass_g", sa.Numeric(10, 3)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_meal_item_revisions_meal_item_id", "meal_item_revisions", ["meal_item_id"])
    op.create_index("ix_meal_item_revisions_user_id", "meal_item_revisions", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_meal_item_revisions_user_id", table_name="meal_item_revisions")
    op.drop_index("ix_meal_item_revisions_meal_item_id", table_name="meal_item_revisions")
    op.drop_table("meal_item_revisions")
    op.drop_column("meal_items", "deleted_at")