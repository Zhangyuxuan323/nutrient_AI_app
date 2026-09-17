"""Canonical food catalog.

The catalog used to be a hand-written tuple of fruits and vegetables named with
international conventions. It is now the curated Australian food reference in
`data/au_foods/au_food_reference.json`, which covers the same commodities under
Australian retail names plus meat, seafood, nuts and herbs, and carries a full
per-100 g nutrient panel and a typical serving size.

`ensure_development_food_catalog` is kept as the entry point because callers and
tests depend on the name; the taste attributes it used to hold now come from
`foodtaste_api.taste`.
"""

from sqlalchemy.orm import Session

from foodtaste_api.food_catalog.au_reference import (
    ensure_australian_food_reference,
    load_reference,
)
from foodtaste_api.models import Food
from foodtaste_api.taste.attributes import apply_taste_attributes

CATALOG_VERSION = load_reference().version


def ensure_development_food_catalog(session: Session) -> list[Food]:
    """Upsert the canonical catalog and return every row, ordered by name."""
    foods = ensure_australian_food_reference(session)
    apply_taste_attributes(session, foods)
    return sorted(foods, key=lambda food: food.name)
