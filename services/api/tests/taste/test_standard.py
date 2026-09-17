from decimal import Decimal

import pytest
from foodtaste_api.taste.derivation import derive_all, moisture, saltiness, sweetness
from foodtaste_api.taste.standard import (
    DERIVED_KEYS,
    METRICS,
    METRICS_BY_KEY,
    PANEL_KEYS,
    clamp_score,
    metric,
)


def test_standard_has_all_twenty_one_metrics_in_order() -> None:
    assert len(METRICS) == 21
    assert [item.ordinal for item in METRICS] == list(range(1, 22))
    assert len(METRICS_BY_KEY) == 21


def test_every_metric_names_both_anchors() -> None:
    for item in METRICS:
        assert item.anchor_zero.strip(), f"{item.key} has no 0-degree anchor"
        assert item.anchor_hundred.strip(), f"{item.key} has no 100-degree anchor"


def test_tingling_and_umami_are_separate_metrics() -> None:
    """The source draft glosses 麻度 as 'Umami'. They are different senses."""
    tingling = metric("tingling")
    savoury = metric("savouriness")
    assert tingling.name_zh == "麻度"
    assert savoury.name_zh == "鲜度"
    assert "Sichuan pepper" in tingling.anchor_hundred
    assert "Abalone" in savoury.anchor_hundred
    assert tingling.note is not None and "error" in tingling.note


def test_derived_and_panel_keys_partition_the_standard() -> None:
    assert set(DERIVED_KEYS) | set(PANEL_KEYS) == set(METRICS_BY_KEY)
    assert not set(DERIVED_KEYS) & set(PANEL_KEYS)
    assert set(DERIVED_KEYS) == {"saltiness", "sweetness", "greasiness", "moisture"}


def test_unknown_metric_key_is_rejected() -> None:
    with pytest.raises(KeyError):
        metric("umami")


@pytest.mark.parametrize(
    ("value", "expected"), [(-5.0, 0.0), (0.0, 0.0), (50.0, 50.0), (100.0, 100.0), (140.0, 100.0)]
)
def test_scores_are_clamped_to_the_degree_range(value: float, expected: float) -> None:
    assert clamp_score(value) == expected


def test_saltiness_is_a_ratio_against_saturated_brine() -> None:
    # Table salt itself is 39.34 g sodium per 100 g, well past saturation in
    # solution, so it pins the scale at 100.
    assert saltiness({"sodium": Decimal("39.34")}).score == 100.0
    assert saltiness({"sodium": Decimal("0")}).score == 0.0
    bacon = saltiness({"sodium": Decimal("1.42")})
    assert bacon is not None and 13 < bacon.score < 14


def test_sweetness_ranks_foods_the_way_a_taster_would() -> None:
    date = sweetness({"sugars": Decimal("63.4")})
    banana = sweetness({"sugars": Decimal("15.6")})
    lemon = sweetness({"sugars": Decimal("2.5")})
    assert date is not None and banana is not None and lemon is not None
    assert date.score > banana.score > lemon.score
    assert 90 < date.score < 100


def test_moisture_by_difference_matches_published_water_content() -> None:
    banana = moisture(
        {
            "protein": Decimal("1.1"),
            "fat": Decimal("0.3"),
            "carbohydrate": Decimal("20.3"),
            "fiber": Decimal("2.6"),
        },
        "fruit",
    )
    assert banana is not None
    # Published water content for a raw banana is about 74.9 g/100 g.
    assert abs(banana.score - 74.9) < 1.5


def test_moisture_refuses_to_guess_from_an_incomplete_panel() -> None:
    """A missing macronutrient would silently read as water."""
    assert moisture({"protein": Decimal("1.1"), "fat": Decimal("0.3")}, "fruit") is None


def test_derivation_skips_metrics_whose_inputs_are_absent() -> None:
    derived = derive_all({"sodium": Decimal("0.5")}, "vegetable")
    assert set(derived) == {"saltiness"}


def test_every_derived_score_states_its_basis() -> None:
    derived = derive_all(
        {
            "sodium": Decimal("0.1"),
            "sugars": Decimal("5"),
            "fat": Decimal("2"),
            "protein": Decimal("1"),
            "carbohydrate": Decimal("10"),
            "fiber": Decimal("2"),
        },
        "fruit",
    )
    assert set(derived) == set(DERIVED_KEYS)
    for score in derived.values():
        assert score.basis and "against" in score.basis or "less" in score.basis
