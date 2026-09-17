"""Resolve any scanned identifier to a catalog food plus whatever else it carried.

The barcode on a packet and the sticker on a loose apple are different problems.
This module is the single entry point that decides which one it is looking at:

- a PLU code resolves against the Australian catalog, because loose produce has
  no barcode and no external product record to fetch;
- a GTIN goes to the existing provider chain (fixture, then Open Food Facts);
- a GS1 element string does both: its GTIN resolves normally, and its net weight
  is carried back so the portion does not have to be typed;
- an in-store variable-weight code resolves to nothing globally, and says so.

Callers get a `ResolvedProduct` that always states what was resolved and what
was left for the user to supply.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from foodtaste_api.food_catalog.au_reference import load_reference, serving_for
from foodtaste_api.food_resolution.service import FoodNotFoundError, FoodResolver
from foodtaste_api.models import Food, ProductIdentifier
from foodtaste_api.produce import barcodes
from foodtaste_api.produce.plu import PluLookupError, PluResolution, resolve_plu

logger = logging.getLogger(__name__)

PLU_SCHEME = "plu"


class ProductNotResolvedError(LookupError):
    """The identifier was understood but no food could be attached to it."""

    def __init__(self, message: str, *, hint: str, context: "ScanContext | None" = None) -> None:
        super().__init__(message)
        self.hint = hint
        self.context = context


@dataclass(frozen=True)
class ScanContext:
    """Everything the scanned symbol told us beyond product identity."""

    identifier_kind: str
    net_weight_g: Decimal | None = None
    weight_confirmed: bool = False
    """False when the weight is a guess the user must confirm."""

    price_cents: int | None = None
    lot_code: str | None = None
    best_before: str | None = None
    organic: bool | None = None
    plu_description: str | None = None
    in_store_item_code: str | None = None
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResolvedProduct:
    food: Food
    context: ScanContext
    suggested_portion_g: Decimal | None
    suggested_portion_label: str | None


def _catalog_food(session: Session, name: str) -> Food | None:
    return session.scalar(
        select(Food)
        .options(selectinload(Food.nutrients), selectinload(Food.source))
        .where(func.lower(Food.name) == name.lower(), Food.brand.is_(None))
    )


def _remember_identifier(session: Session, food: Food, scheme: str, value: str, raw: str) -> None:
    existing = session.scalar(
        select(ProductIdentifier).where(
            ProductIdentifier.scheme == scheme, ProductIdentifier.value == value
        )
    )
    if existing is not None:
        return
    session.add(
        ProductIdentifier(food_id=food.id, scheme=scheme, value=value, raw_value=raw[:300])
    )
    session.commit()


def resolve_produce_code(session: Session, raw_code: str) -> ResolvedProduct:
    """Resolve an IFPS PLU sticker to a catalog food."""
    try:
        plu = resolve_plu(raw_code)
    except ValueError as error:
        raise ProductNotResolvedError(
            str(error), hint="Enter the 4 or 5 digit code printed on the produce sticker."
        ) from error
    except PluLookupError as error:
        raise ProductNotResolvedError(
            str(error),
            hint="Search the catalog by name instead.",
        ) from error

    food = _catalog_food(session, plu.commodity)
    if food is None:
        raise ProductNotResolvedError(
            f"PLU {plu.code} is {plu.description}, which is not in the Australian catalog",
            hint="Search the catalog by name instead.",
            context=_plu_context(plu),
        )
    _remember_identifier(session, food, PLU_SCHEME, plu.raw_code, plu.raw_code)
    return _with_serving(food, _plu_context(plu))


# Words an IFPS description uses for size, grade or reservation rather than for
# variety. What remains after removing these and the commodity itself is the
# cultivar the code actually names.
_GENERIC_DESCRIPTION_WORDS = frozenset(
    {
        "large", "small", "medium", "regular", "baby", "mini", "jumbo", "extra",
        "retailer", "assigned", "for", "use", "with", "all", "other", "commodities",
        "includes", "pre-cut", "precut", "and", "or", "the", "of", "incl",
        "fresh", "whole", "loose", "bulk", "each", "per", "green", "red", "yellow",
        "white", "black", "purple", "orange", "pink", "golden", "colors", "color",
        "skin", "seedless", "seeded", "organic",
    }
)


def _names_a_cultivar(description: str, commodity: str) -> bool:
    """True when the PLU description is more specific than the commodity."""
    commodity_words = {word.lower() for word in commodity.split()}
    residue = {
        word.strip("(),-/").lower()
        for word in description.replace("/", " ").replace("-", " ").split()
    }
    residue -= _GENERIC_DESCRIPTION_WORDS
    residue -= commodity_words
    # Plural forms of the commodity itself, e.g. "Apples", "Peaches", "Tomatoes",
    # "Cherries". A bare rstrip("s") mishandles the -es and -ies plurals.
    residue = {
        word
        for word in residue
        if word and not any(_singular(word) == _singular(base) for base in commodity_words)
    }
    return bool(residue)


def _singular(word: str) -> str:
    if word.endswith("ies") and len(word) > 4:
        return f"{word[:-3]}y"
    if word.endswith("es") and len(word) > 3 and word[-3] in "shxzo":
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _plu_context(plu: PluResolution) -> ScanContext:
    notes = [f"IFPS PLU {plu.code}: {plu.description}"]
    if plu.organic:
        notes.append("The 9 prefix marks this as certified organic.")
    if _names_a_cultivar(plu.description, plu.commodity):
        notes.append(
            f"This code names a specific cultivar. Nutrients are for {plu.commodity} "
            "generally, not for that cultivar."
        )
    return ScanContext(
        identifier_kind="plu",
        organic=plu.organic,
        plu_description=plu.description,
        notes=tuple(notes),
    )


def _with_serving(food: Food, context: ScanContext) -> ResolvedProduct:
    if context.net_weight_g is not None and context.weight_confirmed:
        return ResolvedProduct(
            food=food,
            context=context,
            suggested_portion_g=context.net_weight_g,
            suggested_portion_label="Net weight from the label",
        )
    serving = serving_for(food)
    if serving is None:
        return ResolvedProduct(
            food=food, context=context, suggested_portion_g=None, suggested_portion_label=None
        )
    return ResolvedProduct(
        food=food,
        context=context,
        suggested_portion_g=Decimal(serving.grams),
        suggested_portion_label=serving.label,
    )


def resolve_scanned_identifier(
    session: Session,
    resolver: FoodResolver,
    scheme: str,
    value: str,
    raw_value: str,
) -> ResolvedProduct:
    """Resolve a scanned barcode, using everything the symbol carried."""
    if scheme == PLU_SCHEME:
        return resolve_produce_code(session, value)

    parsed = barcodes.parse(scheme, value)

    if parsed is not None and parsed.kind == "in_store_variable_weight":
        raise ProductNotResolvedError(
            "This is a store-printed variable-weight label. It identifies the item "
            "only inside that retailer's own system, so it cannot be looked up.",
            hint="Search the catalog by name, then confirm the weight.",
            context=ScanContext(
                identifier_kind="in_store_variable_weight",
                net_weight_g=parsed.net_weight_g,
                weight_confirmed=False,
                price_cents=parsed.price_cents,
                in_store_item_code=parsed.in_store_item_code,
                notes=(
                    "The label's five-digit field reads as "
                    f"{parsed.net_weight_g} g or ${(parsed.price_cents or 0) / 100:.2f}. "
                    "Which one it means is a retailer setting, so it has to be confirmed.",
                ),
            ),
        )

    lookup_scheme, lookup_value = scheme, value
    context_kwargs: dict[str, object] = {"identifier_kind": scheme}
    if parsed is not None and parsed.kind == "gs1_element_string":
        context_kwargs = {
            "identifier_kind": "gs1_element_string",
            "net_weight_g": parsed.net_weight_g,
            "weight_confirmed": parsed.net_weight_g is not None,
            "price_cents": parsed.price_cents,
            "lot_code": parsed.lot_code,
            "best_before": parsed.best_before,
            "notes": (
                ("Net weight came from the label, so the portion is measured, not estimated.",)
                if parsed.net_weight_g is not None
                else ()
            ),
        }
        if parsed.gtin is not None:
            lookup_scheme, lookup_value = "ean_13", parsed.gtin

    context = ScanContext(**context_kwargs)  # type: ignore[arg-type]
    try:
        food = resolver.resolve(session, lookup_scheme, lookup_value, raw_value)
    except FoodNotFoundError as error:
        raise ProductNotResolvedError(
            "No product record matched this barcode.",
            hint=(
                "Fresh fruit and vegetables sold loose have a PLU sticker rather than a "
                "barcode. Enter the produce code, or search the catalog by name."
            ),
            context=context,
        ) from error
    return _with_serving(food, context)


def catalog_commodities() -> tuple[str, ...]:
    """Every commodity name the Australian reference carries."""
    return tuple(sorted(food.name for food in load_reference().foods))
