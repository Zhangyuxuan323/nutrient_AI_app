import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from foodtaste_api.models import Guideline, GuidelineValue, Profile
from foodtaste_api.nutrition.calculations import NutrientGap, NutrientState

FIXTURE_PATH = Path(__file__).parents[4] / "data" / "fixtures" / "guidelines.development.json"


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
    payload = json.loads(FIXTURE_PATH.read_text())
    existing = session.scalar(
        select(Guideline).where(
            Guideline.code == payload["code"], Guideline.version == payload["version"]
        )
    )
    if existing:
        return
    guideline = Guideline(
        code=payload["code"],
        name=payload["name"],
        jurisdiction=payload["jurisdiction"],
        source=payload["source"],
        version=payload["version"],
        effective_from=date.fromisoformat(payload["effective_from"]),
        development_fixture=True,
    )
    guideline.values.extend(
        GuidelineValue(
            nutrient_code=value["nutrient_code"],
            amount=Decimal(value["amount"]),
            unit=value["unit"],
            target_type=value["target_type"],
            age_min=value.get("age_min"),
            age_max=value.get("age_max"),
        )
        for value in payload["values"]
    )
    session.add(guideline)
    session.commit()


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
