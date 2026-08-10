from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

CALCULATION_VERSION = "nutrition-v1"


class NutrientState(str, Enum):
    DEFICIT = "deficit"
    WITHIN_TARGET = "within_target"
    EXCESS = "excess"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class NutrientQuantity:
    nutrient_code: str
    amount: Decimal | None
    unit: str


@dataclass(frozen=True)
class NutrientGap:
    nutrient_code: str
    target: Decimal | None
    consumed: Decimal | None
    gap: Decimal | None
    unit: str
    state: NutrientState
    calculation_version: str = CALCULATION_VERSION


def amount_consumed(per_100g: Decimal | None, consumed_mass_g: Decimal) -> Decimal | None:
    """Scale a per-100g quantity without converting missing data into zero."""
    if consumed_mass_g < 0:
        raise ValueError("consumed mass cannot be negative")
    if per_100g is None:
        return None
    return (per_100g * consumed_mass_g / Decimal(100)).quantize(
        Decimal("0.001"), rounding=ROUND_HALF_UP
    )


def calculate_gap(
    nutrient_code: str,
    target: Decimal | None,
    consumed: Decimal | None,
    unit: str,
    tolerance: Decimal = Decimal("0"),
) -> NutrientGap:
    if target is None or consumed is None:
        return NutrientGap(nutrient_code, target, consumed, None, unit, NutrientState.UNKNOWN)

    gap = target - consumed
    if gap > tolerance:
        state = NutrientState.DEFICIT
    elif gap < -tolerance:
        state = NutrientState.EXCESS
    else:
        state = NutrientState.WITHIN_TARGET
    return NutrientGap(nutrient_code, target, consumed, gap, unit, state)
