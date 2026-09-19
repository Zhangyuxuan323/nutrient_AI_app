import asyncio
import logging
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, cast
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile, status
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from foodtaste_api.auth.service import (
    decode_access_token,
    hash_password,
    issue_access_token,
    normalize_email,
    verify_password,
)
from foodtaste_api.config import get_settings
from foodtaste_api.database import Base, SessionFactory
from foodtaste_api.food_catalog.fixtures import ensure_development_food_catalog
from foodtaste_api.food_resolution.service import FoodNotFoundError, FoodResolver
from foodtaste_api.guidelines.service import evaluate_target, targets_for_profile
from foodtaste_api.models import (
    Food,
    Meal,
    MealItem,
    MealItemRevision,
    PortionBenchmark,
    ProductBatch,
    Profile,
    RecommendationFeedback,
    RecommendationRecord,
    ScanConfirmation,
    ScanJob,
    TraceEvent,
    User,
    now_utc,
)
from foodtaste_api.nutrition.calculations import (
    CALCULATION_VERSION,
    NutrientGap,
    amount_consumed,
)
from foodtaste_api.portioning.benchmark import evaluate_observation, summarize_observations
from foodtaste_api.privacy.service import delete_account_data, export_account_data
from foodtaste_api.produce.resolution import (
    ProductNotResolvedError,
    ResolvedProduct,
    ScanContext,
    resolve_scanned_identifier,
)
from foodtaste_api.providers.base import ProductProvider
from foodtaste_api.providers.fixtures import FixtureProductProvider
from foodtaste_api.providers.open_food_facts import OpenFoodFactsProvider
from foodtaste_api.recommendations.engine import CandidateFood, NutrientNeed, rank_candidates
from foodtaste_api.scanning.purge import run_image_purge_loop
from foodtaste_api.scanning.retry import RetryingRecognitionProvider, attempts_fit_budget
from foodtaste_api.scanning.storage import LocalObjectStorage, ObjectStorage
from foodtaste_api.scanning.vision import (
    FixtureFoodRecognitionProvider,
    FoodRecognitionProvider,
    GeminiFoodRecognitionProvider,
    HuggingFaceFoodRecognitionProvider,
)
from foodtaste_api.schemas import (
    AuthCredentials,
    AuthTokenResponse,
    DailySummary,
    FeedbackInput,
    FeedbackResponse,
    FoodResponse,
    IdentifierInput,
    MealItemDetail,
    MealItemInput,
    MealItemResponse,
    MealItemUpdate,
    NutrientGapResponse,
    NutrientValue,
    NutritionPreviewResponse,
    NutritionStateResponse,
    NutritionTargetResponse,
    NutritionTotal,
    PortionBenchmarkInput,
    PortionBenchmarkReport,
    PortionBenchmarkResponse,
    ProductBatchTraceResponse,
    ProfileInput,
    ProfileResponse,
    RecommendationItemResponse,
    RecommendationReasonResponse,
    RecommendationResponse,
    ResolvedProductResponse,
    ScanConfirmationInput,
    ScanConfirmationResponse,
    ScanContextResponse,
    ScanJobResponse,
    TasteMetricResponse,
    TasteProfileResponse,
    TasteRankingEntry,
    TasteRankingResponse,
    TasteScoreResponse,
    TasteStandardResponse,
    TraceEventResponse,
    WeeklyDaySummary,
    WeeklySummary,
)
from foodtaste_api.taste.profiles import build_profile
from foodtaste_api.taste.standard import (
    METRICS,
    STANDARD_TITLE_EN,
    STANDARD_TITLE_ZH,
    STANDARD_VERSION,
)
from foodtaste_api.taste.standard import metric as taste_metric

logger = logging.getLogger(__name__)


def recognition_failure_reason(error: Exception) -> str:
    """A short, safe explanation of why recognition failed.

    Must never include the request, which carries the provider API key as a
    query parameter, nor the image. Upstream status codes and the exception
    type are enough to separate a timeout from a bad key from a quota refusal.
    """
    if isinstance(error, httpx.TimeoutException):
        return "The recognition model did not respond within the time limit."
    if isinstance(error, httpx.HTTPStatusError):
        status_code = error.response.status_code
        if status_code == 429:
            return "The recognition model refused the request: rate limit or quota exhausted."
        if status_code in {401, 403}:
            return "The recognition model rejected the credentials for this deployment."
        if status_code == 404:
            return "The configured recognition model does not exist or is no longer served."
        return f"The recognition model returned HTTP {status_code}."
    if isinstance(error, httpx.HTTPError):
        return "The recognition model could not be reached."
    return f"Recognition failed with {type(error).__name__}."


def food_response(food: Food) -> FoodResponse:
    return FoodResponse(
        id=food.id,
        name=food.name,
        brand=food.brand,
        allergens=food.allergens,
        diet_tags=food.diet_tags,
        taste_attributes=food.taste_attributes,
        texture_attributes=food.texture_attributes,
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


def scan_context_response(context: ScanContext) -> ScanContextResponse:
    return ScanContextResponse(
        identifier_kind=context.identifier_kind,
        net_weight_g=context.net_weight_g,
        weight_confirmed=context.weight_confirmed,
        price_cents=context.price_cents,
        lot_code=context.lot_code,
        best_before=context.best_before,
        organic=context.organic,
        plu_description=context.plu_description,
        in_store_item_code=context.in_store_item_code,
        notes=list(context.notes),
    )


def resolved_product_response(resolved: ResolvedProduct) -> ResolvedProductResponse:
    return ResolvedProductResponse(
        food=food_response(resolved.food),
        context=scan_context_response(resolved.context),
        suggested_portion_g=resolved.suggested_portion_g,
        suggested_portion_label=resolved.suggested_portion_label,
    )


def taste_profile_response(food: Food) -> TasteProfileResponse:
    profile = build_profile(food)
    return TasteProfileResponse(
        food_id=profile.food_id,
        food_name=profile.food_name,
        standard_version=profile.standard_version,
        panel_version=profile.panel_version,
        coverage=round(profile.coverage, 3),
        scores=[
            TasteScoreResponse(
                key=score.metric.key,
                ordinal=score.metric.ordinal,
                name_en=score.metric.name_en,
                name_zh=score.metric.name_zh,
                group=score.metric.group,
                score=score.score,
                assessment=score.assessment,
                anchor_zero=score.metric.anchor_zero,
                anchor_hundred=score.metric.anchor_hundred,
                basis=score.basis,
            )
            for score in profile.scores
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
                if item.deleted_at is not None:
                    continue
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
    recognition_provider: FoodRecognitionProvider | None = None,
) -> FastAPI:
    settings = get_settings()
    storage = object_storage or LocalObjectStorage()

    @asynccontextmanager
    async def lifespan(_: FastAPI):  # type: ignore[no-untyped-def]
        bind = session_factory.kw["bind"]
        if bind.dialect.name == "sqlite":
            Base.metadata.create_all(bind)
        purge_task: asyncio.Task[None] | None = None
        if bind.dialect.name != "sqlite":
            purge_task = asyncio.create_task(
                run_image_purge_loop(
                    session_factory,
                    storage,
                    retention_hours=settings.image_retention_hours,
                    interval_seconds=settings.image_purge_interval_seconds,
                )
            )
        try:
            yield
        finally:
            if purge_task is not None:
                purge_task.cancel()
                try:
                    await purge_task
                except asyncio.CancelledError:
                    pass

    app = FastAPI(title="FoodTaste AI Nutritionist API", version="0.1.0", lifespan=lifespan)
    if settings.environment == "development":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:8081", "http://localhost:19006"],
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )
    app.state.session_factory = session_factory
    providers: list[ProductProvider] = [FixtureProductProvider()]
    if settings.open_food_facts_enabled:
        providers.append(OpenFoodFactsProvider(timeout_seconds=settings.provider_timeout_seconds))
    resolver = FoodResolver(providers)
    vision_provider = recognition_provider or (
        HuggingFaceFoodRecognitionProvider(
            token=settings.huggingface_token or "",
            model=settings.huggingface_vision_model,
            timeout_seconds=settings.vision_timeout_seconds,
        )
        if settings.vision_provider == "huggingface"
        else (
            GeminiFoodRecognitionProvider(
                api_key=settings.gemini_api_key or "",
                model=settings.gemini_vision_model,
                timeout_seconds=settings.vision_timeout_seconds,
            )
            if settings.vision_provider == "gemini"
            else FixtureFoodRecognitionProvider()
        )
    )

    if not attempts_fit_budget(
        settings.vision_max_attempts,
        settings.vision_timeout_seconds,
        settings.vision_retry_backoff_seconds,
        settings.vision_budget_seconds,
    ):
        raise ValueError(
            "Vision retry settings exceed the recognition budget: "
            f"{settings.vision_max_attempts} attempts of "
            f"{settings.vision_timeout_seconds}s with "
            f"{settings.vision_retry_backoff_seconds}s backoff cannot fit "
            f"{settings.vision_budget_seconds}s. The mobile client gives up first."
        )
    vision_provider = RetryingRecognitionProvider(
        vision_provider,
        max_attempts=settings.vision_max_attempts,
        backoff_seconds=settings.vision_retry_backoff_seconds,
    )

    def session_dependency(request: Request):  # type: ignore[no-untyped-def]
        with request.app.state.session_factory() as session:
            yield session

    SessionDependency = Annotated[Session, Depends(session_dependency)]
    bearer = HTTPBearer(auto_error=False)

    def authenticated_user_id(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> str:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Authentication required")
        user_id = decode_access_token(credentials.credentials, settings)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid or expired access token")
        with request.app.state.session_factory() as session:
            if session.get(User, user_id) is None:
                raise HTTPException(status_code=401, detail="Account not found")
        return user_id

    CurrentUserId = Annotated[str, Depends(authenticated_user_id)]

    def require_owner(current_user_id: str, requested_user_id: str) -> None:
        if current_user_id != requested_user_id:
            raise HTTPException(status_code=403, detail="This resource belongs to another account")

    def require_owned_scan(session: Session, scan_id: str, current_user_id: str) -> ScanJob:
        job = session.get(ScanJob, scan_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Scan not found")
        require_owner(current_user_id, job.user_id)
        return job

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/api/v1/auth/register",
        response_model=AuthTokenResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def register(payload: AuthCredentials, session: SessionDependency) -> AuthTokenResponse:
        email = normalize_email(payload.email)
        if session.scalar(select(User).where(User.email == email)) is not None:
            raise HTTPException(status_code=409, detail="An account already uses this email")
        user = User(email=email, password_hash=hash_password(payload.password))
        session.add(user)
        session.commit()
        token, expires_in = issue_access_token(user, settings)
        return AuthTokenResponse(
            access_token=token,
            user_id=user.id,
            expires_in_seconds=expires_in,
        )

    @app.post("/api/v1/auth/login", response_model=AuthTokenResponse)
    def login(payload: AuthCredentials, session: SessionDependency) -> AuthTokenResponse:
        user = session.scalar(select(User).where(User.email == normalize_email(payload.email)))
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Email or password is incorrect")
        token, expires_in = issue_access_token(user, settings)
        return AuthTokenResponse(
            access_token=token,
            user_id=user.id,
            expires_in_seconds=expires_in,
        )

    @app.get("/api/v1/account/export")
    def export_account(
        session: SessionDependency, current_user_id: CurrentUserId
    ) -> dict[str, object]:
        user = session.get(User, current_user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Account not found")
        return cast(dict[str, object], jsonable_encoder(export_account_data(session, user)))

    @app.delete("/api/v1/account", status_code=status.HTTP_204_NO_CONTENT)
    def delete_account(session: SessionDependency, current_user_id: CurrentUserId) -> None:
        user = session.get(User, current_user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Account not found")
        delete_account_data(session, storage, user)

    @app.post("/api/v1/foods/resolve", response_model=FoodResponse)
    def resolve_food(payload: IdentifierInput, session: SessionDependency) -> FoodResponse:
        """Resolve an identifier to a food. Kept for clients that only want the food."""
        try:
            return food_response(
                resolve_scanned_identifier(
                    session, resolver, payload.scheme, payload.value, payload.raw_value
                ).food
            )
        except ProductNotResolvedError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        except FoodNotFoundError as error:
            raise HTTPException(status_code=404, detail="Product not found") from error

    @app.post("/api/v1/scans/identifier", response_model=ResolvedProductResponse)
    def resolve_identifier(
        payload: IdentifierInput, session: SessionDependency
    ) -> ResolvedProductResponse:
        """Resolve a scanned barcode or produce code, with everything it carried.

        Unlike `/foods/resolve` this returns the net weight and provenance the
        symbol supplied, so the client can offer a measured portion instead of
        asking for grams. A 404 body still carries that context.
        """
        ensure_development_food_catalog(session)
        try:
            resolved = resolve_scanned_identifier(
                session, resolver, payload.scheme, payload.value, payload.raw_value
            )
        except ProductNotResolvedError as error:
            raise HTTPException(
                status_code=404,
                detail={
                    "detail": str(error),
                    "hint": error.hint,
                    "context": (
                        scan_context_response(error.context).model_dump(mode="json")
                        if error.context is not None
                        else None
                    ),
                },
            ) from error
        except FoodNotFoundError as error:
            raise HTTPException(
                status_code=404,
                detail={
                    "detail": "No product record matched this barcode.",
                    "hint": "Search the catalog by name, or enter the produce code.",
                    "context": None,
                },
            ) from error
        return resolved_product_response(resolved)

    @app.get("/api/v1/taste/standard", response_model=TasteStandardResponse)
    def taste_standard() -> TasteStandardResponse:
        """The 21-metric taste and mouthfeel standard, with its anchors."""
        return TasteStandardResponse(
            version=STANDARD_VERSION,
            title_en=STANDARD_TITLE_EN,
            title_zh=STANDARD_TITLE_ZH,
            metrics=[
                TasteMetricResponse(
                    ordinal=metric.ordinal,
                    key=metric.key,
                    name_en=metric.name_en,
                    name_zh=metric.name_zh,
                    group=metric.group,
                    anchor_zero=metric.anchor_zero,
                    anchor_hundred=metric.anchor_hundred,
                    reading=metric.reading,
                    derived=metric.derived,
                    note=metric.note,
                )
                for metric in METRICS
            ],
        )

    @app.get(
        "/api/v1/taste/metrics/{metric_key}/ranking", response_model=TasteRankingResponse
    )
    def taste_metric_ranking(
        metric_key: str, session: SessionDependency, limit: int = 12
    ) -> TasteRankingResponse:
        """Where foods sit on one metric's scale, highest first.

        The full profile set is ~650 KB, which is not something to send a phone
        to render one axis. This returns only the foods scored on the requested
        metric, so the client can draw the scale without downloading the rest.
        """
        try:
            definition = taste_metric(metric_key)
        except KeyError as error:
            raise HTTPException(status_code=404, detail=f"No metric named {metric_key}") from error

        foods = ensure_development_food_catalog(session)
        scored: list[TasteRankingEntry] = []
        for food in foods:
            score = build_profile(food).by_key()[metric_key]
            if score.score is None:
                continue
            scored.append(
                TasteRankingEntry(
                    food_id=food.id,
                    food_name=food.name,
                    score=score.score,
                    assessment=score.assessment,
                )
            )
        scored.sort(key=lambda entry: entry.score, reverse=True)
        bounded = max(1, min(limit, 100))
        return TasteRankingResponse(
            metric=TasteMetricResponse(
                ordinal=definition.ordinal,
                key=definition.key,
                name_en=definition.name_en,
                name_zh=definition.name_zh,
                group=definition.group,
                anchor_zero=definition.anchor_zero,
                anchor_hundred=definition.anchor_hundred,
                reading=definition.reading,
                derived=definition.derived,
                note=definition.note,
            ),
            total_scored=len(scored),
            entries=scored[:bounded],
        )

    @app.get("/api/v1/taste/profiles", response_model=list[TasteProfileResponse])
    def taste_profiles(
        session: SessionDependency, limit: int = 200
    ) -> list[TasteProfileResponse]:
        """Every catalog food scored against the standard."""
        foods = ensure_development_food_catalog(session)
        return [taste_profile_response(food) for food in foods[: max(1, min(limit, 500))]]

    @app.get("/api/v1/foods/search", response_model=list[FoodResponse])
    def search_foods(query: str, session: SessionDependency) -> list[FoodResponse]:
        ensure_development_food_catalog(session)
        foods = session.scalars(
            select(Food)
            .options(selectinload(Food.nutrients), selectinload(Food.source))
            .where(func.lower(Food.name).contains(query.strip().lower()))
            .order_by(Food.name)
            .limit(20)
        ).all()
        return [food_response(food) for food in foods]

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

    @app.get("/api/v1/foods/{food_id}/taste-profile", response_model=TasteProfileResponse)
    def get_taste_profile(food_id: str, session: SessionDependency) -> TasteProfileResponse:
        food = session.scalar(
            select(Food).options(selectinload(Food.nutrients)).where(Food.id == food_id)
        )
        if food is None:
            raise HTTPException(status_code=404, detail="Food not found")
        return taste_profile_response(food)

    @app.get("/api/v1/foods/{food_id}/trace", response_model=list[ProductBatchTraceResponse])
    def get_food_trace(
        food_id: str, session: SessionDependency
    ) -> list[ProductBatchTraceResponse]:
        if session.get(Food, food_id) is None:
            raise HTTPException(status_code=404, detail="Food not found")
        batches = session.scalars(
            select(ProductBatch)
            .where(ProductBatch.food_id == food_id)
            .order_by(ProductBatch.created_at)
        ).all()
        return [
            ProductBatchTraceResponse(
                batch_id=batch.id,
                lot_code=batch.lot_code,
                best_before=batch.best_before,
                source=batch.source,
                events=[
                    TraceEventResponse(
                        event_type=event.event_type,
                        event_time=event.event_time,
                        location=event.location,
                        source=event.source,
                    )
                    for event in session.scalars(
                        select(TraceEvent)
                        .where(TraceEvent.batch_id == batch.id)
                        .order_by(TraceEvent.event_time)
                    )
                ],
            )
            for batch in batches
        ]

    @app.get(
        "/api/v1/foods/{food_id}/nutrition-preview",
        response_model=NutritionPreviewResponse,
    )
    def preview_food_nutrition(
        food_id: str,
        mass_g: Annotated[Decimal, Query(gt=0, le=10000)],
        session: SessionDependency,
    ) -> NutritionPreviewResponse:
        food = session.scalar(
            select(Food).options(selectinload(Food.nutrients)).where(Food.id == food_id)
        )
        if food is None:
            raise HTTPException(status_code=404, detail="Food not found")
        return NutritionPreviewResponse(
            food_id=food.id,
            consumed_mass_g=mass_g,
            nutrients=[
                NutritionTotal(
                    code=nutrient.nutrient_code,
                    amount=amount_consumed(nutrient.amount_per_100g, mass_g),
                    unit=nutrient.unit,
                )
                for nutrient in food.nutrients
            ],
            calculation_version=CALCULATION_VERSION,
        )

    def persist_meal_item(
        session: Session,
        *,
        user_id: str,
        food: Food,
        consumed_mass_g: Decimal,
        consumed_on: date,
        idempotency_key: str,
    ) -> MealItem:
        duplicate = session.scalar(
            select(MealItem).where(MealItem.idempotency_key == idempotency_key)
        )
        if duplicate:
            return duplicate
        meal = session.scalar(
            select(Meal).where(Meal.user_id == user_id, Meal.consumed_on == consumed_on)
        )
        if meal is None:
            meal = Meal(user_id=user_id, consumed_on=consumed_on)
            session.add(meal)
            session.flush()
        item = MealItem(
            meal=meal,
            food=food,
            consumed_mass_g=consumed_mass_g,
            idempotency_key=idempotency_key,
            calculation_version=CALCULATION_VERSION,
        )
        session.add(item)
        session.flush()
        return item

    def require_owned_meal_item(
        session: Session, meal_item_id: str, current_user_id: str
    ) -> MealItem:
        item = session.scalar(
            select(MealItem)
            .join(Meal)
            .options(selectinload(MealItem.meal), selectinload(MealItem.food))
            .where(MealItem.id == meal_item_id, Meal.user_id == current_user_id)
        )
        if item is None or item.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Meal item not found")
        return item

    @app.post(
        "/api/v1/meal-items", response_model=MealItemResponse, status_code=status.HTTP_201_CREATED
    )
    def add_meal_item(
        payload: MealItemInput, session: SessionDependency, current_user_id: CurrentUserId
    ) -> MealItem:
        require_owner(current_user_id, payload.user_id)
        food = session.get(Food, payload.food_id)
        if food is None:
            raise HTTPException(status_code=404, detail="Food not found")
        item = persist_meal_item(
            session,
            user_id=payload.user_id,
            food=food,
            consumed_mass_g=payload.consumed_mass_g,
            consumed_on=payload.consumed_on,
            idempotency_key=payload.idempotency_key,
        )
        session.commit()
        return item

    @app.get("/api/v1/meal-items", response_model=list[MealItemDetail])
    def list_meal_items(
        consumed_on: Annotated[date, Query(alias="date")],
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> list[MealItemDetail]:
        items = session.scalars(
            select(MealItem)
            .join(Meal)
            .options(selectinload(MealItem.meal), selectinload(MealItem.food))
            .where(
                Meal.user_id == current_user_id,
                Meal.consumed_on == consumed_on,
                MealItem.deleted_at.is_(None),
            )
            .order_by(MealItem.created_at)
        ).all()
        return [
            MealItemDetail(
                id=item.id,
                meal_id=item.meal_id,
                food_id=item.food_id,
                food_name=item.food.name,
                consumed_mass_g=item.consumed_mass_g,
                consumed_on=item.meal.consumed_on,
                calculation_version=item.calculation_version,
            )
            for item in items
        ]

    @app.patch("/api/v1/meal-items/{meal_item_id}", response_model=MealItemResponse)
    def update_meal_item(
        meal_item_id: str,
        payload: MealItemUpdate,
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> MealItem:
        item = require_owned_meal_item(session, meal_item_id, current_user_id)
        session.add(
            MealItemRevision(
                meal_item_id=item.id,
                user_id=current_user_id,
                action="mass_updated",
                previous_mass_g=item.consumed_mass_g,
                new_mass_g=payload.consumed_mass_g,
            )
        )
        item.consumed_mass_g = payload.consumed_mass_g
        session.commit()
        return item

    @app.delete("/api/v1/meal-items/{meal_item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_meal_item(
        meal_item_id: str,
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> None:
        item = require_owned_meal_item(session, meal_item_id, current_user_id)
        session.add(
            MealItemRevision(
                meal_item_id=item.id,
                user_id=current_user_id,
                action="deleted",
                previous_mass_g=item.consumed_mass_g,
                new_mass_g=None,
            )
        )
        item.deleted_at = now_utc()
        session.commit()

    def totals_for_day(session: Session, user_id: str, consumed_on: date) -> list[NutritionTotal]:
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
                if item.deleted_at is not None:
                    continue
                for nutrient in item.food.nutrients:
                    key = (nutrient.nutrient_code, nutrient.unit)
                    scaled = amount_consumed(nutrient.amount_per_100g, item.consumed_mass_g)
                    current = totals[key]
                    totals[key] = None if scaled is None or current is None else current + scaled
        return [
            NutritionTotal(code=code, amount=value, unit=unit)
            for (code, unit), value in sorted(totals.items())
        ]

    @app.get("/api/v1/nutrition/summary", response_model=DailySummary)
    def nutrition_summary(
        user_id: str,
        consumed_on: Annotated[date, Query(alias="date")],
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> DailySummary:
        require_owner(current_user_id, user_id)
        return DailySummary(
            user_id=user_id,
            consumed_on=consumed_on,
            totals=totals_for_day(session, user_id, consumed_on),
            calculation_version=CALCULATION_VERSION,
        )

    @app.get("/api/v1/nutrition/weekly-summary", response_model=WeeklySummary)
    def weekly_nutrition_summary(
        user_id: str,
        week_of: date,
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> WeeklySummary:
        require_owner(current_user_id, user_id)
        week_start = week_of - timedelta(days=week_of.weekday())
        days = [
            WeeklyDaySummary(
                consumed_on=week_start + timedelta(days=offset),
                totals=totals_for_day(session, user_id, week_start + timedelta(days=offset)),
            )
            for offset in range(7)
        ]
        weekly_totals: dict[tuple[str, str], Decimal | None] = {}
        for day in days:
            for nutrient in day.totals:
                key = (nutrient.code, nutrient.unit)
                current = weekly_totals.get(key, Decimal(0))
                weekly_totals[key] = (
                    None
                    if current is None or nutrient.amount is None
                    else current + nutrient.amount
                )
        return WeeklySummary(
            user_id=user_id,
            week_start=week_start,
            days=days,
            totals=[
                NutritionTotal(code=code, amount=amount, unit=unit)
                for (code, unit), amount in sorted(weekly_totals.items())
            ],
            calculation_version=CALCULATION_VERSION,
        )

    @app.put("/api/v1/profiles/{user_id}", response_model=ProfileResponse)
    def upsert_profile(
        user_id: str,
        payload: ProfileInput,
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> ProfileResponse:
        require_owner(current_user_id, user_id)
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
    def get_profile(
        user_id: str, session: SessionDependency, current_user_id: CurrentUserId
    ) -> ProfileResponse:
        require_owner(current_user_id, user_id)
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
        current_user_id: CurrentUserId,
        on_date: Annotated[date | None, Query()] = None,
    ) -> list[NutritionTargetResponse]:
        require_owner(current_user_id, user_id)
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
        current_user_id: CurrentUserId,
        consumed_on: Annotated[date, Query(alias="date")],
    ) -> NutritionStateResponse:
        require_owner(current_user_id, user_id)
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
        current_user_id: CurrentUserId,
        consumed_on: Annotated[date, Query(alias="date")],
    ) -> RecommendationResponse:
        require_owner(current_user_id, user_id)
        profile = require_profile(session, user_id)
        gaps, guideline_version = state_for_user(session, user_id, consumed_on)
        foods = session.scalars(select(Food).options(selectinload(Food.nutrients))).all()
        candidates = [
            CandidateFood(
                food.id,
                food.name,
                frozenset(food.allergens),
                {value.nutrient_code: value.amount_per_100g for value in food.nutrients},
                frozenset(food.diet_tags),
                frozenset(food.taste_attributes),
                frozenset(food.texture_attributes),
            )
            for food in foods
        ]
        ranked = rank_candidates(
            candidates,
            [NutrientNeed(gap.nutrient_code, gap.gap) for gap in gaps if gap.state == "deficit"],
            excluded_allergens=frozenset(profile.allergies),
            required_diet_tags=frozenset(profile.dietary_restrictions),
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
        payload: FeedbackInput, session: SessionDependency, current_user_id: CurrentUserId
    ) -> FeedbackResponse:
        require_owner(current_user_id, payload.user_id)
        if payload.recommendation_id is not None:
            recommendation = session.get(RecommendationRecord, payload.recommendation_id)
            if recommendation is None:
                raise HTTPException(status_code=404, detail="Recommendation not found")
            require_owner(current_user_id, recommendation.user_id)
        if payload.food_id is not None and session.get(Food, payload.food_id) is None:
            raise HTTPException(status_code=404, detail="Food not found")
        feedback = RecommendationFeedback(**payload.model_dump())
        session.add(feedback)
        session.commit()
        return FeedbackResponse(id=feedback.id, event_type=feedback.event_type)

    def scan_response(job: ScanJob) -> ScanJobResponse:
        return ScanJobResponse(
            id=job.id,
            status=job.status,
            recognition_provider=job.provider,
            **job.result,
        )

    @app.post(
        "/api/v1/scans/images",
        response_model=ScanJobResponse,
        status_code=status.HTTP_201_CREATED,
    )
    async def create_image_scan(
        user_id: str,
        session: SessionDependency,
        current_user_id: CurrentUserId,
        image: Annotated[UploadFile, File()],
    ) -> ScanJobResponse:
        require_owner(current_user_id, user_id)
        allowed_types = {"image/jpeg": ".jpg", "image/png": ".png"}
        extension = allowed_types.get(image.content_type or "")
        if extension is None:
            raise HTTPException(status_code=415, detail="Only JPEG and PNG images are supported")
        content = await image.read(10 * 1024 * 1024 + 1)
        if not content or len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Image must be between 1 byte and 10 MB")
        object_key = f"images/{uuid4()}{extension}"
        storage.put(object_key, content)
        catalog = ensure_development_food_catalog(session)
        foods_by_name = {food.name.lower(): food for food in catalog}
        try:
            result = vision_provider.recognize(content)
        except Exception as error:
            # The reason has to survive. Without it a failed scan is a bare 502
            # and the only way to learn why is shell access to the container,
            # which nobody debugging a tester's phone has.
            reason = recognition_failure_reason(error)
            logger.exception(
                "Food recognition failed",
                extra={"provider": vision_provider.name, "reason": reason},
            )
            job = ScanJob(
                user_id=user_id,
                scan_type="image",
                status="failed",
                object_key=object_key,
                provider=vision_provider.name,
                model_version="unknown",
                result={
                    "food_candidates": [],
                    "portion_g": None,
                    "portion_method": "user_required",
                    "confidence": "0",
                    "model_version": "unknown",
                    "warnings": ["Food recognition could not be completed.", reason],
                    "requires_confirmation": True,
                },
                requires_confirmation=True,
            )
            session.add(job)
            session.commit()
            raise HTTPException(
                status_code=502,
                detail={
                    "message": f"Food recognition could not be completed. {reason}",
                    "reason": reason,
                    "scan_job_id": job.id,
                },
            ) from error
        result_payload: dict[str, object] = {
            "food_candidates": [
                {
                    "label": candidate.label,
                    "confidence": str(candidate.confidence),
                    "food_id": (
                        candidate.food_id
                        or getattr(foods_by_name.get(candidate.label.lower()), "id", None)
                    ),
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
            provider=vision_provider.name,
            model_version=result.model_version,
            result=result_payload,
            requires_confirmation=True,
        )
        session.add(job)
        session.commit()
        return scan_response(job)

    @app.get("/api/v1/scans/{scan_id}", response_model=ScanJobResponse)
    def get_scan(
        scan_id: str, session: SessionDependency, current_user_id: CurrentUserId
    ) -> ScanJobResponse:
        job = require_owned_scan(session, scan_id, current_user_id)
        return scan_response(job)

    @app.post("/api/v1/scans/{scan_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
    def cancel_scan(
        scan_id: str, session: SessionDependency, current_user_id: CurrentUserId
    ) -> None:
        job = require_owned_scan(session, scan_id, current_user_id)
        if job.status != "awaiting_confirmation":
            raise HTTPException(status_code=409, detail="Scan cannot be cancelled")
        job.status = "cancelled"
        session.commit()

    @app.delete("/api/v1/scans/{scan_id}/image", status_code=status.HTTP_204_NO_CONTENT)
    def delete_scan_image(
        scan_id: str, session: SessionDependency, current_user_id: CurrentUserId
    ) -> None:
        job = require_owned_scan(session, scan_id, current_user_id)
        storage.delete(job.object_key)
        job.image_deleted_at = now_utc()
        session.commit()

    @app.post(
        "/api/v1/scans/{scan_id}/portion-benchmarks",
        response_model=PortionBenchmarkResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def create_portion_benchmark(
        scan_id: str,
        payload: PortionBenchmarkInput,
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> PortionBenchmarkResponse:
        require_owned_scan(session, scan_id, current_user_id)
        if session.get(Food, payload.food_id) is None:
            raise HTTPException(status_code=404, detail="Food not found")
        metrics = evaluate_observation(payload.estimated_mass_g, payload.actual_mass_g)
        benchmark = PortionBenchmark(
            scan_job_id=scan_id,
            **payload.model_dump(),
            absolute_error_g=metrics.absolute_error_g,
            absolute_percent_error=metrics.absolute_percent_error,
        )
        session.add(benchmark)
        session.commit()
        return PortionBenchmarkResponse.model_validate(benchmark, from_attributes=True)

    @app.get("/api/v1/portion-benchmarks/report", response_model=PortionBenchmarkReport)
    def portion_benchmark_report(
        session: SessionDependency,
        current_user_id: CurrentUserId,
        estimation_method: Annotated[str | None, Query()] = None,
    ) -> PortionBenchmarkReport:
        query = (
            select(PortionBenchmark)
            .join(ScanJob, PortionBenchmark.scan_job_id == ScanJob.id)
            .where(ScanJob.user_id == current_user_id)
        )
        if estimation_method is not None:
            query = query.where(PortionBenchmark.estimation_method == estimation_method)
        benchmarks = session.scalars(query).all()
        report = summarize_observations(
            [(item.estimated_mass_g, item.actual_mass_g) for item in benchmarks]
        )
        return PortionBenchmarkReport(
            sample_count=report.sample_count,
            mean_absolute_error_g=report.mean_absolute_error_g,
            mean_absolute_percent_error=report.mean_absolute_percent_error,
            estimation_method=estimation_method,
        )

    @app.post(
        "/api/v1/scans/{scan_id}/confirm",
        response_model=ScanConfirmationResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def confirm_image_scan(
        scan_id: str,
        payload: ScanConfirmationInput,
        session: SessionDependency,
        current_user_id: CurrentUserId,
    ) -> ScanConfirmationResponse:
        job = require_owned_scan(session, scan_id, current_user_id)
        if job.status != "awaiting_confirmation":
            raise HTTPException(status_code=409, detail="Scan is not awaiting confirmation")
        food = session.scalar(
            select(Food)
            .options(selectinload(Food.nutrients), selectinload(Food.source))
            .where(Food.id == payload.food_id)
        )
        if food is None:
            raise HTTPException(status_code=404, detail="Food not found")
        profile = session.scalar(select(Profile).where(Profile.user_id == job.user_id))
        if profile and set(profile.allergies) & set(food.allergens):
            raise HTTPException(status_code=409, detail="This food conflicts with a saved allergy")

        candidates = job.result.get("food_candidates", [])
        first_candidate = candidates[0] if isinstance(candidates, list) and candidates else None
        suggested_food_id = (
            first_candidate.get("food_id") if isinstance(first_candidate, dict) else None
        )
        meal_item = persist_meal_item(
            session,
            user_id=job.user_id,
            food=food,
            consumed_mass_g=payload.consumed_mass_g,
            consumed_on=payload.consumed_on,
            idempotency_key=payload.idempotency_key,
        )
        identity_corrected = suggested_food_id != food.id
        confirmation = ScanConfirmation(
            scan_job_id=job.id,
            selected_food_id=food.id,
            suggested_food_id=suggested_food_id,
            meal_item_id=meal_item.id,
            portion_g=payload.consumed_mass_g,
            identity_corrected=identity_corrected,
        )
        job.status = "confirmed"
        job.requires_confirmation = False
        session.add(confirmation)
        session.commit()
        return ScanConfirmationResponse(
            scan_job_id=job.id,
            status=job.status,
            food=food_response(food),
            meal_item=MealItemResponse.model_validate(meal_item, from_attributes=True),
            identity_corrected=identity_corrected,
        )

    return app


app = create_app()
