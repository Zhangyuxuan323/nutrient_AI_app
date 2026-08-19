"""Research-only portion benchmark observations."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "portion_benchmarks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("scan_job_id", sa.String(36), sa.ForeignKey("scan_jobs.id"), nullable=False),
        sa.Column("food_id", sa.String(36), sa.ForeignKey("foods.id"), nullable=False),
        sa.Column("actual_mass_g", sa.Numeric(10, 3), nullable=False),
        sa.Column("estimated_mass_g", sa.Numeric(10, 3), nullable=False),
        sa.Column("estimation_method", sa.String(40), nullable=False),
        sa.Column("confidence", sa.Numeric(5, 4), nullable=False),
        sa.Column("frame_count", sa.Integer(), nullable=False),
        sa.Column("has_reference_object", sa.Boolean(), nullable=False),
        sa.Column("serving_label", sa.String(80)),
        sa.Column("absolute_error_g", sa.Numeric(10, 3), nullable=False),
        sa.Column("absolute_percent_error", sa.Numeric(12, 6), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_portion_benchmarks_scan_job_id", "portion_benchmarks", ["scan_job_id"])
    op.create_index("ix_portion_benchmarks_food_id", "portion_benchmarks", ["food_id"])
    op.create_index(
        "ix_portion_benchmarks_estimation_method", "portion_benchmarks", ["estimation_method"]
    )


def downgrade() -> None:
    op.drop_index("ix_portion_benchmarks_estimation_method", table_name="portion_benchmarks")
    op.drop_index("ix_portion_benchmarks_food_id", table_name="portion_benchmarks")
    op.drop_index("ix_portion_benchmarks_scan_job_id", table_name="portion_benchmarks")
    op.drop_table("portion_benchmarks")