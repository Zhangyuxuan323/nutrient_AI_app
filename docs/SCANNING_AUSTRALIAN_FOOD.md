# Scanning Australian fruit, vegetables and meat

The scanner used to accept barcodes only. That misses the category this product
is built around: **loose fruit and vegetables in Coles, Woolworths and IGA have
no barcode.** There is nothing for the camera to read.

Four kinds of identifier now resolve, and they are genuinely different problems.

## 1. PLU codes — loose produce

Loose produce carries an IFPS Price Look-Up sticker: four digits, optionally
prefixed `9` for certified organic. `4011` is a banana. `94011` is an organic
banana. The retired `8` prefix (GMO) is accepted and treated as conventional,
because stickers using it may still be in circulation.

- Dataset: `data/plu/plu_codes.json`, 1520 codes, MIT-licensed, from
  [ankane/plu](https://github.com/ankane/plu). See `data/plu/ATTRIBUTION.md`.
- Mapping: `foodtaste_api/produce/plu.py` reduces an IFPS description to a
  catalog commodity — "Large Granny Smith Apples" becomes `Apple`. 1130 of 1520
  codes map; of the remainder, 269 are retailer reservation ranges that name no
  commodity by design.
- Entry: `apps/mobile/src/ProduceCodeEntry.tsx`, a numeric keypad. The code is
  printed as digits, so it is typed, not scanned.

The mapping is lossy on purpose. Cultivar and size are preserved in the scan
context and shown to the user — "This code names a specific cultivar. Nutrients
are for Apple generally, not for that cultivar" — rather than implying a
precision the reference data does not have.

Pattern matching is on **word boundaries**, not substrings. Substring matching
resolves "Peaches" and "Pears" to `Pea`, because `pea` is a prefix of both;
`tests/produce/test_plu.py` locks that behaviour down.

## 2. Trade-item barcodes — packaged food

A normal EAN-13/UPC goes to the existing provider chain: the local fixture, then
Open Food Facts. OFF covers Australian products well enough to be useful —
verified live against real GTINs during development, e.g. `9415835801905`
(Zespri SunGold kiwifruit), `9310061550101` (McKenzie's desiccated coconut).
Coverage is community-contributed and uneven; unknown nutrients stay unknown.

## 3. GS1 element strings — weighed packs, including meat

Woolworths is moving variable-weight items to GS1 DataMatrix, which carries a
real GTIN **and** the scale's measured net weight as Application Identifier
`310n`, plus lot and best-before. `foodtaste_api/produce/barcodes.py` parses
element strings, GS1-128 and GS1 Digital Link URIs.

This is the best case and the answer for meat: the label states the exact mass
of the pack, so the portion is measured rather than estimated. The app fills the
amount in and says where it came from.

## 4. In-store variable-weight EAN-13 — refused, but not silently

GS1 reserves prefixes `02` and `20`–`29` for store-printed labels. The layout is
`PPIIIII MMMMM C`: prefix, five-digit item code, five-digit measure, check digit.
The item code is meaningful only inside that retailer's system and cannot be
looked up externally.

The measure is genuinely ambiguous. `01850` reads as 1850 g **or** \$18.50, and
which one it means is a retailer configuration that the symbol does not encode
(Australian store scales most often encode price). The API therefore returns a
404 whose body still carries the item code and both readings, flagged
`weight_confirmed: false`. The client offers it for confirmation and never
treats it as a weight.

## Portions without weighing

Every food in the Australian reference carries a typical retail serve — "1
medium banana (118 g)", "2 sticks celery (80 g)". A resolved scan returns it as
`suggested_portion_g`, so the common case is confirming a number rather than
guessing one. A label-supplied net weight always wins over the typical serve.

## API

```
POST /api/v1/scans/identifier
  { "scheme": "plu" | "ean_13" | "data_matrix" | "gs1" | ..., "value": ..., "raw_value": ... }
```

Returns the food, the scan context (what else the symbol carried), and a
suggested portion. A 404 returns a structured body — `detail`, `hint`, and the
same context — because a scan that fails to name a food may still have produced
the single most useful thing on the label.

`POST /api/v1/foods/resolve` is unchanged for clients that only want the food.

## The food reference

`data/au_foods/au_food_reference.json`, built by
`scripts/build_au_food_reference.py` from an editable column-aligned table. 125
foods: fruit, vegetables, herbs, nuts, meat, seafood and egg, named the way
Australian retail names them (capsicum, rockmelon, witlof, silverbeet), with
aliases so the international names and the image classifier's labels still
resolve.

Per 100 g edible portion: energy (kJ and kcal), protein, fat, saturated fat,
carbohydrate, sugars, fibre, sodium, potassium, vitamin C.

**These values are curated, not verified.** They were chosen to match published
AFCD Release 2 and USDA FoodData Central figures and transcribed by hand; they
have not been reconciled row by row against an authoritative download. The file
says so in its own `provenance` block, and nothing may present them as AFCD
data. Replacing the file with a parsed AFCD release is the next step and needs
no code change beyond the build script.

The build script cross-checks stated energy against energy computed from the
macronutrients; that check caught a transposed Brussels sprout value (18 kJ for
180 kJ) during authoring.
