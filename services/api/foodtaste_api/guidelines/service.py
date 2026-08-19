import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from foodtaste_api.models import Guideline, GuidelineValue, Profile
from foodtaste_api.nutrition.calculations import NutrientGap, NutrientState

FIXTURE_PATH = Path(__file__).parents[4] / "data" / "fixtures" / "guidelines.development.json"


class GuidelineValueImport(BaseModel):
    nutrient_code: str = Field(min_length=1, max_length=60)
    amount: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=12)
    target_type: Literal["minimum", "maximum"]
    age_min: int | None = Field(default=None, ge=0, le=130)
    age_max: int | None = Field(default=None, ge=0, le=130)
    sex: str | None = Field(default=None, max_length=30)
    life_stage: str | None = Field(default=None, max_length=40)


class GuidelineImport(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)
    jurisdiction: str = Field(min_length=2, max_length=20)
    source: str = Field(min_length=1, max_length=200)
    version: str = Field(min_length=1, max_length=80)
    effective_from: date
    effective_to: date | None = None
    development_fixture: bool = False
    values: list[GuidelineValueImport] = Field(min_length=1)


@dataclass(frozen=True)
class NutritionTarget:
    nutrient_code: str
    amount: Decimal
    unit: str
    target_type: str
    guideline_code: str
    guideline_version: str
    development_fixture: bool


def ensure_development_guideline(session: Session) -> None:
    payload = GuidelineImport.model_validate(json.loads(FIXTURE_PATH.read_text()))
    import_guideline(session, payload, development_fixture=True)


def import_guideline(
    session: Session,
    payload: GuidelineImport,
    *,
    development_fixture: bool | None = None,
) -> Guideline:
    existing = session.scalar(
        select(Guideline).where(
            Guideline.code == payload.code, Guideline.version == payload.version
        )
    )
    if existing:
        return existing
    guideline = Guideline(
        code=payload.code,
        name=payload.name,
        jurisdiction=payload.jurisdiction,
        source=payload.source,
        version=payload.version,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        development_fixture=(
            payload.development_fixture
            if development_fixture is None
            else development_fixture
        ),
    )
    guideline.values.extend(
        GuidelineValue(
            nutrient_code=value.nutrient_code,
            amount=value.amount,
            unit=value.unit,
            target_type=value.target_type,
            age_min=value.age_min,
            age_max=value.age_max,
            sex=value.sex,
            life_stage=value.life_stage,
        )
        for value in payload.values
    )
    session.add(guideline)
    session.commit()
    return guideline


def targets_for_profile(session: Session, profile: Profile, on_date: date) -> list[NutritionTarget]:
    ensure_development_guideline(session)
    guideline = session.scalar(
        select(Guideline)
        .options(selectinload(Guideline.values))
        .where(
            Guideline.jurisdiction == profile.jurisdiction,
            Guideline.effective_from <= on_date,
        )
        .order_by(Guideline.effective_from.desc())
    )
    if guideline is None:
        return []
    age = on_date.year - profile.birth_year if profile.birth_year else None
    values = [
        value
        for value in guideline.values
        if (value.age_min is None or age is None or age >= value.age_min)
        and (value.age_max is None or age is None or age <= value.age_max)
        and (value.sex is None or value.sex == profile.sex)
    ]
    return [
        NutritionTarget(
            value.nutrient_code,
            value.amount,
            value.unit,
            value.target_type,
            guideline.code,
            guideline.version,
            guideline.development_fixture,
        )
        for value in values
    ]


def evaluate_target(target: NutritionTarget, consumed: Decimal | None) -> NutrientGap:
    if consumed is None:
        return NutrientGap(
            target.nutrient_code, target.amount, None, None, target.unit, NutrientState.UNKNOWN
        )
    gap = target.amount - consumed
    if target.target_type == "minimum":
        state = NutrientState.DEFICIT if gap > 0 else NutrientState.WITHIN_TARGET
    elif target.target_type == "maximum":
        state = NutrientState.EXCESS if gap < 0 else NutrientState.WITHIN_TARGET
    else:
        state = NutrientState.UNKNOWN
    return NutrientGap(target.nutrient_code, target.amount, consumed, gap, target.unit, state)
