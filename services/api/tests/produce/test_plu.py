import pytest
from foodtaste_api.produce.plu import (
    PluLookupError,
    commodity_for_description,
    normalize_code,
    plu_descriptions,
    resolve_plu,
)

# Codes an Australian shopper actually meets on a Coles or Woolworths shelf.
# If a dataset refresh breaks one of these, the produce scanner has regressed.
AUSTRALIAN_RETAIL_CODES = {
    "4011": "Banana",
    "4017": "Apple",
    "4129": "Apple",
    "3107": "Orange",
    "4053": "Lemon",
    "4048": "Lime",
    "4225": "Avocado",
    "4046": "Avocado",
    "4030": "Kiwifruit",
    "3151": "Tomato",
    "4796": "Tomato",
    "4065": "Capsicum",
    "4088": "Capsicum",
    "4062": "Cucumber",
    "4072": "Potato",
    "4082": "Onion",
    "4093": "Onion",
    "4078": "Corn",
    "4640": "Lettuce",
    "3082": "Broccoli",
    "4247": "Strawberry",
}


@pytest.mark.parametrize(("code", "commodity"), sorted(AUSTRALIAN_RETAIL_CODES.items()))
def test_common_retail_codes_resolve_to_expected_commodity(code: str, commodity: str) -> None:
    assert resolve_plu(code).commodity == commodity


def test_organic_prefix_is_stripped_and_flagged() -> None:
    conventional = resolve_plu("4011")
    organic = resolve_plu("94011")
    assert organic.commodity == conventional.commodity == "Banana"
    assert organic.organic is True
    assert conventional.organic is False
    assert organic.code == "4011"
    assert organic.raw_code == "94011"


def test_retired_gmo_prefix_resolves_as_conventional() -> None:
    retired = resolve_plu("84011")
    assert retired.commodity == "Banana"
    assert retired.organic is False


@pytest.mark.parametrize("raw", ["", "40", "401", "401111", "74011", "abcd", "40a1"])
def test_malformed_codes_are_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        normalize_code(raw)


def test_unassigned_code_raises_lookup_error() -> None:
    with pytest.raises(PluLookupError):
        resolve_plu("9999")


def test_whitespace_is_tolerated() -> None:
    assert resolve_plu(" 4011 ").commodity == "Banana"


def test_word_boundary_matching_keeps_pea_family_apart() -> None:
    """`pea` is a prefix of `peach` and `pear`; substring matching conflated them."""
    assert commodity_for_description("Retailer Assigned Peaches") == "Peach"
    assert commodity_for_description("Small Bartlett/Williams/WBC Pears") == "Pear"
    assert commodity_for_description("Peas") == "Pea"
    assert commodity_for_description("Peanuts") == "Peanut"


def test_specific_commodities_win_over_general_ones() -> None:
    assert commodity_for_description("Sweet Potato") == "Sweet potato"
    assert commodity_for_description("Spring Onions") == "Spring onion"
    assert commodity_for_description("Butternut Squash") == "Butternut pumpkin"
    assert commodity_for_description("Cherry - Red Tomatoes") == "Tomato"
    assert commodity_for_description("Brussels Sprouts") == "Brussels sprout"


def test_retailer_reservation_ranges_map_to_nothing() -> None:
    """These codes name no commodity by design and must not be forced to one."""
    assert commodity_for_description("Retailer Assigned for use with all other commodities") is None


def test_dataset_coverage_stays_above_threshold() -> None:
    """Guards against a refresh that silently drops the mapping's reach."""
    descriptions = plu_descriptions()
    assert len(descriptions) > 1400
    mapped = sum(1 for text in descriptions.values() if commodity_for_description(text))
    assert mapped / len(descriptions) > 0.70
