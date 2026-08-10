from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from foodtaste_api.database import Base, SessionFactory
from foodtaste_api.food_resolution.service import FoodNotFoundError, FoodResolver
from foodtaste_api.models import Food, Meal, MealItem
from foodtaste_api.nutrition.calculations import CALCULATION_VERSION, amount_consumed
from foodtaste_api.providers.fixtures import FixtureProductProvider
from foodtaste_api.schemas import (
    DailySummary,
    FoodResponse,
    IdentifierInput,
    MealItemInput,
    MealItemResponse,
    NutrientValue,
    NutritionTotal,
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


def create_app(session_factory: sessionmaker[Session] = SessionFactory) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):  # type: ignore[no-untyped-def]
        Base.metadata.create_all(session_factory.kw["bind"])
        yield

    app = FastAPI(title="FoodTaste AI Nutritionist API", version="0.1.0", lifespan=lifespan)
    app.state.session_factory = session_factory
    resolver = FoodResolver([FixtureProductProvider()])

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

    return app


app = create_app()
