"""The FoodTaste 21-metric sensory standard.

Implements 《食物味道（觉）口感的评定标准（草案）》 — "Evaluation standard for
food taste and mouthfeel (draft)". Every metric is a 0-100 degree scale fixed by
two physical anchors: a substance defined as 0 degrees and a substance defined
as 100 degrees. A food is scored by comparison against those anchors, so a score
is a ratio against a named reference rather than an opinion.

Two things about the source document are worth recording, because both affect
how the scores are read:

1. Metric 6, 麻度, is glossed "Umami" in the draft. That gloss is wrong: 麻 is
   the tingling, numbing sensation of Sichuan pepper (a trigeminal response),
   while umami is 鲜度, metric 12, anchored on abalone extract. The two are
   separate metrics in the same document. This module keeps both and labels
   metric 6 Tingling.
2. Metric 17, moisture content, is not a comparative scale at all. It is a
   measured percentage of water by mass. It shares the 0-100 range with the
   other metrics but its unit is genuinely percent.

`derived` marks the metrics this system can compute from a food's composition
rather than a sensory panel; see `foodtaste_api.taste.derivation`.
"""

from dataclasses import dataclass
from typing import Literal

STANDARD_VERSION = "foodtaste-taste-standard-draft-1"
STANDARD_TITLE_ZH = "食物味道（觉）口感的评定标准（草案）"
STANDARD_TITLE_EN = "Evaluation standard for food taste and mouthfeel (draft)"

MetricGroup = Literal["taste", "aroma", "texture", "composition", "state"]


@dataclass(frozen=True)
class TasteMetric:
    """One 0-100 axis of the standard."""

    ordinal: int
    key: str
    name_en: str
    name_zh: str
    group: MetricGroup
    anchor_zero: str
    anchor_hundred: str
    reading: str
    """What a higher score means, in one clause."""

    derived: bool = False
    """True when this system computes the score from composition data."""

    note: str | None = None


METRICS: tuple[TasteMetric, ...] = (
    TasteMetric(
        1, "saltiness", "Saltiness", "咸味", "taste",
        "Pure water",
        "Saturated table-salt solution at 20 °C",
        "Higher is saltier",
        derived=True,
    ),
    TasteMetric(
        2, "sweetness", "Sweetness", "甜度", "taste",
        "Pure water",
        "Saturated sucrose solution at room temperature",
        "Higher is sweeter",
        derived=True,
    ),
    TasteMetric(
        3, "sourness", "Sourness / Tartness", "酸度", "taste",
        "No sour taste",
        "Lemon",
        "Higher is more sour",
    ),
    TasteMetric(
        4, "pungency", "Pungency (spiciness)", "辣味", "taste",
        "Sweet capsicum, no heat",
        "Bird's eye chilli (朝天椒)",
        "Higher is hotter",
        note=(
            "The draft notes that pungency is not confined to chillies: garlic, "
            "mustard, radish and pepper are scored on the same scale by comparison "
            "against the chilli anchor."
        ),
    ),
    TasteMetric(
        5, "bitterness", "Bitterness", "苦度", "taste",
        "No bitter taste",
        "Coptis chinensis root (黄连)",
        "Higher is more bitter",
    ),
    TasteMetric(
        6, "tingling", "Tingling (numbing)", "麻度", "taste",
        "No tingling",
        "Sichuan pepper (四川麻椒)",
        "Higher is more numbing",
        note=(
            "Glossed 'Umami' in the source draft. That is an error — 麻 is the "
            "trigeminal tingling of Sichuan pepper. Umami is metric 12, 鲜度."
        ),
    ),
    TasteMetric(
        7, "astringency", "Astringency", "涩度", "taste",
        "No astringency",
        "Alum (明矾)",
        "Higher is more mouth-drying",
    ),
    TasteMetric(
        8, "fishy_odour", "Fishy odour", "腥味", "aroma",
        "No fishy odour",
        "Concentrated houttuynia extract (鱼腥草)",
        "Higher is more fishy",
    ),
    TasteMetric(
        9, "greasiness", "Greasiness", "油腻度", "texture",
        "Fat-free food",
        "Peanut oil (花生油)",
        "Higher is more oily on the palate",
        derived=True,
        note=(
            "The draft gives the purpose plainly: high-oil foods such as peanuts "
            "and sesame should declare an oil content so people avoiding fat can "
            "choose on it."
        ),
    ),
    TasteMetric(
        10, "gaminess", "Gaminess", "膻度", "aroma",
        "No gamey odour",
        "Australian kangaroo meat",
        "Higher is more gamey",
        note=(
            "Applies to raw or unprocessed meat, where slaughter method changes "
            "the result. The 100-degree anchor is kangaroo."
        ),
    ),
    TasteMetric(
        11, "alkalinity", "Alkalinity", "碱度", "taste",
        "No alkaline taste",
        "Saturated soda solution",
        "Higher is more alkaline",
    ),
    TasteMetric(
        12, "savouriness", "Savouriness (umami)", "鲜度", "taste",
        "Tasteless food",
        "Abalone extract (鲍鱼提取物)",
        "Higher is more savoury",
    ),
    TasteMetric(
        13, "crispness", "Crispness", "脆度", "texture",
        "Not crisp",
        "White radish (白萝卜)",
        "Higher is crisper",
    ),
    TasteMetric(
        14, "aroma", "Aroma / Fragrance", "香度", "aroma",
        "Odourless food",
        "Sesame oil (香油)",
        "Higher is more fragrant",
    ),
    TasteMetric(
        15, "hardness", "Hardness", "硬度", "texture",
        "Butter",
        "Coconut shell",
        "Higher is harder",
    ),
    TasteMetric(
        16, "tenderness", "Tenderness", "嫩度", "texture",
        "Beef jerky",
        "Silken tofu (嫩豆腐)",
        "Higher is more tender",
    ),
    TasteMetric(
        17, "moisture", "Moisture content", "含水率", "composition",
        "No water",
        "All water",
        "Percent water by mass",
        derived=True,
        note=(
            "A measured percentage, not a comparison against a reference "
            "substance. The only metric in the standard with a physical unit."
        ),
    ),
    TasteMetric(
        18, "ripeness", "Ripeness", "成熟度", "state",
        "Unripe, or raw for cooked foods",
        "Fully ripe, or fully cooked",
        "Higher is riper or more cooked",
        note=(
            "Direction of preference is not fixed: ginger is wanted old, most "
            "vegetables young, and some foods are best at a midpoint. The draft's "
            "stated purpose is to let people choose on it, not to rank it."
        ),
    ),
    TasteMetric(
        19, "stickiness", "Tooth-stickiness", "粘牙度", "texture",
        "Not sticky",
        "Maltose / taffy (饴糖)",
        "Higher sticks to the teeth more",
    ),
    TasteMetric(
        20, "flakiness", "Flakiness / shortness", "酥度", "texture",
        "Not flaky",
        "Butter-tea shortness (酥油茶)",
        "Higher is more short and crumbly",
    ),
    TasteMetric(
        21, "chewiness", "Chewiness", "咀嚼度", "texture",
        "Tofu",
        "Beef jerky",
        "Higher takes more chewing",
    ),
)

METRICS_BY_KEY: dict[str, TasteMetric] = {metric.key: metric for metric in METRICS}
DERIVED_KEYS: tuple[str, ...] = tuple(metric.key for metric in METRICS if metric.derived)
PANEL_KEYS: tuple[str, ...] = tuple(metric.key for metric in METRICS if not metric.derived)


def metric(key: str) -> TasteMetric:
    try:
        return METRICS_BY_KEY[key]
    except KeyError as error:
        raise KeyError(f"{key!r} is not a metric of {STANDARD_VERSION}") from error


def clamp_score(value: float) -> float:
    """Constrain a score to the 0-100 degree range the standard defines."""
    return max(0.0, min(100.0, value))
