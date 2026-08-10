"""Canonical food, provenance, identifier, and meal ledger."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "data_sources",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("version", sa.String(80), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "foods",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("brand", sa.String(160)),
        sa.Column("food_type", sa.String(40), nullable=False),
        sa.Column("allergens", sa.JSON(), nullable=False),
        sa.Column("source_id", sa.String(36), sa.ForeignKey("data_sources.id"), nullable=False),
        sa.Column("source_record_id", sa.String(160), nullable=False),
        sa.Column("raw_payload", sa.JSON()),
        sa.UniqueConstraint("source_id", "source_record_id"),
    )
    op.create_table(
        "food_nutrients",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("food_id", sa.String(36), sa.ForeignKey("foods.id"), nullable=False),
        sa.Column("nutrient_code", sa.String(60), nullable=False),
        sa.Column("amount_per_100g", sa.Numeric(14, 6)),
        sa.Column("unit", sa.String(12), nullable=False),
        sa.Column("measurement_basis", sa.String(20), nullable=False),
        sa.Column("confidence", sa.Numeric(5, 4)),
        sa.UniqueConstraint("food_id", "nutrient_code"),
    )
    op.create_table(
        "product_identifiers",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("food_id", sa.String(36), sa.ForeignKey("foods.id"), nullable=False),
        sa.Column("scheme", sa.String(30), nullable=False),
        sa.Column("value", sa.String(160), nullable=False),
        sa.Column("raw_value", sa.String(300), nullable=False),
        sa.UniqueConstraint("scheme", "value"),
    )
    op.create_table(
        "meals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False, index=True),
        sa.Column("consumed_on", sa.Date(), nullable=False, index=True),
        sa.UniqueConstraint("user_id", "consumed_on"),
    )
    op.create_table(
        "meal_items",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("meal_id", sa.String(36), sa.ForeignKey("meals.id"), nullable=False),
        sa.Column("food_id", sa.String(36), sa.ForeignKey("foods.id"), nullable=False),
        sa.Column("consumed_mass_g", sa.Numeric(10, 3), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=False, unique=True),
        sa.Column("calculation_version", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    tables = (
        "meal_items",
        "meals",
        "product_identifiers",
        "food_nutrients",
        "foods",
        "data_sources",
    )
    for table in tables:
        op.drop_table(table)
