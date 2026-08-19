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


def test_dietary_restrictions_are_required_food_tags() -> None:
    candidates = [
        CandidateFood(
            "vegan",
            "Lentils",
            frozenset(),
            {"fiber": Decimal("8")},
            diet_tags=frozenset({"vegan", "gluten_free"}),
        ),
        CandidateFood(
            "vegetarian",
            "Oat cup",
            frozenset(),
            {"fiber": Decimal("9")},
            diet_tags=frozenset({"vegetarian"}),
        ),
    ]
    ranked = rank_candidates(
        candidates,
        [NutrientNeed("fiber", Decimal("10"))],
        excluded_allergens=frozenset(),
        required_diet_tags=frozenset({"vegan", "gluten-free"}),
    )
    assert [item.food_id for item in ranked] == ["vegan"]


def test_taste_and_texture_preferences_contribute_reasons() -> None:
    candidate = CandidateFood(
        "apple",
        "Apple",
        frozenset(),
        {"fiber": Decimal("2")},
        taste_attributes=frozenset({"sweet"}),
        texture_attributes=frozenset({"crisp"}),
    )
    ranked = rank_candidates(
        [candidate],
        [NutrientNeed("fiber", Decimal("10"))],
        excluded_allergens=frozenset(),
        preferred_tastes=frozenset({"sweet", "crisp"}),
    )
    assert ranked[0].score == Decimal("4")
    assert ranked[0].reasons[-1].code == "taste_preference_match"
