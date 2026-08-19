from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from foodtaste_api.models import (
    Meal,
    MealItem,
    MealItemRevision,
    PortionBenchmark,
    Profile,
    RecommendationFeedback,
    RecommendationRecord,
    ScanConfirmation,
    ScanJob,
    User,
)
from foodtaste_api.scanning.storage import ObjectStorage


def export_account_data(session: Session, user: User) -> dict[str, Any]:
    profile = session.scalar(select(Profile).where(Profile.user_id == user.id))
    meals = session.scalars(
        select(Meal).options(selectinload(Meal.items)).where(Meal.user_id == user.id)
    ).all()
    scans = session.scalars(select(ScanJob).where(ScanJob.user_id == user.id)).all()
    scan_ids = [scan.id for scan in scans]
    confirmations = (
        session.scalars(
            select(ScanConfirmation).where(ScanConfirmation.scan_job_id.in_(scan_ids))
        ).all()
        if scan_ids
        else []
    )
    benchmarks = (
        session.scalars(
            select(PortionBenchmark).where(PortionBenchmark.scan_job_id.in_(scan_ids))
        ).all()
        if scan_ids
        else []
    )
    recommendations = session.scalars(
        select(RecommendationRecord).where(RecommendationRecord.user_id == user.id)
    ).all()
    feedback = session.scalars(
        select(RecommendationFeedback).where(RecommendationFeedback.user_id == user.id)
    ).all()
    return {
        "account": {"id": user.id, "email": user.email, "created_at": user.created_at},
        "profile": (
            {
                "birth_year": profile.birth_year,
                "sex": profile.sex,
                "jurisdiction": profile.jurisdiction,
                "allergies": profile.allergies,
                "dietary_restrictions": profile.dietary_restrictions,
                "taste_preferences": profile.taste_preferences,
                "goals": profile.goals,
                "consent_version": profile.consent_version,
                "consented_at": profile.consented_at,
            }
            if profile
            else None
        ),
        "meals": [
            {
                "id": meal.id,
                "consumed_on": meal.consumed_on,
                "items": [
                    {
                        "id": item.id,
                        "food_id": item.food_id,
                        "consumed_mass_g": item.consumed_mass_g,
                        "calculation_version": item.calculation_version,
                        "created_at": item.created_at,
                    }
                    for item in meal.items
                ],
            }
            for meal in meals
        ],
        "scans": [
            {
                "id": scan.id,
                "status": scan.status,
                "provider": scan.provider,
                "model_version": scan.model_version,
                "result": scan.result,
                "image_deleted_at": scan.image_deleted_at,
                "created_at": scan.created_at,
            }
            for scan in scans
        ],
        "scan_confirmations": [
            {
                "scan_job_id": item.scan_job_id,
                "selected_food_id": item.selected_food_id,
                "suggested_food_id": item.suggested_food_id,
                "portion_g": item.portion_g,
                "identity_corrected": item.identity_corrected,
                "created_at": item.created_at,
            }
            for item in confirmations
        ],
        "portion_benchmarks": [
            {
                "scan_job_id": item.scan_job_id,
                "food_id": item.food_id,
                "actual_mass_g": item.actual_mass_g,
                "estimated_mass_g": item.estimated_mass_g,
                "estimation_method": item.estimation_method,
                "confidence": item.confidence,
                "absolute_error_g": item.absolute_error_g,
                "absolute_percent_error": item.absolute_percent_error,
            }
            for item in benchmarks
        ],
        "recommendations": [
            {
                "id": item.id,
                "guideline_version": item.guideline_version,
                "calculation_version": item.calculation_version,
                "items": item.items,
                "created_at": item.created_at,
            }
            for item in recommendations
        ],
        "recommendation_feedback": [
            {
                "recommendation_id": item.recommendation_id,
                "food_id": item.food_id,
                "event_type": item.event_type,
                "amount_g": item.amount_g,
                "created_at": item.created_at,
            }
            for item in feedback
        ],
    }


def delete_account_data(session: Session, storage: ObjectStorage, user: User) -> None:
    scans = session.scalars(select(ScanJob).where(ScanJob.user_id == user.id)).all()
    scan_ids = [scan.id for scan in scans]
    for scan in scans:
        if scan.image_deleted_at is None:
            storage.delete(scan.object_key)

    meal_ids = list(session.scalars(select(Meal.id).where(Meal.user_id == user.id)))
    if scan_ids:
        session.execute(delete(PortionBenchmark).where(PortionBenchmark.scan_job_id.in_(scan_ids)))
        session.execute(delete(ScanConfirmation).where(ScanConfirmation.scan_job_id.in_(scan_ids)))
    session.execute(
        delete(RecommendationFeedback).where(RecommendationFeedback.user_id == user.id)
    )
    session.execute(delete(RecommendationRecord).where(RecommendationRecord.user_id == user.id))
    if meal_ids:
        meal_item_ids = list(
            session.scalars(select(MealItem.id).where(MealItem.meal_id.in_(meal_ids)))
        )
        if meal_item_ids:
            session.execute(
                delete(MealItemRevision).where(MealItemRevision.meal_item_id.in_(meal_item_ids))
            )
        session.execute(delete(MealItem).where(MealItem.meal_id.in_(meal_ids)))
    session.execute(delete(Meal).where(Meal.user_id == user.id))
    session.execute(delete(Profile).where(Profile.user_id == user.id))
    session.execute(delete(ScanJob).where(ScanJob.user_id == user.id))
    session.delete(user)
    session.commit()