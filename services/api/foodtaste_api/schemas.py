from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class AuthCredentials(BaseModel):
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=320)
    password: str = Field(min_length=12, max_length=128)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    expires_in_seconds: int


class IdentifierInput(BaseModel):
    scheme: str = Field(pattern="^(ean_13|ean_8|upc_a|upc_e|qr|data_matrix|gs1|plu)$")
    value: str = Field(min_length=1, max_length=160)
    raw_value: str = Field(min_length=1, max_length=300)


class ScanContextResponse(BaseModel):
    """What the scanned symbol carried besides product identity."""

    identifier_kind: str
    net_weight_g: Decimal | None = None
    weight_confirmed: bool = False
    price_cents: int | None = None
    lot_code: str | None = None
    best_before: str | None = None
    organic: bool | None = None
    plu_description: str | None = None
    in_store_item_code: str | None = None
    notes: list[str] = Field(default_factory=list)


class ResolvedProductResponse(BaseModel):
    food: "FoodResponse"
    context: ScanContextResponse
    suggested_portion_g: Decimal | None = None
    suggested_portion_label: str | None = None


class UnresolvedProductResponse(BaseModel):
    """A 404 body that still returns what the scan did establish."""

    detail: str
    hint: str
    context: ScanContextResponse | None = None


class TasteMetricResponse(BaseModel):
    ordinal: int
    key: str
    name_en: str
    name_zh: str
    group: str
    anchor_zero: str
    anchor_hundred: str
    reading: str
    derived: bool
    note: str | None = None


class TasteStandardResponse(BaseModel):
    version: str
    title_en: str
    title_zh: str
    metrics: list[TasteMetricResponse]


class TasteScoreResponse(BaseModel):
    key: str
    ordinal: int
    name_en: str
    name_zh: str
    group: str
    score: float | None
    assessment: str
    anchor_zero: str
    anchor_hundred: str
    basis: str | None = None


class TasteRankingEntry(BaseModel):
    food_id: str
    food_name: str
    score: float
    assessment: str


class TasteRankingResponse(BaseModel):
    """Foods placed along one metric's 0-100 scale, highest first."""

    metric: TasteMetricResponse
    total_scored: int
    entries: list[TasteRankingEntry]


class TasteProfileResponse(BaseModel):
    food_id: str
    food_name: str
    standard_version: str
    panel_version: str
    coverage: float
    scores: list[TasteScoreResponse]


class NutrientValue(BaseModel):
    code: str
    amount: Decimal | None
    unit: str
    basis: str


class FoodResponse(BaseModel):
    id: str
    name: str
    brand: str | None
    allergens: list[str]
    diet_tags: list[str]
    taste_attributes: list[str]
    texture_attributes: list[str]
    source: str
    source_version: str
    source_record_id: str
    nutrients: list[NutrientValue]


class MealItemInput(BaseModel):
    user_id: str
    food_id: str
    consumed_mass_g: Decimal = Field(gt=0, le=10000)
    consumed_on: date
    idempotency_key: str = Field(min_length=8, max_length=100)


class MealItemResponse(BaseModel):
    id: str
    meal_id: str
    food_id: str
    consumed_mass_g: Decimal
    calculation_version: str


class MealItemDetail(MealItemResponse):
    food_name: str
    consumed_on: date


class MealItemUpdate(BaseModel):
    consumed_mass_g: Decimal = Field(gt=0, le=10000)


class NutritionTotal(BaseModel):
    code: str
    amount: Decimal | None
    unit: str


class DailySummary(BaseModel):
    user_id: str
    consumed_on: date
    totals: list[NutritionTotal]
    calculation_version: str


class WeeklyDaySummary(BaseModel):
    consumed_on: date
    totals: list[NutritionTotal]


class WeeklySummary(BaseModel):
    user_id: str
    week_start: date
    days: list[WeeklyDaySummary]
    totals: list[NutritionTotal]
    calculation_version: str


class NutritionPreviewResponse(BaseModel):
    food_id: str
    consumed_mass_g: Decimal
    nutrients: list[NutritionTotal]
    calculation_version: str


class ProfileInput(BaseModel):
    birth_year: int | None = Field(default=None, ge=1900, le=2100)
    sex: str | None = Field(default=None, max_length=30)
    jurisdiction: str = Field(default="DEV", min_length=2, max_length=20)
    allergies: list[str] = Field(default_factory=list, max_length=50)
    dietary_restrictions: list[str] = Field(default_factory=list, max_length=50)
    taste_preferences: list[str] = Field(default_factory=list, max_length=50)
    goals: list[str] = Field(default_factory=list, max_length=50)
    consent_version: str = Field(min_length=1, max_length=30)

    @field_validator("allergies", "dietary_restrictions", "taste_preferences", "goals")
    @classmethod
    def normalize_terms(cls, values: list[str]) -> list[str]:
        normalized = {
            value.strip().lower().replace("-", "_").replace(" ", "_")
            for value in values
            if value.strip()
        }
        return sorted(normalized)


class ProfileResponse(ProfileInput):
    user_id: str
    consented_at: datetime


class NutritionTargetResponse(BaseModel):
    nutrient_code: str
    amount: Decimal
    unit: str
    target_type: str
    guideline_code: str
    guideline_version: str
    development_fixture: bool


class NutrientGapResponse(BaseModel):
    nutrient_code: str
    target: Decimal | None
    consumed: Decimal | None
    gap: Decimal | None
    unit: str
    state: str
    calculation_version: str


class NutritionStateResponse(BaseModel):
    user_id: str
    consumed_on: date
    gaps: list[NutrientGapResponse]
    guideline_version: str | None


class RecommendationReasonResponse(BaseModel):
    code: str
    message: str
    nutrient_code: str | None
    contribution_per_100g: Decimal | None


class RecommendationItemResponse(BaseModel):
    food_id: str
    name: str
    score: Decimal
    reasons: list[RecommendationReasonResponse]


class RecommendationResponse(BaseModel):
    id: str
    user_id: str
    items: list[RecommendationItemResponse]
    guideline_version: str
    calculation_version: str


class FeedbackInput(BaseModel):
    user_id: str
    recommendation_id: str | None = None
    food_id: str | None = None
    event_type: str = Field(pattern="^(displayed|selected|consumed|corrected|liked|disliked)$")
    amount_g: Decimal | None = Field(default=None, gt=0, le=10000)


class FeedbackResponse(BaseModel):
    id: str
    event_type: str


class VisionCandidateResponse(BaseModel):
    label: str
    confidence: Decimal
    food_id: str | None


class ScanJobResponse(BaseModel):
    id: str
    status: str
    food_candidates: list[VisionCandidateResponse]
    portion_g: Decimal | None
    portion_method: str
    confidence: Decimal
    recognition_provider: str
    model_version: str
    warnings: list[str]
    requires_confirmation: bool


class ScanConfirmationInput(BaseModel):
    food_id: str
    consumed_mass_g: Decimal = Field(gt=0, le=10000)
    consumed_on: date
    idempotency_key: str = Field(min_length=8, max_length=100)


class ScanConfirmationResponse(BaseModel):
    scan_job_id: str
    status: str
    food: FoodResponse
    meal_item: MealItemResponse
    identity_corrected: bool


class PortionBenchmarkInput(BaseModel):
    food_id: str
    actual_mass_g: Decimal = Field(gt=0, le=10000)
    estimated_mass_g: Decimal = Field(gt=0, le=10000)
    estimation_method: str = Field(
        pattern="^(depth|guided_multi_view|reference_object|serving_fallback)$"
    )
    confidence: Decimal = Field(ge=0, le=1)
    frame_count: int = Field(ge=1, le=100)
    has_reference_object: bool = False
    serving_label: str | None = Field(default=None, min_length=1, max_length=80)


class PortionBenchmarkResponse(PortionBenchmarkInput):
    id: str
    scan_job_id: str
    absolute_error_g: Decimal
    absolute_percent_error: Decimal
    research_only: bool = True


class PortionBenchmarkReport(BaseModel):
    sample_count: int
    mean_absolute_error_g: Decimal | None
    mean_absolute_percent_error: Decimal | None
    estimation_method: str | None
    research_only: bool = True


class TraceEventResponse(BaseModel):
    event_type: str
    event_time: datetime
    location: str | None
    source: str


class ProductBatchTraceResponse(BaseModel):
    batch_id: str
    lot_code: str
    best_before: date | None
    source: str
    events: list[TraceEventResponse]
