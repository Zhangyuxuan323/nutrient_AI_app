"""Parse the barcode forms Australian supermarkets actually print.

Three kinds of symbol matter for fresh food in Coles, Woolworths and IGA, and
only the first is a plain product lookup:

1. **A trade-item EAN-13/UPC.** A fixed-weight pack: a 1 kg bag of carrots, a
   punnet of strawberries. The number identifies the product; weight is fixed
   and implied. Resolvable through Open Food Facts.

2. **An in-store variable-weight EAN-13.** Printed at the deli, butcher or
   scale. GS1 reserves prefixes `02` and `20`-`29` for this: the number is
   meaningful only inside that retailer, and the last digits carry the weight or
   price the scale measured. Not resolvable externally — but the embedded weight
   is worth extracting, because it is the exact mass of the item in the shopper's
   hand.

3. **A GS1 DataMatrix or GS1-128 element string.** What Woolworths is moving to
   for variable-weight items. Carries a real GTIN *and* the net weight, packing
   date and price as Application Identifiers. This is the good case: a globally
   resolvable identity plus a measured weight.

Extracting weight from 2 and 3 removes the manual "how many grams?" step, which
is the single largest source of error in a food diary.
"""

import re
from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import unquote

GS1_SEPARATOR = "\x1d"  # FNC1, how a scanner renders a variable-length field end

# Application Identifiers this parser understands. Fixed-length AIs only need a
# length; variable-length ones terminate at FNC1 or end of string.
FIXED_LENGTH_AIS: dict[str, int] = {
    "00": 18,  # SSCC
    "01": 14,  # GTIN
    "02": 14,  # GTIN of contained trade items
    "11": 6,  # production date YYMMDD
    "13": 6,  # packaging date
    "15": 6,  # best before date
    "16": 6,  # sell by date
    "17": 6,  # expiration date
    "20": 2,  # product variant
}
# AIs whose last digit is an implied decimal position, e.g. 3103 = kilograms
# with three decimals. Value is the field length after the 4-digit AI.
DECIMAL_AI_PREFIXES: dict[str, int] = {
    "310": 6,  # net weight, kilograms
    "311": 6,  # length, metres
    "315": 6,  # net volume, litres
    "320": 6,  # net weight, pounds
    "392": 15,  # amount payable, variable length up to 15
    "393": 18,  # amount payable with ISO currency
}
VARIABLE_LENGTH_AIS = {"10", "21", "240", "241", "30", "37"}

POUND_TO_GRAMS = Decimal("453.59237")


@dataclass(frozen=True)
class ParsedBarcode:
    """What a scanned symbol yielded."""

    kind: str
    """`trade_item`, `in_store_variable_weight`, or `gs1_element_string`."""

    gtin: str | None
    """A globally resolvable GTIN, when the symbol carries one."""

    in_store_item_code: str | None
    """The retailer-local item number, for in-store variable-weight codes."""

    net_weight_g: Decimal | None
    """Measured net weight in grams, when the symbol carries one."""

    price_cents: int | None
    lot_code: str | None
    best_before: str | None
    """YYMMDD as printed, not parsed into a date; `00` days are legal in GS1."""

    measure_ambiguous: bool
    """True when the symbol's numeric field could be weight OR price.

    In-store EAN-13 codes carry a five-digit measure whose meaning is a
    retailer configuration, not part of the symbol. Australian store scales
    most often encode price. Callers must not silently treat an ambiguous
    measure as a weight; offer it for confirmation instead.
    """

    raw: str


def ean13_check_digit(twelve: str) -> int:
    total = sum(int(digit) * (3 if index % 2 else 1) for index, digit in enumerate(twelve))
    return (10 - total % 10) % 10


def is_valid_ean13(value: str) -> bool:
    return (
        len(value) == 13
        and value.isdigit()
        and int(value[12]) == ean13_check_digit(value[:12])
    )


def is_in_store_prefix(value: str) -> bool:
    """True for the GS1 restricted-distribution prefixes used by store scales."""
    if len(value) != 13 or not value.isdigit():
        return False
    return value.startswith("02") or value[:2] in {f"2{digit}" for digit in "0123456789"}


def parse_in_store_ean13(value: str) -> ParsedBarcode | None:
    """Pull the item code and embedded measure out of a store-printed EAN-13.

    The layout is `PPIIIII MMMMM C`: two prefix digits, a five-digit item code,
    a five-digit measure and a check digit. Whether the measure is grams or
    cents is a retailer setting that is not encoded in the symbol, so both
    readings are reported and the caller decides.
    """
    if not is_in_store_prefix(value):
        return None
    item_code = value[2:7]
    measure = value[7:12]
    measure_value = int(measure)
    # A five-digit field reading as grams tops out at 99.999 kg; as cents it
    # tops out at $999.99. Both are plausible, so carry both.
    return ParsedBarcode(
        kind="in_store_variable_weight",
        gtin=None,
        in_store_item_code=item_code,
        net_weight_g=Decimal(measure_value) if measure_value else None,
        price_cents=measure_value if measure_value else None,
        lot_code=None,
        best_before=None,
        measure_ambiguous=True,
        raw=value,
    )


def _split_element_string(data: str) -> list[tuple[str, str]]:
    """Split a GS1 element string into (ai, value) pairs."""
    text = data.replace("␝", GS1_SEPARATOR)
    if text.startswith("]"):  # symbology identifier, e.g. ]d2 or ]C1
        text = text[3:]
    pairs: list[tuple[str, str]] = []
    index = 0
    while index < len(text):
        if text[index] == GS1_SEPARATOR:
            index += 1
            continue
        matched = False
        for ai_length in (2, 3, 4):
            candidate = text[index : index + ai_length]
            if len(candidate) < ai_length:
                continue
            if candidate in FIXED_LENGTH_AIS:
                length = FIXED_LENGTH_AIS[candidate]
                pairs.append((candidate, text[index + ai_length : index + ai_length + length]))
                index += ai_length + length
                matched = True
                break
            if ai_length == 4 and candidate[:3] in DECIMAL_AI_PREFIXES:
                length = DECIMAL_AI_PREFIXES[candidate[:3]]
                field = text[index + 4 : index + 4 + length]
                terminator = field.find(GS1_SEPARATOR)
                if terminator >= 0:
                    field = field[:terminator]
                pairs.append((candidate, field))
                index += 4 + len(field)
                matched = True
                break
            if candidate in VARIABLE_LENGTH_AIS:
                rest = text[index + ai_length :]
                terminator = rest.find(GS1_SEPARATOR)
                field = rest if terminator < 0 else rest[:terminator]
                pairs.append((candidate, field))
                index += ai_length + len(field)
                matched = True
                break
        if not matched:
            break  # unrecognised AI: stop rather than mis-slice the remainder
    return pairs


def parse_gs1_element_string(data: str) -> ParsedBarcode | None:
    """Parse a GS1 DataMatrix / GS1-128 payload into its identifiers."""
    pairs = _split_element_string(data)
    if not pairs:
        return None
    return _from_pairs(pairs, data)


def _from_pairs(pairs: list[tuple[str, str]], raw: str) -> ParsedBarcode | None:
    fields = dict(pairs)
    gtin = fields.get("01")
    if gtin is not None and not gtin.isdigit():
        return None

    net_weight_g: Decimal | None = None
    price_cents: int | None = None
    for ai, value in pairs:
        if not value.isdigit():
            continue
        if ai.startswith("310"):  # kilograms, last AI digit is the decimal place
            net_weight_g = Decimal(value).scaleb(-int(ai[3])) * 1000
        elif ai.startswith("320"):  # pounds
            net_weight_g = Decimal(value).scaleb(-int(ai[3])) * POUND_TO_GRAMS
        elif ai.startswith("392"):
            price_cents = int(Decimal(value).scaleb(-int(ai[3])) * 100)

    if gtin is None and net_weight_g is None:
        return None
    return ParsedBarcode(
        kind="gs1_element_string",
        gtin=gtin.lstrip("0").zfill(13) if gtin else None,
        in_store_item_code=None,
        net_weight_g=net_weight_g.quantize(Decimal("0.001")) if net_weight_g else None,
        price_cents=price_cents,
        lot_code=fields.get("10"),
        best_before=fields.get("15") or fields.get("17"),
        measure_ambiguous=False,
        raw=raw,
    )


DIGITAL_LINK = re.compile(r"^https?://[^/]+/(?P<path>.+)$", re.IGNORECASE)


def parse_digital_link(url: str) -> ParsedBarcode | None:
    """Parse a GS1 Digital Link URI, e.g. https://id.gs1.org/01/09312345678907/3103/000850.

    Digital Link spells the same Application Identifiers as path segment pairs,
    so a Woolworths QR code carries the same GTIN and net weight a DataMatrix
    would.
    """
    match = DIGITAL_LINK.match(url.strip())
    if match is None:
        return None
    segments = [segment for segment in unquote(match.group("path")).split("/") if segment]
    pairs: list[tuple[str, str]] = []
    for index in range(0, len(segments) - 1, 2):
        key, candidate = segments[index], segments[index + 1]
        if key.isdigit() and 2 <= len(key) <= 4:
            pairs.append((key, candidate.split("?")[0]))
    if not pairs:
        return None
    return _from_pairs(pairs, url)


def parse(scheme: str, value: str) -> ParsedBarcode | None:
    """Parse any scanned identifier into whatever it actually carries."""
    text = value.strip()
    if not text:
        return None
    if scheme in {"gs1", "data_matrix", "qr"} or GS1_SEPARATOR in text:
        if text.lower().startswith(("http://", "https://")):
            parsed = parse_digital_link(text)
        else:
            parsed = parse_gs1_element_string(text)
        if parsed is not None:
            return parsed
    if scheme in {"ean_13", "upc_a"} and re.fullmatch(r"\d{12,13}", text):
        thirteen = text.zfill(13)
        in_store = parse_in_store_ean13(thirteen)
        if in_store is not None:
            return in_store
        return ParsedBarcode(
            kind="trade_item",
            gtin=thirteen,
            in_store_item_code=None,
            net_weight_g=None,
            price_cents=None,
            lot_code=None,
            best_before=None,
            measure_ambiguous=False,
            raw=text,
        )
    return None
