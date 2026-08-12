from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from foodtaste_api.models import DataSource, Food, FoodNutrient

CATALOG_VERSION = "development-foods-v1"

FOODS = (
    (
        "Apple",
        "fresh",
        (),
        (("energy_kcal", "52", "kcal"), ("fiber", "2.4", "g"), ("protein", "0.3", "g")),
    ),
    (
        "Banana",
        "fresh",
        (),
        (("energy_kcal", "89", "kcal"), ("fiber", "2.6", "g"), ("protein", "1.1", "g")),
    ),
    (
        "Carrot",
        "fresh",
        (),
        (("energy_kcal", "41", "kcal"), ("fiber", "2.8", "g"), ("protein", "0.9", "g")),
    ),
    (
        "Peanut butter",
        "prepared",
        ("peanut",),
        (("energy_kcal", "588", "kcal"), ("fiber", "6", "g"), ("protein", "25", "g")),
    ),
)


def ensure_development_food_catalog(session: Session) -> list[Food]:
    source = session.scalar(select(DataSource).where(DataSource.name == "foodtaste_dev_foods"))
    if source is None:
        source = DataSource(name="foodtaste_dev_foods", version=CATALOG_VERSION)
        session.add(source)
        session.flush()

    foods: list[Food] = []
    for name, food_type, allergens, nutrients in FOODS:
        record_id = f"dev-{name.lower().replace(' ', '-')}-001"
        food = session.scalar(
            select(Food).where(Food.source_id == source.id, Food.source_record_id == record_id)
        )
        if food is None:
            food = Food(
                name=name,
                brand=None,
                food_type=food_type,
                allergens=list(allergens),
                source=source,
                source_record_id=record_id,
                raw_payload={"fixture": True, "basis": "per_100g"},
            )
            food.nutrients.extend(
                FoodNutrient(
                    nutrient_code=code,
                    amount_per_100g=Decimal(amount),
                    unit=unit,
                    confidence=Decimal("1"),
                )
                for code, amount, unit in nutrients
            )
            session.add(food)
        foods.append(food)
    session.commit()
    return foods
