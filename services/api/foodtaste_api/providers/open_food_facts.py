from decimal import Decimal, InvalidOperation
from urllib.parse import unquote, urlparse

import httpx
from foodtaste_api.providers.base import ProviderFood, ProviderNutrient

NUTRIENT_MAP = {
    "energy_kcal": ("energy-kcal_100g", "kcal"),
    "protein": ("proteins_100g", "g"),
    "fiber": ("fiber_100g", "g"),
    "sodium": ("sodium_100g", "g"),
    "carbohydrate": ("carbohydrates_100g", "g"),
    "fat": ("fat_100g", "g"),
}


def extract_gtin(scheme: str, value: str) -> str | None:
    if scheme in {"ean_13", "ean_8", "upc_a", "upc_e"}:
        return value if value.isdigit() else None
    if scheme not in {"gs1", "qr"}:
        return None
    path = unquote(urlparse(value).path).strip("/").split("/")
    for index, segment in enumerate(path[:-1]):
        if segment == "01" and path[index + 1].isdigit():
            return path[index + 1]
    return None


def decimal_value(value: object) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def normalized_tags(value: object, prefix: str = "en:") -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(
        sorted(
            {
                item.removeprefix(prefix).replace("-", "_")
                for item in value
                if isinstance(item, str)
            }
        )
    )


class OpenFoodFactsProvider:
    name = "open_food_facts"

    def __init__(self, client: httpx.Client | None = None, timeout_seconds: float = 4.0) -> None:
        self.client = client or httpx.Client(
            timeout=timeout_seconds,
            headers={"User-Agent": "FoodTaste-AI/0.1 (development nutrition client)"},
        )

    def resolve(self, scheme: str, value: str) -> ProviderFood | None:
        gtin = extract_gtin(scheme, value)
        if gtin is None:
            return None
        response = self.client.get(f"https://world.openfoodfacts.org/api/v2/product/{gtin}.json")
        response.raise_for_status()
        payload = response.json()
        if payload.get("status") != 1 or not isinstance(payload.get("product"), dict):
            return None
        product = payload["product"]
        nutriments = product.get("nutriments", {})
        if not isinstance(nutriments, dict):
            nutriments = {}
        nutrients = tuple(
            ProviderNutrient(code, decimal_value(nutriments.get(source_key)), unit)
            for code, (source_key, unit) in NUTRIENT_MAP.items()
        )
        analysis_tags = set(normalized_tags(product.get("ingredients_analysis_tags")))
        diet_tags = tuple(
            tag
            for tag in ("vegan", "vegetarian")
            if tag in analysis_tags and f"non_{tag}" not in analysis_tags
        )
        name = product.get("product_name")
        if not isinstance(name, str) or not name.strip():
            return None
        return ProviderFood(
            source=self.name,
            source_version="api-v2",
            source_record_id=gtin,
            name=name.strip(),
            brand=(product.get("brands") if isinstance(product.get("brands"), str) else None),
            allergens=normalized_tags(product.get("allergens_tags")),
            nutrients=nutrients,
            raw_payload={
                "code": gtin,
                "data_quality_tags": product.get("data_quality_tags", []),
                "last_modified_t": product.get("last_modified_t"),
            },
            diet_tags=diet_tags,
        )