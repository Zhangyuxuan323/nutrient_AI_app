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
        )
    }

    def resolve(self, scheme: str, value: str) -> ProviderFood | None:
        return self._products.get((scheme, value))
