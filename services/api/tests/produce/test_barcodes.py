from decimal import Decimal

import pytest
from foodtaste_api.produce.barcodes import (
    GS1_SEPARATOR,
    ean13_check_digit,
    is_in_store_prefix,
    is_valid_ean13,
    parse,
)


def test_australian_trade_item_parses_as_a_plain_gtin() -> None:
    parsed = parse("ean_13", "9300601001019")
    assert parsed is not None
    assert parsed.kind == "trade_item"
    assert parsed.gtin == "9300601001019"
    assert parsed.net_weight_g is None
    assert parsed.measure_ambiguous is False


@pytest.mark.parametrize("prefix", ["02", "20", "23", "25", "29"])
def test_restricted_distribution_prefixes_are_recognised(prefix: str) -> None:
    assert is_in_store_prefix(f"{prefix}12345018500") is True


@pytest.mark.parametrize("prefix", ["93", "50", "01", "19", "30"])
def test_normal_prefixes_are_not_in_store_codes(prefix: str) -> None:
    assert is_in_store_prefix(f"{prefix}12345018500") is False


def test_in_store_code_yields_item_and_an_ambiguous_measure() -> None:
    parsed = parse("ean_13", "0212345018500")
    assert parsed is not None
    assert parsed.kind == "in_store_variable_weight"
    assert parsed.gtin is None
    assert parsed.in_store_item_code == "12345"
    # 01850 reads as 1850 g or $18.50; the symbol does not say which.
    assert parsed.net_weight_g == Decimal(1850)
    assert parsed.price_cents == 1850
    assert parsed.measure_ambiguous is True


def test_gs1_datamatrix_carries_gtin_and_measured_weight() -> None:
    parsed = parse("data_matrix", "01931234567890123103000850")
    assert parsed is not None
    assert parsed.kind == "gs1_element_string"
    assert parsed.gtin == "93123456789012"
    assert parsed.net_weight_g == Decimal("850.000")
    assert parsed.measure_ambiguous is False


def test_gs1_variable_length_fields_terminate_at_the_separator() -> None:
    payload = "01931234567890123103001250" + GS1_SEPARATOR + "10LOT42" + GS1_SEPARATOR + "15260930"
    parsed = parse("data_matrix", payload)
    assert parsed is not None
    assert parsed.gtin == "93123456789012"
    assert parsed.net_weight_g == Decimal("1250.000")
    assert parsed.lot_code == "LOT42"
    assert parsed.best_before == "260930"


def test_implied_decimal_position_is_honoured() -> None:
    """3103 is kilograms to three places; 3101 is kilograms to one."""
    three = parse("data_matrix", "3103001250")
    one = parse("data_matrix", "3101001250")
    assert three is not None and three.net_weight_g == Decimal("1250.000")
    assert one is not None and one.net_weight_g == Decimal("125000.000")


def test_pound_weights_convert_to_grams() -> None:
    parsed = parse("data_matrix", "3202000100")  # 1.00 lb
    assert parsed is not None
    assert parsed.net_weight_g == Decimal("453.592")


def test_gs1_digital_link_carries_the_same_fields() -> None:
    parsed = parse("qr", "https://id.gs1.org/01/09312345678907/3103/000850")
    assert parsed is not None
    assert parsed.gtin == "9312345678907"
    assert parsed.net_weight_g == Decimal("850.000")


def test_a_plain_url_is_not_a_barcode() -> None:
    assert parse("qr", "https://example.com/not-a-barcode") is None


def test_empty_input_is_rejected() -> None:
    assert parse("ean_13", "   ") is None


def test_check_digit_validation() -> None:
    assert ean13_check_digit("930060100101") == 9
    assert is_valid_ean13("9300601001019") is True
    assert is_valid_ean13("9300601001018") is False
    assert is_valid_ean13("93006010010") is False
