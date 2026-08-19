from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class ProviderNutrient:
    code: str
    amount_per_100g: Decimal | None
    unit: str


@dataclass(frozen=True)
class ProviderFood:
    source: str
    source_version: str
    source_record_id: str
    name: str
    brand: str | None
    allergens: tuple[str, ...]
    nutrients: tuple[ProviderNutrient, ...]
    raw_payload: dict[str, object]
    diet_tags: tuple[str, ...] = ()
    taste_attributes: tuple[str, ...] = ()
    texture_attributes: tuple[str, ...] = ()


class ProductProvider(Protocol):
    name: str

    def resolve(self, scheme: str, value: str) -> ProviderFood | None: ...
