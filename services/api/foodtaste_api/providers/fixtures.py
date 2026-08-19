from decimal import Decimal

from foodtaste_api.providers.base import ProviderFood, ProviderNutrient


class FixtureProductProvider:
    name = "foodtaste_fixture"

    _products = {
        ("ean_13", "5012345678900"): ProviderFood(
            source="foodtaste_fixture",
            source_version="2026-08-11",
            source_record_id="fixture-oat-cup-001",
            name="Apple Cinnamon Oat Cup",
            brand="FoodTaste Demo",
            allergens=("gluten",),
            nutrients=(
                ProviderNutrient("energy_kcal", Decimal("372"), "kcal"),
                ProviderNutrient("protein", Decimal("11.2"), "g"),
                ProviderNutrient("fiber", Decimal("8.4"), "g"),
                ProviderNutrient("sodium", Decimal("0.18"), "g"),
            ),
            raw_payload={"fixture": True, "basis": "per_100g"},
            diet_tags=("vegetarian",),
            taste_attributes=("sweet", "cinnamon"),
            texture_attributes=("soft", "creamy"),
        ),
        ("ean_13", "5012345678917"): ProviderFood(
            source="foodtaste_fixture",
            source_version="2026-08-11",
            source_record_id="fixture-lentil-bowl-001",
            name="Tomato Lentil Bowl",
            brand="FoodTaste Demo",
            allergens=(),
            nutrients=(
                ProviderNutrient("energy_kcal", Decimal("116"), "kcal"),
                ProviderNutrient("protein", Decimal("7.9"), "g"),
                ProviderNutrient("fiber", Decimal("7.3"), "g"),
                ProviderNutrient("sodium", Decimal("0.21"), "g"),
            ),
            raw_payload={"fixture": True, "basis": "per_100g"},
            diet_tags=("vegan", "vegetarian", "gluten_free", "dairy_free"),
            taste_attributes=("savory", "tomato"),
            texture_attributes=("soft", "hearty"),
        ),
    }

    def resolve(self, scheme: str, value: str) -> ProviderFood | None:
        return self._products.get((scheme, value))
