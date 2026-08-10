from decimal import Decimal

from foodtaste_api.recommendations.engine import CandidateFood, NutrientNeed, rank_candidates


def test_allergen_constraint_is_applied_before_ranking() -> None:
    candidates = [
        CandidateFood("unsafe", "Oat cup", frozenset({"gluten"}), {"fiber": Decimal("20")}),
        CandidateFood("safe", "Lentils", frozenset(), {"fiber": Decimal("8")}),
    ]

    ranked = rank_candidates(
        candidates,
        [NutrientNeed("fiber", Decimal("10"))],
        excluded_allergens=frozenset({"gluten"}),
    )

    assert [item.food_id for item in ranked] == ["safe"]


def test_unknown_nutrient_does_not_create_score_or_reason() -> None:
    ranked = rank_candidates(
        [CandidateFood("unknown", "Unknown food", frozenset(), {"fiber": None})],
        [NutrientNeed("fiber", Decimal("10"))],
        excluded_allergens=frozenset(),
    )

    assert ranked == []


def test_reason_contains_actual_computed_contribution() -> None:
    ranked = rank_candidates(
        [CandidateFood("safe", "Lentils", frozenset(), {"fiber": Decimal("8")})],
        [NutrientNeed("fiber", Decimal("10"))],
        excluded_allergens=frozenset(),
    )

    assert ranked[0].score == Decimal("8.0")
    assert ranked[0].reasons[0].nutrient_code == "fiber"
    assert ranked[0].reasons[0].contribution_per_100g == Decimal("8")
