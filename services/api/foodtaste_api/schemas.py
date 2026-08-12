from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class IdentifierInput(BaseModel):
    scheme: str = Field(pattern="^(ean_13|ean_8|upc_a|upc_e|qr|data_matrix|gs1)$")
    value: str = Field(min_length=1, max_length=160)
    raw_value: str = Field(min_length=1, max_length=300)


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


class NutritionTotal(BaseModel):
    code: str
    amount: Decimal | None
    unit: str


class DailySummary(BaseModel):
    user_id: str
    consumed_on: date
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
        normalized = {value.strip().lower() for value in values if value.strip()}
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
