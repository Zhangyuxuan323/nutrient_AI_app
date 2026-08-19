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
    diet_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    taste_attributes: Mapped[list[str]] = mapped_column(JSON, default=list)
    texture_attributes: Mapped[list[str]] = mapped_column(JSON, default=list)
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
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    meal: Mapped[Meal] = relationship(back_populates="items")
    food: Mapped[Food] = relationship()


class MealItemRevision(Base):
    __tablename__ = "meal_item_revisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meal_item_id: Mapped[str] = mapped_column(String(36), index=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    action: Mapped[str] = mapped_column(String(20))
    previous_mass_g: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    new_mass_g: Mapped[Decimal | None] = mapped_column(Numeric(10, 3))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    birth_year: Mapped[int | None]
    sex: Mapped[str | None] = mapped_column(String(30))
    jurisdiction: Mapped[str] = mapped_column(String(20), default="DEV")
    allergies: Mapped[list[str]] = mapped_column(JSON, default=list)
    dietary_restrictions: Mapped[list[str]] = mapped_column(JSON, default=list)
    taste_preferences: Mapped[list[str]] = mapped_column(JSON, default=list)
    goals: Mapped[list[str]] = mapped_column(JSON, default=list)
    consent_version: Mapped[str] = mapped_column(String(30))
    consented_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class Guideline(Base):
    __tablename__ = "guidelines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    code: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(200))
    jurisdiction: Mapped[str] = mapped_column(String(20), index=True)
    source: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(80))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    development_fixture: Mapped[bool] = mapped_column(default=False)
    values: Mapped[list["GuidelineValue"]] = relationship(
        back_populates="guideline", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("code", "version"),)


class GuidelineValue(Base):
    __tablename__ = "guideline_values"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    guideline_id: Mapped[str] = mapped_column(ForeignKey("guidelines.id"))
    nutrient_code: Mapped[str] = mapped_column(String(60))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    unit: Mapped[str] = mapped_column(String(12))
    target_type: Mapped[str] = mapped_column(String(20))
    age_min: Mapped[int | None]
    age_max: Mapped[int | None]
    sex: Mapped[str | None] = mapped_column(String(30))
    life_stage: Mapped[str | None] = mapped_column(String(40))
    guideline: Mapped[Guideline] = relationship(back_populates="values")


class RecommendationRecord(Base):
    __tablename__ = "recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    guideline_version: Mapped[str] = mapped_column(String(80))
    calculation_version: Mapped[str] = mapped_column(String(30))
    items: Mapped[list[dict[str, object]]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class RecommendationFeedback(Base):
    __tablename__ = "recommendation_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    recommendation_id: Mapped[str | None] = mapped_column(ForeignKey("recommendations.id"))
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    food_id: Mapped[str | None] = mapped_column(ForeignKey("foods.id"))
    event_type: Mapped[str] = mapped_column(String(40))
    amount_g: Mapped[Decimal | None] = mapped_column(Numeric(10, 3))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class ScanJob(Base):
    __tablename__ = "scan_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    scan_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), index=True)
    object_key: Mapped[str] = mapped_column(String(300))
    provider: Mapped[str] = mapped_column(String(80))
    model_version: Mapped[str] = mapped_column(String(80))
    result: Mapped[dict[str, object]] = mapped_column(JSON)
    requires_confirmation: Mapped[bool] = mapped_column(default=True)
    image_deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class ScanConfirmation(Base):
    __tablename__ = "scan_confirmations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    scan_job_id: Mapped[str] = mapped_column(ForeignKey("scan_jobs.id"), unique=True)
    selected_food_id: Mapped[str] = mapped_column(ForeignKey("foods.id"))
    suggested_food_id: Mapped[str | None] = mapped_column(ForeignKey("foods.id"))
    meal_item_id: Mapped[str] = mapped_column(ForeignKey("meal_items.id"), unique=True)
    portion_g: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    identity_corrected: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class PortionBenchmark(Base):
    __tablename__ = "portion_benchmarks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    scan_job_id: Mapped[str] = mapped_column(ForeignKey("scan_jobs.id"), index=True)
    food_id: Mapped[str] = mapped_column(ForeignKey("foods.id"), index=True)
    actual_mass_g: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    estimated_mass_g: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    estimation_method: Mapped[str] = mapped_column(String(40), index=True)
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4))
    frame_count: Mapped[int]
    has_reference_object: Mapped[bool] = mapped_column(default=False)
    serving_label: Mapped[str | None] = mapped_column(String(80))
    absolute_error_g: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    absolute_percent_error: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class ProductBatch(Base):
    __tablename__ = "product_batches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    food_id: Mapped[str] = mapped_column(ForeignKey("foods.id"), index=True)
    lot_code: Mapped[str] = mapped_column(String(120), index=True)
    best_before: Mapped[date | None] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class TraceEvent(Base):
    __tablename__ = "trace_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    batch_id: Mapped[str] = mapped_column(ForeignKey("product_batches.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(60), index=True)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    location: Mapped[str | None] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(String(120))
    payload: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
