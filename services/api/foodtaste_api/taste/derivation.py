"""Compute the four composition-derived metrics of the taste standard.

Four of the standard's twenty-one metrics are anchored on substances whose
composition is known, which makes the comparison arithmetic rather than
sensory. Saltiness, sweetness and greasiness each become a ratio against their
100-degree anchor; moisture is a difference. The remaining seventeen need a
sensory panel and are stored, not computed.

Each transfer function below states the anchor concentration it divides by.
Those constants are the load-bearing part of this module: change one and every
derived score for every food moves.
"""

from dataclasses import dataclass
from decimal import Decimal

from foodtaste_api.taste.standard import clamp_score

# Saturated sodium chloride at 20 °C is 26.4 g NaCl per 100 g of solution.
# NaCl is 39.34% sodium by mass, so the 100-degree anchor is 10.39 g sodium
# per 100 g. Nutrient panels record sodium, not salt, so the comparison is
# made on sodium.
SATURATED_SALT_SODIUM_G_PER_100G = Decimal("10.39")

# Sucrose solubility at 20 °C is about 203 g per 100 g water, i.e. roughly
# 67 g sucrose per 100 g of saturated solution.
SATURATED_SUCROSE_G_PER_100G = Decimal("67.0")

# The greasiness anchor, peanut oil, is fat throughout.
PEANUT_OIL_FAT_G_PER_100G = Decimal("100.0")

# Mineral ash is not carried in the nutrient panel, so moisture-by-difference
# uses a per-category typical value. These are small and the error they carry
# is well under a degree of moisture.
ASH_G_PER_100G = {
    "fruit": Decimal("0.4"),
    "vegetable": Decimal("0.8"),
    "herb": Decimal("1.5"),
    "nut": Decimal("2.3"),
    "meat": Decimal("1.0"),
    "seafood": Decimal("1.3"),
    "egg": Decimal("1.0"),
}
DEFAULT_ASH_G_PER_100G = Decimal("0.9")


@dataclass(frozen=True)
class DerivedScore:
    key: str
    score: float
    basis: str
    """Human-readable statement of how this number was produced."""


def _get(nutrients: dict[str, Decimal | None], code: str) -> Decimal | None:
    value = nutrients.get(code)
    return value if isinstance(value, Decimal) else None


def saltiness(nutrients: dict[str, Decimal | None]) -> DerivedScore | None:
    sodium = _get(nutrients, "sodium")
    if sodium is None:
        return None
    score = clamp_score(float(sodium / SATURATED_SALT_SODIUM_G_PER_100G * 100))
    return DerivedScore(
        key="saltiness",
        score=score,
        basis=(
            f"{sodium} g sodium per 100 g against {SATURATED_SALT_SODIUM_G_PER_100G} g "
            "in a saturated salt solution at 20 °C"
        ),
    )


def sweetness(nutrients: dict[str, Decimal | None]) -> DerivedScore | None:
    sugars = _get(nutrients, "sugars")
    if sugars is None:
        return None
    score = clamp_score(float(sugars / SATURATED_SUCROSE_G_PER_100G * 100))
    return DerivedScore(
        key="sweetness",
        score=score,
        basis=(
            f"{sugars} g sugars per 100 g against {SATURATED_SUCROSE_G_PER_100G} g "
            "in a saturated sucrose solution"
        ),
    )


def greasiness(nutrients: dict[str, Decimal | None]) -> DerivedScore | None:
    fat = _get(nutrients, "fat")
    if fat is None:
        return None
    score = clamp_score(float(fat / PEANUT_OIL_FAT_G_PER_100G * 100))
    return DerivedScore(
        key="greasiness",
        score=score,
        basis=f"{fat} g fat per 100 g against peanut oil at 100 g",
    )


def moisture(nutrients: dict[str, Decimal | None], category: str) -> DerivedScore | None:
    """Water by difference: 100 g minus protein, fat, carbohydrate, fibre, ash.

    Requires the full macronutrient set. Returns None rather than guessing when
    any component is missing, because a missing component reads as water.
    """
    components = ("protein", "fat", "carbohydrate", "fiber")
    values = [_get(nutrients, code) for code in components]
    if any(value is None for value in values):
        return None
    ash = ASH_G_PER_100G.get(category, DEFAULT_ASH_G_PER_100G)
    solids = sum(value for value in values if value is not None) + ash
    score = clamp_score(float(Decimal(100) - solids))
    return DerivedScore(
        key="moisture",
        score=score,
        basis=(
            f"100 g less {solids} g of protein, fat, carbohydrate, fibre and "
            f"{ash} g typical ash for {category}"
        ),
    )


def derive_all(
    nutrients: dict[str, Decimal | None], category: str
) -> dict[str, DerivedScore]:
    """Compute every derivable metric the nutrient panel supports."""
    candidates = (
        saltiness(nutrients),
        sweetness(nutrients),
        greasiness(nutrients),
        moisture(nutrients, category),
    )
    return {result.key: result for result in candidates if result is not None}
