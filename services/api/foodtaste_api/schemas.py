from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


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
