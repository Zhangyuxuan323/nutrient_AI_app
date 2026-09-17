"""Seed sensory scores for the seventeen panel-assessed metrics.

These are reference scores for a representative slice of the catalog, placed on
the standard's anchored scales so the demo has something real to show. They are
an editorial first pass, not the output of a trained sensory panel, and the API
reports them with `assessment: "seed"` so nothing downstream can mistake them
for measured data.

A food scores only the metrics that apply to it. An apple has no gaminess score,
and that absence is recorded as unknown rather than as zero, matching how the
rest of this system treats missing nutrients.
"""

PANEL_VERSION = "taste-panel-seed-1"

# key -> {metric: degrees}. Only panel-assessed metrics appear here; saltiness,
# sweetness, greasiness and moisture are computed in `derivation`.
SEED_SCORES: dict[str, dict[str, float]] = {
    # --- Fruit -----------------------------------------------------------
    "Apple": {
        "sourness": 22, "bitterness": 2, "astringency": 8, "savouriness": 3,
        "crispness": 78, "aroma": 28, "hardness": 18, "tenderness": 30,
        "ripeness": 75, "chewiness": 22, "stickiness": 6,
    },
    "Banana": {
        "sourness": 6, "bitterness": 2, "astringency": 10, "savouriness": 4,
        "crispness": 4, "aroma": 45, "hardness": 5, "tenderness": 82,
        "ripeness": 80, "chewiness": 15, "stickiness": 28,
    },
    "Lemon": {
        "sourness": 100, "bitterness": 18, "astringency": 20, "savouriness": 2,
        "crispness": 12, "aroma": 62, "hardness": 8, "tenderness": 55,
        "ripeness": 70, "chewiness": 14, "stickiness": 4,
    },
    "Orange": {
        "sourness": 38, "bitterness": 6, "astringency": 8, "savouriness": 3,
        "crispness": 18, "aroma": 58, "hardness": 6, "tenderness": 68,
        "ripeness": 78, "chewiness": 16, "stickiness": 5,
    },
    "Grapefruit": {
        "sourness": 52, "bitterness": 34, "astringency": 18, "savouriness": 3,
        "crispness": 16, "aroma": 48, "hardness": 6, "tenderness": 66,
        "ripeness": 74, "chewiness": 16, "stickiness": 4,
    },
    "Strawberry": {
        "sourness": 30, "bitterness": 2, "astringency": 6, "savouriness": 3,
        "crispness": 14, "aroma": 70, "hardness": 4, "tenderness": 80,
        "ripeness": 82, "chewiness": 10, "stickiness": 8,
    },
    "Watermelon": {
        "sourness": 4, "bitterness": 1, "astringency": 2, "savouriness": 2,
        "crispness": 34, "aroma": 22, "hardness": 4, "tenderness": 86,
        "ripeness": 80, "chewiness": 6, "stickiness": 3,
    },
    "Mango": {
        "sourness": 18, "bitterness": 2, "astringency": 12, "savouriness": 4,
        "crispness": 6, "aroma": 74, "hardness": 4, "tenderness": 84,
        "ripeness": 85, "chewiness": 14, "stickiness": 22,
    },
    "Date": {
        "sourness": 3, "bitterness": 2, "astringency": 6, "savouriness": 6,
        "crispness": 2, "aroma": 52, "hardness": 22, "tenderness": 48,
        "ripeness": 95, "chewiness": 58, "stickiness": 74,
    },
    "Avocado": {
        "sourness": 3, "bitterness": 4, "astringency": 4, "savouriness": 14,
        "crispness": 2, "aroma": 26, "hardness": 6, "tenderness": 78,
        "ripeness": 78, "chewiness": 12, "stickiness": 10,
    },
    "Persimmon": {
        "sourness": 4, "bitterness": 3, "astringency": 46, "savouriness": 3,
        "crispness": 30, "aroma": 40, "hardness": 12, "tenderness": 70,
        "ripeness": 72, "chewiness": 16, "stickiness": 20,
    },
    # --- Vegetables ------------------------------------------------------
    "Carrot": {
        "sourness": 3, "bitterness": 8, "pungency": 2, "astringency": 6,
        "savouriness": 8, "crispness": 82, "aroma": 26, "hardness": 42,
        "tenderness": 18, "ripeness": 60, "chewiness": 42,
    },
    "Radish": {
        "sourness": 3, "bitterness": 12, "pungency": 26, "astringency": 10,
        "savouriness": 5, "crispness": 92, "aroma": 20, "hardness": 34,
        "tenderness": 22, "ripeness": 55, "chewiness": 32,
    },
    "Cucumber": {
        "sourness": 2, "bitterness": 6, "pungency": 1, "astringency": 4,
        "savouriness": 4, "crispness": 74, "aroma": 18, "hardness": 16,
        "tenderness": 58, "ripeness": 50, "chewiness": 16,
    },
    "Celery": {
        "sourness": 2, "bitterness": 14, "pungency": 2, "astringency": 8,
        "savouriness": 10, "crispness": 80, "aroma": 32, "hardness": 26,
        "tenderness": 24, "ripeness": 55, "chewiness": 46,
    },
    "Broccoli": {
        "sourness": 2, "bitterness": 28, "pungency": 4, "astringency": 10,
        "savouriness": 16, "crispness": 46, "aroma": 30, "hardness": 30,
        "tenderness": 34, "ripeness": 55, "chewiness": 36,
    },
    "Kale": {
        "sourness": 2, "bitterness": 38, "pungency": 6, "astringency": 22,
        "savouriness": 12, "crispness": 30, "aroma": 28, "hardness": 24,
        "tenderness": 26, "ripeness": 50, "chewiness": 48,
    },
    "Spinach": {
        "sourness": 2, "bitterness": 18, "pungency": 2, "astringency": 26,
        "savouriness": 18, "crispness": 12, "aroma": 20, "hardness": 4,
        "tenderness": 76, "ripeness": 45, "chewiness": 18,
    },
    "Tomato": {
        "sourness": 34, "bitterness": 4, "pungency": 1, "astringency": 4,
        "savouriness": 42, "crispness": 22, "aroma": 44, "hardness": 8,
        "tenderness": 72, "ripeness": 80, "chewiness": 14,
    },
    "Capsicum": {
        "sourness": 6, "bitterness": 10, "pungency": 0, "astringency": 4,
        "savouriness": 10, "crispness": 76, "aroma": 34, "hardness": 22,
        "tenderness": 34, "ripeness": 70, "chewiness": 24,
    },
    "Chilli": {
        "sourness": 6, "bitterness": 8, "pungency": 62, "astringency": 6,
        "savouriness": 8, "crispness": 66, "aroma": 44, "hardness": 20,
        "tenderness": 34, "ripeness": 75, "chewiness": 24,
    },
    "Onion": {
        "sourness": 4, "bitterness": 12, "pungency": 34, "astringency": 10,
        "savouriness": 24, "crispness": 70, "aroma": 56, "hardness": 24,
        "tenderness": 40, "ripeness": 60, "chewiness": 28,
    },
    "Garlic": {
        "sourness": 3, "bitterness": 16, "pungency": 48, "astringency": 12,
        "savouriness": 38, "crispness": 40, "aroma": 88, "hardness": 34,
        "tenderness": 26, "ripeness": 65, "chewiness": 34,
    },
    "Ginger": {
        "sourness": 4, "bitterness": 14, "pungency": 44, "astringency": 18,
        "savouriness": 12, "crispness": 34, "aroma": 78, "hardness": 40,
        "tenderness": 16, "ripeness": 70, "chewiness": 62,
    },
    "Potato": {
        "sourness": 1, "bitterness": 4, "pungency": 0, "astringency": 4,
        "savouriness": 14, "crispness": 30, "aroma": 14, "hardness": 36,
        "tenderness": 24, "ripeness": 60, "chewiness": 38,
    },
    "Mushroom": {
        "sourness": 2, "bitterness": 8, "pungency": 0, "astringency": 6,
        "savouriness": 56, "crispness": 18, "aroma": 46, "hardness": 14,
        "tenderness": 58, "ripeness": 55, "chewiness": 40,
    },
    # --- Meat, seafood, egg ----------------------------------------------
    "Beef rump steak": {
        "sourness": 1, "bitterness": 4, "savouriness": 62, "gaminess": 16,
        "fishy_odour": 2, "aroma": 54, "hardness": 40, "tenderness": 44,
        "ripeness": 50, "chewiness": 66,
    },
    "Beef mince (lean)": {
        "sourness": 1, "bitterness": 3, "savouriness": 58, "gaminess": 14,
        "fishy_odour": 2, "aroma": 48, "hardness": 24, "tenderness": 58,
        "ripeness": 50, "chewiness": 48,
    },
    "Lamb loin chop": {
        "sourness": 1, "bitterness": 4, "savouriness": 60, "gaminess": 46,
        "fishy_odour": 2, "aroma": 62, "hardness": 36, "tenderness": 50,
        "ripeness": 50, "chewiness": 60,
    },
    "Kangaroo fillet": {
        "sourness": 2, "bitterness": 8, "savouriness": 66, "gaminess": 100,
        "fishy_odour": 4, "aroma": 64, "hardness": 42, "tenderness": 40,
        "ripeness": 50, "chewiness": 70,
    },
    "Chicken breast": {
        "sourness": 1, "bitterness": 2, "savouriness": 40, "gaminess": 6,
        "fishy_odour": 2, "aroma": 26, "hardness": 26, "tenderness": 62,
        "ripeness": 50, "chewiness": 50,
    },
    "Pork belly": {
        "sourness": 1, "bitterness": 2, "savouriness": 48, "gaminess": 18,
        "fishy_odour": 2, "aroma": 52, "hardness": 14, "tenderness": 74,
        "ripeness": 50, "chewiness": 40,
    },
    "Bacon (middle rasher)": {
        "sourness": 2, "bitterness": 4, "savouriness": 78, "gaminess": 10,
        "fishy_odour": 2, "aroma": 80, "hardness": 22, "tenderness": 52,
        "ripeness": 50, "chewiness": 54,
    },
    "Salmon fillet (Atlantic)": {
        "sourness": 2, "bitterness": 3, "savouriness": 58, "gaminess": 8,
        "fishy_odour": 34, "aroma": 50, "hardness": 16, "tenderness": 76,
        "ripeness": 50, "chewiness": 34,
    },
    "Prawn (green)": {
        "sourness": 2, "bitterness": 4, "savouriness": 64, "gaminess": 6,
        "fishy_odour": 28, "aroma": 44, "hardness": 22, "tenderness": 60,
        "ripeness": 50, "chewiness": 52,
    },
    "Egg (chicken)": {
        "sourness": 1, "bitterness": 2, "savouriness": 34, "gaminess": 8,
        "fishy_odour": 6, "aroma": 30, "hardness": 8, "tenderness": 80,
        "ripeness": 50, "chewiness": 22,
    },
    # --- Nuts and spreads -------------------------------------------------
    "Almond": {
        "sourness": 1, "bitterness": 10, "astringency": 18, "savouriness": 12,
        "crispness": 64, "aroma": 48, "hardness": 66, "tenderness": 6,
        "ripeness": 70, "chewiness": 62, "flakiness": 30,
    },
    "Macadamia": {
        "sourness": 1, "bitterness": 4, "astringency": 6, "savouriness": 14,
        "crispness": 56, "aroma": 54, "hardness": 58, "tenderness": 12,
        "ripeness": 70, "chewiness": 50, "flakiness": 44,
    },
    "Peanut butter": {
        "sourness": 1, "bitterness": 6, "astringency": 10, "savouriness": 32,
        "crispness": 2, "aroma": 72, "hardness": 8, "tenderness": 64,
        "ripeness": 70, "chewiness": 36, "stickiness": 68,
    },
    "Coconut": {
        "sourness": 2, "bitterness": 4, "astringency": 8, "savouriness": 8,
        "crispness": 44, "aroma": 62, "hardness": 46, "tenderness": 20,
        "ripeness": 75, "chewiness": 64, "flakiness": 26,
    },
}
