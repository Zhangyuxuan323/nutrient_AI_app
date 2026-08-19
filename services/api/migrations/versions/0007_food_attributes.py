"""Canonical dietary, taste, and texture food attributes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("foods", sa.Column("diet_tags", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column(
        "foods", sa.Column("taste_attributes", sa.JSON(), nullable=False, server_default="[]")
    )
    op.add_column(
        "foods", sa.Column("texture_attributes", sa.JSON(), nullable=False, server_default="[]")
    )


def downgrade() -> None:
    op.drop_column("foods", "texture_attributes")
    op.drop_column("foods", "taste_attributes")
    op.drop_column("foods", "diet_tags")