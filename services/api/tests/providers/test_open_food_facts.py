from decimal import Decimal

import httpx
from foodtaste_api.providers.open_food_facts import OpenFoodFactsProvider, extract_gtin


def test_gs1_digital_link_extracts_gtin() -> None:
    assert extract_gtin("gs1", "https://id.gs1.org/01/09506000134352/10/ABC") == "09506000134352"
    assert extract_gtin("qr", "https://example.com/not-gs1") is None


def test_open_food_facts_maps_canonical_food_without_network() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/09506000134352.json")
        return httpx.Response(
            200,
            json={
                "status": 1,
                "product": {
                    "product_name": "Tomato Beans",
                    "brands": "Fixture Brand",
                    "allergens_tags": ["en:celery"],
                    "ingredients_analysis_tags": ["en:vegan", "en:vegetarian"],
                    "nutriments": {
                        "energy-kcal_100g": 108,
                        "proteins_100g": 6.2,
                        "fiber_100g": 5.1,
                        "sodium_100g": 0.2,
                    },
                    "last_modified_t": 123,
                },
            },
        )

    provider = OpenFoodFactsProvider(httpx.Client(transport=httpx.MockTransport(handler)))
    food = provider.resolve("gs1", "https://id.gs1.org/01/09506000134352")
    assert food is not None
    assert food.source_record_id == "09506000134352"
    assert food.allergens == ("celery",)
    assert food.diet_tags == ("vegan", "vegetarian")
    assert food.nutrients[0].amount_per_100g == Decimal("108")