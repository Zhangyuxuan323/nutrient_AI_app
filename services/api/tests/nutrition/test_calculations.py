from decimal import Decimal

import pytest
from foodtaste_api.nutrition.calculations import NutrientState, amount_consumed, calculate_gap


def test_scales_per_100g_nutrient_amount() -> None:
    assert amount_consumed(Decimal("12.4"), Decimal("75")) == Decimal("9.300")


def test_missing_nutrient_remains_unknown() -> None:
    assert amount_consumed(None, Decimal("75")) is None
    assert calculate_gap("fiber", Decimal("30"), None, "g").state is NutrientState.UNKNOWN


def test_negative_consumed_mass_is_rejected() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        amount_consumed(Decimal("12.4"), Decimal("-1"))


@pytest.mark.parametrize(
    ("consumed", "expected"),
    [
        (Decimal("20"), NutrientState.DEFICIT),
        (Decimal("30"), NutrientState.WITHIN_TARGET),
        (Decimal("31"), NutrientState.EXCESS),
    ],
)
def test_gap_states(consumed: Decimal, expected: NutrientState) -> None:
    assert calculate_gap("fiber", Decimal("30"), consumed, "g").state is expected
