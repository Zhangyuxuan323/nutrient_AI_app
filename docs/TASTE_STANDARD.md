# The 21-metric taste standard

Implementation of 《食物味道（觉）口感的评定标准（草案）》 — "Evaluation standard for
food taste and mouthfeel (draft)".

Nutrition labels record what a food is made of. Nothing on a label records what
it is like to eat. This standard proposes twenty-one sensory qualities, each on
a 0–100 degree scale, and — the load-bearing idea — pins each scale to two
**physical substances**. 100° sweetness is a saturated sucrose solution. 100°
gaminess is kangaroo meat. 100° bitterness is Coptis root. A score is therefore
a ratio against something nameable, not an opinion.

Code: `services/api/foodtaste_api/taste/`.

| Module | Holds |
| --- | --- |
| `standard.py` | The 21 metric definitions, their anchors, and which are derivable |
| `derivation.py` | The transfer functions for the four computable metrics |
| `panel.py` | Editorial seed scores for the 17 panel-assessed metrics |
| `profiles.py` | Assembles a food's full profile, marking each score's provenance |
| `attributes.py` | Derives the catalog's taste/texture tags from the scores |

## Two corrections to the source draft

Both are recorded in `standard.py` and surfaced through the API, because both
change how a score reads:

1. **Metric 6, 麻度, is glossed "Umami" in the draft.** That is wrong. 麻 is the
   tingling, numbing trigeminal sensation of Sichuan pepper. Umami is metric 12,
   鲜度, anchored on abalone extract. They are separate metrics in the same
   document. This implementation keeps both and labels metric 6 *Tingling*.
2. **Metric 17, moisture content, is not a comparative scale.** It is a measured
   percentage of water by mass. It shares the 0–100 range but its unit is
   genuinely percent, not degrees against a reference substance.

## Four metrics measure themselves

Where the 100° anchor has a known composition, the comparison stops being
sensory and becomes division. These fall out of a nutrient panel the system
already stores:

| Metric | Formula | 100° anchor |
| --- | --- | --- |
| Saltiness 咸味 | `sodium_g / 10.39 × 100` | Saturated brine at 20 °C is 26.4 g NaCl per 100 g of solution; NaCl is 39.34% sodium, giving 10.39 g sodium |
| Sweetness 甜度 | `sugars_g / 67.0 × 100` | Sucrose solubility at 20 °C gives ≈67 g per 100 g of saturated solution |
| Greasiness 油腻度 | `fat_g / 100 × 100` | Peanut oil, fat throughout |
| Moisture 含水率 | `100 − (protein + fat + carbohydrate + fibre + ash)` | Water by difference; ash is a per-category typical value |

Moisture-by-difference is checked against published water content in
`tests/taste/test_standard.py`: a raw banana computes to 75.3% against a
published 74.9%.

These are computed at read time and never stored, so a corrected composition
value propagates to every score immediately. Where an input is missing the
metric is returned **unknown**, not zero — `moisture` refuses to compute from a
partial macronutrient set, because a missing component would silently read as
water.

## The other seventeen

`panel.py` carries editorial reference scores for 40 foods across the metrics
that apply to each. They are placed on the standard's anchored scales to show
the shape of the thing; they are **not** the output of a trained sensory panel.
Every API response labels a score `computed`, `seed`, or `unassessed`, so no
consumer can confuse the two. A food scores only the metrics that apply to it —
an apple has no gaminess score, and that absence is recorded as unknown.

Replacing the seed scores with real panel data is the next step, and needs no
schema change: `panel.py` is a plain lookup keyed by food name.

## Tags are derived, never written

`Food.taste_attributes` and `Food.texture_attributes` used to be hand-written
per food and could disagree with anything else the system knew. They are now
thresholds over the profile (`attributes.py`), recomputed whenever the catalog
loads. A food tagged `sour` has a sourness score at or above 30°, by
construction.

## API

```
GET  /api/v1/taste/standard              the 21 metrics with their anchors
GET  /api/v1/taste/profiles              every catalog food, scored
GET  /api/v1/foods/{food_id}/taste-profile   one food's 21 scores
```

Each score carries `assessment` (`computed` / `seed` / `unassessed`) and, where
computed, a `basis` string stating the arithmetic that produced it.

## Where it is shown

- **In the app:** `apps/mobile/src/TasteProfileView.tsx` renders the scored
  metrics on the confirm screen, bar-coloured by provenance, with the anchors
  explained on expand.
- **On the web:** an interactive demonstration published at
  <https://claude.ai/artifact/AE6VzbSVaLhu7HH2gJUAce> — the anchored ruler, the
  21-metric register, per-food signatures, the worked arithmetic, and a query
  tool that filters foods by taste target. Self-contained: it embeds a snapshot
  of the profiles and calls no API, so it opens anywhere without an install.

To regenerate the demo's embedded data after changing the standard, the panel
scores or the food reference, re-export `/api/v1/taste/standard` and
`/api/v1/taste/profiles` and rebuild the page.
