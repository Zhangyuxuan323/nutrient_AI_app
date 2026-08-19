import logging

from foodtaste_api.models import DataSource, Food, FoodNutrient, ProductIdentifier
from foodtaste_api.providers.base import ProductProvider
from sqlalchemy import select
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class FoodNotFoundError(LookupError):
    pass


class FoodResolver:
    def __init__(self, providers: list[ProductProvider]) -> None:
        self.providers = providers

    def resolve(self, session: Session, scheme: str, value: str, raw_value: str) -> Food:
        existing = session.scalar(
            select(ProductIdentifier).where(
                ProductIdentifier.scheme == scheme, ProductIdentifier.value == value
            )
        )
        if existing:
            return existing.food

        for provider in self.providers:
            try:
                result = provider.resolve(scheme, value)
            except Exception:
                logger.exception(
                    "Food provider resolution failed",
                    extra={"provider": provider.name, "scheme": scheme},
                )
                continue
            if result is None:
                continue
            source = session.scalar(select(DataSource).where(DataSource.name == result.source))
            if source is None:
                source = DataSource(name=result.source, version=result.source_version)
                session.add(source)
                session.flush()
            food = Food(
                name=result.name,
                brand=result.brand,
                allergens=list(result.allergens),
                diet_tags=list(result.diet_tags),
                taste_attributes=list(result.taste_attributes),
                texture_attributes=list(result.texture_attributes),
                source=source,
                source_record_id=result.source_record_id,
                raw_payload=result.raw_payload,
            )
            food.identifiers.append(
                ProductIdentifier(scheme=scheme, value=value, raw_value=raw_value)
            )
            food.nutrients.extend(
                FoodNutrient(
                    nutrient_code=item.code,
                    amount_per_100g=item.amount_per_100g,
                    unit=item.unit,
                    confidence=1,
                )
                for item in result.nutrients
            )
            session.add(food)
            session.commit()
            return food
        raise FoodNotFoundError(value)
