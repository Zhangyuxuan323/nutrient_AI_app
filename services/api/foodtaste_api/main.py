from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from foodtaste_api.config import get_settings
from foodtaste_api.database import Base, SessionFactory
from foodtaste_api.food_resolution.service import FoodNotFoundError, FoodResolver
from foodtaste_api.guidelines.service import evaluate_target, targets_for_profile
from foodtaste_api.models import (
    Food,
    Meal,
    MealItem,
    Profile,
    RecommendationFeedback,
    RecommendationRecord,
    ScanJob,
)
from foodtaste_api.nutrition.calculations import (
    CALCULATION_VERSION,
    NutrientGap,
    amount_consumed,
)
from foodtaste_api.providers.fixtures import FixtureProductProvider
from foodtaste_api.recommendations.engine import CandidateFood, NutrientNeed, rank_candidates
from foodtaste_api.scanning.storage import LocalObjectStorage, ObjectStorage
from foodtaste_api.scanning.vision import FixtureFoodRecognitionProvider
from foodtaste_api.schemas import (
    DailySummary,
    FeedbackInput,
    FeedbackResponse,
    FoodResponse,
    IdentifierInput,
    MealItemInput,
    MealItemResponse,
    NutrientGapResponse,
    NutrientValue,
    NutritionStateResponse,
    NutritionTargetResponse,
    NutritionTotal,
    ProfileInput,
    ProfileResponse,
    RecommendationItemResponse,
    RecommendationReasonResponse,
    RecommendationResponse,
    ScanJobResponse,
)


def food_response(food: Food) -> FoodResponse:
    return FoodResponse(
        id=food.id,
        name=food.name,
        brand=food.brand,
        allergens=food.allergens,
        source=food.source.name,
        source_version=food.source.version,
        source_record_id=food.source_record_id,
        nutrients=[
            NutrientValue(
                code=item.nutrient_code,
                amount=item.amount_per_100g,
                unit=item.unit,
                basis=item.measurement_basis,
            )
            for item in food.nutrients
        ],
    )


def nutrient_values_for_targets(
    meal: Meal | None, targets: list[NutritionTargetResponse]
) -> dict[str, Decimal | None]:
    values: dict[str, Decimal | None] = {}
    for target in targets:
        total: Decimal | None = Decimal(0)
        if meal:
            for item in meal.items:
                nutrient = next(
                    (
                        value
                        for value in item.food.nutrients
                        if value.nutrient_code == target.nutrient_code and value.unit == target.unit
                    ),
                    None,
                )
                if nutrient is None:
                    total = None
                    break
                scaled = amount_consumed(nutrient.amount_per_100g, item.consumed_mass_g)
                total = None if total is None or scaled is None else total + scaled
        values[target.nutrient_code] = total
    return values


def gap_response(gap: NutrientGap) -> NutrientGapResponse:
    return NutrientGapResponse(
        nutrient_code=gap.nutrient_code,
        target=gap.target,
        consumed=gap.consumed,
        gap=gap.gap,
        unit=gap.unit,
        state=gap.state.value,
        calculation_version=gap.calculation_version,
    )


def create_app(
    session_factory: sessionmaker[Session] = SessionFactory,
    object_storage: ObjectStorage | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):  # type: ignore[no-untyped-def]
        Base.metadata.create_all(session_factory.kw["bind"])
        yield

    app = FastAPI(title="FoodTaste AI Nutritionist API", version="0.1.0", lifespan=lifespan)
    if get_settings().environment == "development":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:8081", "http://localhost:19006"],
            allow_methods=["GET", "POST", "PUT", "OPTIONS"],
            allow_headers=["Content-Type"],
        )
    app.state.session_factory = session_factory
    resolver = FoodResolver([FixtureProductProvider()])
    storage = object_storage or LocalObjectStorage()
    vision_provider = FixtureFoodRecognitionProvider()

    def session_dependency(request: Request):  # type: ignore[no-untyped-def]
        with request.app.state.session_factory() as session:
            yield session

    SessionDependency = Annotated[Session, Depends(session_dependency)]

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/v1/foods/resolve", response_model=FoodResponse)
    def resolve_food(payload: IdentifierInput, session: SessionDependency) -> FoodResponse:
        try:
            return food_response(
                resolver.resolve(session, payload.scheme, payload.value, payload.raw_value)
            )
        except FoodNotFoundError as error:
            raise HTTPException(status_code=404, detail="Product not found") from error

    @app.get("/api/v1/foods/{food_id}", response_model=FoodResponse)
    def get_food(food_id: str, session: SessionDependency) -> FoodResponse:
        food = session.scalar(
            select(Food)
            .options(selectinload(Food.nutrients), selectinload(Food.source))
            .where(Food.id == food_id)
        )
        if food is None:
            raise HTTPException(status_code=404, detail="Food not found")
        return food_response(food)

    @app.post(
        "/api/v1/meal-items", response_model=MealItemResponse, status_code=status.HTTP_201_CREATED
    )
    def add_meal_item(payload: MealItemInput, session: SessionDependency) -> MealItem:
        duplicate = session.scalar(
            select(MealItem).where(MealItem.idempotency_key == payload.idempotency_key)
        )
        if duplicate:
            return duplicate
        food = session.get(Food, payload.food_id)
        if food is None:
            raise HTTPException(status_code=404, detail="Food not found")
        meal = session.scalar(
            select(Meal).where(
                Meal.user_id == payload.user_id, Meal.consumed_on == payload.consumed_on
            )
        )
        if meal is None:
            meal = Meal(user_id=payload.user_id, consumed_on=payload.consumed_on)
            session.add(meal)
            session.flush()
        item = MealItem(
            meal=meal,
            food=food,
            consumed_mass_g=payload.consumed_mass_g,
            idempotency_key=payload.idempotency_key,
            calculation_version=CALCULATION_VERSION,
        )
        session.add(item)
        session.commit()
        return item

    @app.get("/api/v1/nutrition/summary", response_model=DailySummary)
    def nutrition_summary(
        user_id: str,
        consumed_on: Annotated[date, Query(alias="date")],
        session: SessionDependency,
    ) -> DailySummary:
        meal = session.scalar(
            select(Meal)
            .options(
                selectinload(Meal.items).selectinload(MealItem.food).selectinload(Food.nutrients)
            )
            .where(Meal.user_id == user_id, Meal.consumed_on == consumed_on)
        )
        totals: dict[tuple[str, str], Decimal | None] = defaultdict(lambda: Decimal(0))
        if meal:
            for item in meal.items:
                for nutrient in item.food.nutrients:
                    key = (nutrient.nutrient_code, nutrient.unit)
                    scaled = amount_consumed(nutrient.amount_per_100g, item.consumed_mass_g)
                    current = totals[key]
                    totals[key] = None if scaled is None or current is None else current + scaled
        return DailySummary(
            user_id=user_id,
            consumed_on=consumed_on,
            totals=[
                NutritionTotal(code=code, amount=value, unit=unit)
                for (code, unit), value in totals.items()
            ],
            calculation_version=CALCULATION_VERSION,
        )

    @app.put("/api/v1/profiles/{user_id}", response_model=ProfileResponse)
    def upsert_profile(
        user_id: str, payload: ProfileInput, session: SessionDependency
    ) -> ProfileResponse:
        profile = session.scalar(select(Profile).where(Profile.user_id == user_id))
        if profile is None:
            profile = Profile(user_id=user_id, **payload.model_dump())
            session.add(profile)
        else:
            for key, value in payload.model_dump().items():
                setattr(profile, key, value)
        session.commit()
        return ProfileResponse(
            user_id=profile.user_id,
            birth_year=profile.birth_year,
            sex=profile.sex,
            jurisdiction=profile.jurisdiction,
            allergies=profile.allergies,
            dietary_restrictions=profile.dietary_restrictions,
            taste_preferences=profile.taste_preferences,
            goals=profile.goals,
            consent_version=profile.consent_version,
            consented_at=profile.consented_at,
        )

    @app.get("/api/v1/profiles/{user_id}", response_model=ProfileResponse)
    def get_profile(user_id: str, session: SessionDependency) -> ProfileResponse:
        profile = require_profile(session, user_id)
        return ProfileResponse(
            user_id=profile.user_id,
            birth_year=profile.birth_year,
            sex=profile.sex,
            jurisdiction=profile.jurisdiction,
            allergies=profile.allergies,
            dietary_restrictions=profile.dietary_restrictions,
            taste_preferences=profile.taste_preferences,
            goals=profile.goals,
            consent_version=profile.consent_version,
            consented_at=profile.consented_at,
        )

    def require_profile(session: Session, user_id: str) -> Profile:
        profile = session.scalar(select(Profile).where(Profile.user_id == user_id))
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        return profile

    @app.get(
        "/api/v1/profiles/{user_id}/nutrition-targets",
        response_model=list[NutritionTargetResponse],
    )
    def nutrition_targets(
        user_id: str,
        session: SessionDependency,
        on_date: Annotated[date | None, Query()] = None,
    ) -> list[NutritionTargetResponse]:
        profile = require_profile(session, user_id)
        target_date = on_date or date.today()
        return [
            NutritionTargetResponse(**target.__dict__)
            for target in targets_for_profile(session, profile, target_date)
        ]

    def state_for_user(
        session: Session, user_id: str, consumed_on: date
    ) -> tuple[list[NutrientGapResponse], str | None]:
        profile = require_profile(session, user_id)
        domain_targets = targets_for_profile(session, profile, consumed_on)
        targets = [NutritionTargetResponse(**target.__dict__) for target in domain_targets]
        meal = session.scalar(
            select(Meal)
            .options(
                selectinload(Meal.items).selectinload(MealItem.food).selectinload(Food.nutrients)
            )
            .where(Meal.user_id == user_id, Meal.consumed_on == consumed_on)
        )
        consumed = nutrient_values_for_targets(meal, targets)
        gaps = [
            gap_response(evaluate_target(target, consumed[target.nutrient_code]))
            for target in domain_targets
        ]
        version = domain_targets[0].guideline_version if domain_targets else None
        return gaps, version

    @app.get("/api/v1/nutrition/state", response_model=NutritionStateResponse)
    def nutrition_state(
        user_id: str,
        session: SessionDependency,
        consumed_on: Annotated[date, Query(alias="date")],
    ) -> NutritionStateResponse:
        gaps, guideline_version = state_for_user(session, user_id, consumed_on)
        return NutritionStateResponse(
            user_id=user_id,
            consumed_on=consumed_on,
            gaps=gaps,
            guideline_version=guideline_version,
        )

    @app.get("/api/v1/recommendations", response_model=RecommendationResponse)
    def recommendations(
        user_id: str,
        session: SessionDependency,
        consumed_on: Annotated[date, Query(alias="date")],
    ) -> RecommendationResponse:
        profile = require_profile(session, user_id)
        gaps, guideline_version = state_for_user(session, user_id, consumed_on)
        foods = session.scalars(select(Food).options(selectinload(Food.nutrients))).all()
        candidates = (
            []
            if profile.dietary_restrictions
            else [
                CandidateFood(
                    food.id,
                    food.name,
                    frozenset(food.allergens),
                    {value.nutrient_code: value.amount_per_100g for value in food.nutrients},
                )
                for food in foods
            ]
        )
        ranked = rank_candidates(
            candidates,
            [NutrientNeed(gap.nutrient_code, gap.gap) for gap in gaps if gap.state == "deficit"],
            excluded_allergens=frozenset(profile.allergies),
            preferred_tastes=frozenset(profile.taste_preferences),
        )
        items = [
            RecommendationItemResponse(
                food_id=item.food_id,
                name=item.name,
                score=item.score,
                reasons=[
                    RecommendationReasonResponse(**reason.__dict__) for reason in item.reasons
                ],
            )
            for item in ranked[:10]
        ]
        record = RecommendationRecord(
            user_id=user_id,
            guideline_version=guideline_version or "none",
            calculation_version=CALCULATION_VERSION,
            items=[item.model_dump(mode="json") for item in items],
        )
        session.add(record)
        session.commit()
        return RecommendationResponse(
            id=record.id,
            user_id=user_id,
            items=items,
            guideline_version=record.guideline_version,
            calculation_version=record.calculation_version,
        )

    @app.post(
        "/api/v1/recommendation-feedback",
        response_model=FeedbackResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def recommendation_feedback(
        payload: FeedbackInput, session: SessionDependency
    ) -> FeedbackResponse:
        feedback = RecommendationFeedback(**payload.model_dump())
        session.add(feedback)
        session.commit()
        return FeedbackResponse(id=feedback.id, event_type=feedback.event_type)

    def scan_response(job: ScanJob) -> ScanJobResponse:
        return ScanJobResponse(id=job.id, status=job.status, **job.result)

    @app.post(
        "/api/v1/scans/images",
        response_model=ScanJobResponse,
        status_code=status.HTTP_201_CREATED,
    )
    async def create_image_scan(
        user_id: str,
        session: SessionDependency,
        image: Annotated[UploadFile, File()],
    ) -> ScanJobResponse:
        allowed_types = {"image/jpeg": ".jpg", "image/png": ".png"}
        extension = allowed_types.get(image.content_type or "")
        if extension is None:
            raise HTTPException(status_code=415, detail="Only JPEG and PNG images are supported")
        content = await image.read(10 * 1024 * 1024 + 1)
        if not content or len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Image must be between 1 byte and 10 MB")
        object_key = f"images/{uuid4()}{extension}"
        storage.put(object_key, content)
        result = vision_provider.recognize(object_key)
        result_payload: dict[str, object] = {
            "food_candidates": [
                {
                    "label": candidate.label,
                    "confidence": str(candidate.confidence),
                    "food_id": candidate.food_id,
                }
                for candidate in result.food_candidates
            ],
            "portion_g": str(result.portion_g) if result.portion_g is not None else None,
            "portion_method": result.portion_method,
            "confidence": str(result.confidence),
            "model_version": result.model_version,
            "warnings": list(result.warnings),
            "requires_confirmation": result.requires_confirmation,
        }
        job = ScanJob(
            user_id=user_id,
            scan_type="image",
            status="awaiting_confirmation",
            object_key=object_key,
            provider="fixture",
            model_version=result.model_version,
            result=result_payload,
            requires_confirmation=True,
        )
        session.add(job)
        session.commit()
        return scan_response(job)

    @app.get("/api/v1/scans/{scan_id}", response_model=ScanJobResponse)
    def get_scan(scan_id: str, session: SessionDependency) -> ScanJobResponse:
        job = session.get(ScanJob, scan_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Scan not found")
        return scan_response(job)

    return app


app = create_app()
