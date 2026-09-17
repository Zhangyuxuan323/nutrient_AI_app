"""IFPS PLU code resolution for loose produce.

Loose fruit and vegetables in Coles, Woolworths and IGA carry no barcode. They
carry an IFPS Price Look-Up sticker instead: a four-digit code, optionally
prefixed with `9` for certified organic. This module turns such a code into a
canonical commodity name that the food catalog can be keyed on.

The mapping is deliberately one-way and lossy. `4017` is "Large Granny Smith
Apples"; the catalog knows "Apple". Cultivar and size are preserved in the
provenance payload but do not change which nutrients are returned, because the
reference data is not resolved to cultivar level.
"""

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[4] / "data" / "plu" / "plu_codes.json"

ORGANIC_PREFIX = "9"
RETIRED_GMO_PREFIX = "8"

# Ordered most specific first: the first pattern that matches the lowercased PLU
# description wins. "sweet potato" must beat "potato" and "spring onion" must
# beat "onion", so ordering here is load-bearing.
#
# Patterns are matched on word boundaries, not as bare substrings. Substring
# matching silently resolves "Peaches" and "Pears" to Pea, because "pea" is a
# prefix of both. Each pattern spells its own plural (`peas?`, `tomato(?:es)?`).
COMMODITY_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Sweet potato", ("sweet potatoe?s?", "kumara", "yams?")),
    ("Spring onion", ("spring onions?", "green onions?", "scallions?", "shallots?")),
    ("Brussels sprout", ("brussels sprouts?",)),
    ("Snow pea", ("snow peas?", "sugar snap", "mangetout")),
    ("Green bean", ("green beans?", "string beans?", "runner beans?", "french beans?")),
    ("Bok choy", ("bok choy", "pak cho[iy]", "choy sum", "chinese cabbage", "yu choy")),
    ("Silverbeet", ("silverbeet", "swiss chard", "chard")),
    ("Custard apple", ("custard apples?", "cherimoya", "atemoya")),
    ("Pineapple", ("pineapples?",)),
    ("Rockmelon", ("cantaloupes?", "rockmelons?", "muskmelons?")),
    ("Honeydew melon", ("honeydew",)),
    ("Watermelon", ("watermelons?",)),
    ("Grapefruit", ("grapefruits?", "pomelos?")),
    ("Mandarin", ("tangerines?", "mandarins?", "clementines?", "satsumas?", "tangelos?")),
    ("Passionfruit", ("passion ?fruits?",)),
    ("Pomegranate", ("pomegranates?",)),
    ("Capsicum", ("capsicums?", "bell peppers?", "sweet peppers?")),
    ("Chilli", ("chill?ies", "chill?i", "chile", "jalapenos?", "habaneros?", "serranos?")),
    ("Butternut pumpkin", ("butternut",)),
    ("Pumpkin", ("pumpkins?", "squash(?:es)?", "gourds?")),
    ("Zucchini", ("zucchinis?", "courgettes?")),
    ("Eggplant", ("eggplants?", "aubergines?")),
    ("Beetroot", ("beetroots?", "beets?")),
    ("Parsnip", ("parsnips?",)),
    ("Swede", ("swedes?", "rutabagas?")),
    ("Turnip", ("turnips?",)),
    ("Radish", ("radish(?:es)?", "daikon")),
    ("Kohlrabi", ("kohlrabi",)),
    ("Leek", ("leeks?",)),
    ("Garlic", ("garlic",)),
    ("Ginger", ("ginger",)),
    ("Kale", ("kale",)),
    ("Spinach", ("spinach",)),
    ("Witlof", ("witlof", "belgian endive", "chicory", "endives?", "escarole", "radicchio")),
    ("Lettuce", ("lettuces?", "cos", "iceberg", "rocket", "arugula", "mesclun")),
    ("Celery", ("celery", "celeriac")),
    ("Asparagus", ("asparagus",)),
    ("Broccoli", ("broccolini", "broccoli")),
    ("Cauliflower", ("cauliflowers?",)),
    ("Cabbage", ("cabbages?",)),
    ("Mushroom", ("mushrooms?",)),
    ("Cucumber", ("cucumbers?",)),
    ("Tomato", ("tomato(?:es)?",)),
    ("Okra", ("okra",)),
    ("Fennel", ("fennel",)),
    ("Bean sprout", ("bean sprouts?", "sprouts?")),
    ("Corn", ("corn", "maize")),
    ("Potato", ("potatoe?s?",)),
    ("Onion", ("onions?",)),
    ("Carrot", ("carrots?",)),
    ("Avocado", ("avocadoe?s?",)),
    ("Banana", ("bananas?", "plantains?")),
    ("Apple", ("apples?",)),
    ("Pear", ("pears?", "nashi")),
    ("Quince", ("quinces?",)),
    ("Orange", ("oranges?",)),
    ("Lemon", ("lemons?",)),
    ("Lime", ("limes?",)),
    ("Grape", ("grapes?",)),
    ("Strawberry", ("strawberr(?:y|ies)",)),
    ("Blueberry", ("blueberr(?:y|ies)",)),
    ("Raspberry", ("raspberr(?:y|ies)",)),
    ("Blackberry", ("blackberr(?:y|ies)",)),
    ("Currant", ("currants?",)),
    ("Cherry", ("cherr(?:y|ies)",)),
    ("Peach", ("peach(?:es)?",)),
    ("Nectarine", ("nectarines?",)),
    ("Apricot", ("apricots?",)),
    ("Plum", ("plums?", "prunes?")),
    ("Mango", ("mangoe?s?",)),
    ("Kiwifruit", ("kiwi ?fruits?", "kiwis?")),
    ("Papaya", ("papayas?", "pawpaws?")),
    ("Persimmon", ("persimmons?",)),
    ("Fig", ("figs?",)),
    ("Date", ("dates?",)),
    ("Lychee", ("lychees?", "litchis?", "longans?", "rambutans?")),
    ("Dragon fruit", ("dragon ?fruits?", "pitahaya", "pitaya")),
    ("Guava", ("guavas?",)),
    ("Tamarillo", ("tamarillos?",)),
    ("Feijoa", ("feijoas?",)),
    ("Starfruit", ("star ?fruits?", "carambola")),
    ("Coconut", ("coconuts?",)),
    ("Artichoke", ("artichokes?",)),
    ("Rhubarb", ("rhubarb",)),
    ("Pea", ("peas?",)),
    ("Macadamia", ("macadamias?",)),
    ("Almond", ("almonds?",)),
    ("Walnut", ("walnuts?",)),
    ("Cashew", ("cashews?",)),
    ("Pistachio", ("pistachios?",)),
    ("Hazelnut", ("hazelnuts?", "filberts?")),
    ("Peanut", ("peanuts?",)),
    ("Basil", ("basil",)),
    ("Parsley", ("parsley",)),
    ("Coriander", ("coriander", "cilantro")),
    ("Mint", ("mint",)),
    ("Dill", ("dill",)),
)

COMPILED_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (commodity, re.compile(r"\b(?:" + "|".join(patterns) + r")\b"))
    for commodity, patterns in COMMODITY_PATTERNS
)


class PluLookupError(LookupError):
    """The code is well-formed but no commodity could be derived from it."""


@dataclass(frozen=True)
class PluResolution:
    """A PLU code resolved to a catalog commodity."""

    code: str
    """The four-digit IFPS code, with any grower prefix removed."""

    raw_code: str
    """Exactly what was scanned or typed, including a `9` or `8` prefix."""

    description: str
    """The IFPS description, e.g. "Large Granny Smith Apples"."""

    commodity: str
    """The catalog food name this maps to, e.g. "Apple"."""

    organic: bool
    """True when the scanned code carried the `9` organic prefix."""


def normalize_code(raw_code: str) -> tuple[str, bool]:
    """Strip whitespace and any grower prefix, returning (code, organic).

    Raises ValueError when the input is not a PLU code at all.
    """
    digits = re.sub(r"\s+", "", raw_code)
    if not digits.isdigit():
        raise ValueError("A PLU code contains only digits")
    if len(digits) == 4:
        return digits, False
    if len(digits) == 5 and digits[0] == ORGANIC_PREFIX:
        return digits[1:], True
    if len(digits) == 5 and digits[0] == RETIRED_GMO_PREFIX:
        # The `8` prefix was withdrawn by IFPS and reassigned; treat the code as
        # conventional rather than rejecting a sticker that may still be in use.
        return digits[1:], False
    raise ValueError("A PLU code is 4 digits, or 5 digits starting with 8 or 9")


@lru_cache(maxsize=1)
def plu_descriptions() -> dict[str, str]:
    with DATA_PATH.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):  # pragma: no cover - guards a bad refresh
        raise ValueError("plu_codes.json must be an object mapping code to description")
    return {str(code): str(description) for code, description in payload.items()}


def commodity_for_description(description: str) -> str | None:
    """Derive a catalog commodity name from an IFPS description.

    Returns None for the "Retailer Assigned for use with all other commodities"
    reservation ranges, which name no commodity by design.
    """
    haystack = description.lower()
    for commodity, pattern in COMPILED_PATTERNS:
        if pattern.search(haystack):
            return commodity
    return None


def resolve_plu(raw_code: str) -> PluResolution:
    """Resolve a scanned or typed PLU code to a catalog commodity.

    Raises ValueError for a malformed code and PluLookupError when the code is
    unassigned or maps to a commodity the catalog does not carry.
    """
    code, organic = normalize_code(raw_code)
    description = plu_descriptions().get(code)
    if description is None:
        raise PluLookupError(f"PLU {code} is not an assigned IFPS code")
    commodity = commodity_for_description(description)
    if commodity is None:
        raise PluLookupError(f"PLU {code} ({description}) has no catalog commodity")
    return PluResolution(
        code=code,
        raw_code=re.sub(r"\s+", "", raw_code),
        description=description,
        commodity=commodity,
        organic=organic,
    )
