import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from foodtaste_api.database import Base


def new_id() -> str:
    return str(uuid.uuid4())


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    version: Mapped[str] = mapped_column(String(80))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class Food(Base):
    __tablename__ = "foods"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200))
    brand: Mapped[str | None] = mapped_column(String(160))
    food_type: Mapped[str] = mapped_column(String(40), default="packaged")
    allergens: Mapped[list[str]] = mapped_column(JSON, default=list)
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))
    source_record_id: Mapped[str] = mapped_column(String(160))
    raw_payload: Mapped[dict[str, object] | None] = mapped_column(JSON)
    source: Mapped[DataSource] = relationship()
    nutrients: Mapped[list["FoodNutrient"]] = relationship(
        back_populates="food", cascade="all, delete-orphan"
    )
    identifiers: Mapped[list["ProductIdentifier"]] = relationship(
        back_populates="food", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("source_id", "source_record_id"),)


class FoodNutrient(Base):
    __tablename__ = "food_nutrients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    food_id: Mapped[str] = mapped_column(ForeignKey("foods.id"))
    nutrient_code: Mapped[str] = mapped_column(String(60))
    amount_per_100g: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    unit: Mapped[str] = mapped_column(String(12))
    measurement_basis: Mapped[str] = mapped_column(String(20), default="per_100g")
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    food: Mapped[Food] = relationship(back_populates="nutrients")

    __table_args__ = (UniqueConstraint("food_id", "nutrient_code"),)


class ProductIdentifier(Base):
    __tablename__ = "product_identifiers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    food_id: Mapped[str] = mapped_column(ForeignKey("foods.id"))
    scheme: Mapped[str] = mapped_column(String(30))
    value: Mapped[str] = mapped_column(String(160))
    raw_value: Mapped[str] = mapped_column(String(300))
    food: Mapped[Food] = relationship(back_populates="identifiers")

    __table_args__ = (UniqueConstraint("scheme", "value"),)


class Meal(Base):
    __tablename__ = "meals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    consumed_on: Mapped[date] = mapped_column(Date, index=True)
    items: Mapped[list["MealItem"]] = relationship(back_populates="meal")

    __table_args__ = (UniqueConstraint("user_id", "consumed_on"),)


class MealItem(Base):
    __tablename__ = "meal_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meal_id: Mapped[str] = mapped_column(ForeignKey("meals.id"))
    food_id: Mapped[str] = mapped_column(ForeignKey("foods.id"))
    consumed_mass_g: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    idempotency_key: Mapped[str] = mapped_column(String(100), unique=True)
    calculation_version: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    meal: Mapped[Meal] = relationship(back_populates="items")
    food: Mapped[Food] = relationship()
