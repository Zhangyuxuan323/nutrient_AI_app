"""Load the curated Australian food reference into the canonical catalog.

`data/au_foods/au_food_reference.json` is the editable source of truth for
produce, meat and seafood sold in Australian supermarkets. It supersedes the
international-naming fixture that preceded it: where a reference food lists an
alias, an existing catalog row under that alias is renamed in place rather than
duplicated, so `Bell pepper` becomes `Capsicum` without stranding meal items
that already point at it.
"""

import json
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from foodtaste_api.models import DataSource, Food, FoodNutrient

DATA_PATH = (
    Path(__file__).resolve().parents[4] / "data" / "au_foods" / "au_food_reference.json"
)

SOURCE_NAME = "foodtaste_au_reference"


@dataclass(frozen=True)
class ReferenceServing:
    label: str
    grams: int


@dataclass(frozen=True)
class ReferenceFood:
    name: str
    aliases: tuple[str, ...]
    category: str
    food_type: str
    allergens: tuple[str, ...]
    diet_tags: tuple[str, ...]
    serving: ReferenceServing
    nutrients: tuple[tuple[str, Decimal, str], ...]

    @property
    def record_id(self) -> str:
        slug = self.name.lower().replace(" ", "-")
        for character in "()":
            slug = slug.replace(character, "")
        return f"au-{slug}-001"


@dataclass(frozen=True)
class AustralianFoodReference:
    version: str
    basis: str
    foods: tuple[ReferenceFood, ...]

    @property
    def by_name(self) -> dict[str, ReferenceFood]:
        return {food.name: food for food in self.foods}

    def lookup(self, name: str) -> ReferenceFood | None:
        """Find a reference food by canonical name or alias, case-insensitively."""
        wanted = name.strip().lower()
        for food in self.foods:
            if food.name.lower() == wanted:
                return food
            if any(alias.lower() == wanted for alias in food.aliases):
                return food
        return None


@lru_cache(maxsize=1)
def load_reference() -> AustralianFoodReference:
    with DATA_PATH.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    units = payload["units"]
    foods = tuple(
        ReferenceFood(
            name=entry["name"],
            aliases=tuple(entry.get("aliases", ())),
            category=entry["category"],
            food_type=entry.get("food_type", "fresh"),
            allergens=tuple(entry.get("allergens", ())),
            diet_tags=tuple(entry.get("diet_tags", ())),
            serving=ReferenceServing(
                label=entry["serving"]["label"], grams=int(entry["serving"]["grams"])
            ),
            nutrients=tuple(
                (code, Decimal(str(amount)), units[code])
                for code, amount in entry["nutrients"].items()
            ),
        )
        for entry in payload["foods"]
    )
    return AustralianFoodReference(
        version=payload["version"], basis=payload["basis"], foods=foods
    )


def _alias_index(reference: AustralianFoodReference) -> dict[str, ReferenceFood]:
    index: dict[str, ReferenceFood] = {}
    for food in reference.foods:
        for alias in food.aliases:
            index[alias.lower()] = food
    return index


def _already_loaded(session: Session, reference: AustralianFoodReference) -> list[Food] | None:
    """Return the catalog rows when stored data already matches the file.

    Every image scan and every catalog search calls through here. Re-upserting
    125 foods, their nutrients and their derived taste tags on each of those is
    hundreds of statements against Postgres per request, for data that changes
    only when the reference file does. Version plus row count separates
    "already loaded" from "needs work", and editing the file changes the
    version.
    """
    source = session.scalar(select(DataSource).where(DataSource.name == SOURCE_NAME))
    if source is None or source.version != reference.version:
        return None
    rows = list(
        session.scalars(
            select(Food)
            .options(selectinload(Food.nutrients), selectinload(Food.source))
            .where(Food.source_id == source.id)
            .order_by(Food.name)
        )
    )
    return rows if len(rows) == len(reference.foods) else None


def ensure_australian_food_reference(session: Session) -> list[Food]:
    """Upsert every reference food, returning the catalog rows.

    Safe to call repeatedly, and cheap when nothing has changed. Nutrients are
    replaced wholesale when a load does happen, so a corrected reference value
    propagates; identifiers and meal items are left untouched because they hang
    off the food row, which is reused.
    """
    reference = load_reference()
    loaded = _already_loaded(session, reference)
    if loaded is not None:
        return loaded
    source = session.scalar(select(DataSource).where(DataSource.name == SOURCE_NAME))
    if source is None:
        source = DataSource(name=SOURCE_NAME, version=reference.version)
        session.add(source)
        session.flush()
    else:
        source.version = reference.version

    aliases = _alias_index(reference)
    # Rename legacy rows before inserting, so an alias row is adopted rather
    # than shadowed by a new row carrying the Australian name.
    for legacy in session.scalars(select(Food).where(Food.food_type.in_(("fresh", "prepared")))):
        target = aliases.get(legacy.name.lower())
        if target is not None and legacy.name != target.name:
            legacy.name = target.name

    rows: list[Food] = []
    for entry in reference.foods:
        food = session.scalar(
            select(Food).where(
                Food.source_id == source.id, Food.source_record_id == entry.record_id
            )
        )
        if food is None:
            # An earlier fixture may already carry this name under another source.
            food = session.scalar(
                select(Food).where(Food.name == entry.name, Food.brand.is_(None))
            )
        if food is None:
            food = Food(
                name=entry.name,
                brand=None,
                food_type=entry.food_type,
                source=source,
                source_record_id=entry.record_id,
            )
            session.add(food)

        food.name = entry.name
        food.food_type = entry.food_type
        food.allergens = list(entry.allergens)
        food.diet_tags = list(entry.diet_tags)
        food.source = source
        food.source_record_id = entry.record_id
        food.raw_payload = {
            "reference": reference.version,
            "basis": reference.basis,
            "category": entry.category,
            "serving_label": entry.serving.label,
            "serving_grams": entry.serving.grams,
            "aliases": list(entry.aliases),
        }

        existing = {nutrient.nutrient_code: nutrient for nutrient in food.nutrients}
        for code, amount, unit in entry.nutrients:
            nutrient = existing.pop(code, None)
            if nutrient is None:
                food.nutrients.append(
                    FoodNutrient(
                        nutrient_code=code,
                        amount_per_100g=amount,
                        unit=unit,
                        confidence=Decimal("1"),
                    )
                )
            else:
                nutrient.amount_per_100g = amount
                nutrient.unit = unit
        for stale in existing.values():
            food.nutrients.remove(stale)

        rows.append(food)

    session.commit()
    return rows


def serving_for(food: Food) -> ReferenceServing | None:
    """Return the typical retail serving for a catalog row, when it has one."""
    payload = food.raw_payload or {}
    label = payload.get("serving_label")
    grams = payload.get("serving_grams")
    if isinstance(label, str) and isinstance(grams, int):
        return ReferenceServing(label=label, grams=grams)
    entry = load_reference().lookup(food.name)
    return entry.serving if entry is not None else None
