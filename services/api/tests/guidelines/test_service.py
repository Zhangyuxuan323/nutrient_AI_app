from decimal import Decimal

import pytest
from foodtaste_api.guidelines.service import GuidelineImport, NutritionTarget, evaluate_target
from foodtaste_api.nutrition.calculations import NutrientState
from pydantic import ValidationError


def target(target_type: str) -> NutritionTarget:
    return NutritionTarget("sodium", Decimal("2.3"), "g", target_type, "DEV", "1", True)


def test_maximum_target_is_not_reported_as_deficit() -> None:
    assert evaluate_target(target("maximum"), Decimal("1.2")).state is NutrientState.WITHIN_TARGET
    assert evaluate_target(target("maximum"), Decimal("2.4")).state is NutrientState.EXCESS


def test_unknown_consumption_remains_unknown() -> None:
    assert evaluate_target(target("minimum"), None).state is NutrientState.UNKNOWN


def test_guideline_import_rejects_invalid_targets() -> None:
    with pytest.raises(ValidationError):
        GuidelineImport.model_validate(
            {
                "code": "TEST",
                "name": "Test",
                "jurisdiction": "US",
                "source": "Verified source",
                "version": "1",
                "effective_from": "2026-01-01",
                "values": [
                    {
                        "nutrient_code": "fiber",
                        "amount": "-1",
                        "unit": "g",
                        "target_type": "ideal",
                    }
                ],
            }
        )
