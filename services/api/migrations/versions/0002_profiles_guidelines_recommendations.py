"""Profiles, versioned guidelines, recommendation audit, and feedback."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False, unique=True, index=True),
        sa.Column("birth_year", sa.Integer()),
        sa.Column("sex", sa.String(30)),
        sa.Column("jurisdiction", sa.String(20), nullable=False),
        sa.Column("allergies", sa.JSON(), nullable=False),
        sa.Column("dietary_restrictions", sa.JSON(), nullable=False),
        sa.Column("taste_preferences", sa.JSON(), nullable=False),
        sa.Column("goals", sa.JSON(), nullable=False),
        sa.Column("consent_version", sa.String(30), nullable=False),
        sa.Column("consented_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "guidelines",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("jurisdiction", sa.String(20), nullable=False, index=True),
        sa.Column("source", sa.String(200), nullable=False),
        sa.Column("version", sa.String(80), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date()),
        sa.Column("development_fixture", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("code", "version"),
    )
    op.create_table(
        "guideline_values",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("guideline_id", sa.String(36), sa.ForeignKey("guidelines.id"), nullable=False),
        sa.Column("nutrient_code", sa.String(60), nullable=False),
        sa.Column("amount", sa.Numeric(14, 6), nullable=False),
        sa.Column("unit", sa.String(12), nullable=False),
        sa.Column("target_type", sa.String(20), nullable=False),
        sa.Column("age_min", sa.Integer()),
        sa.Column("age_max", sa.Integer()),
        sa.Column("sex", sa.String(30)),
        sa.Column("life_stage", sa.String(40)),
    )
    op.create_table(
        "recommendations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False, index=True),
        sa.Column("guideline_version", sa.String(80), nullable=False),
        sa.Column("calculation_version", sa.String(30), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "recommendation_feedback",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("recommendation_id", sa.String(36), sa.ForeignKey("recommendations.id")),
        sa.Column("user_id", sa.String(36), nullable=False, index=True),
        sa.Column("food_id", sa.String(36), sa.ForeignKey("foods.id")),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("amount_g", sa.Numeric(10, 3)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for table in (
        "recommendation_feedback",
        "recommendations",
        "guideline_values",
        "guidelines",
        "profiles",
    ):
        op.drop_table(table)
