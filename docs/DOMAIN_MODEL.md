# Domain Model

The implemented core contains `DataSource`, `Food`, `FoodNutrient`, `ProductIdentifier`, `Meal`, `MealItem`, `Profile`, `Guideline`, `GuidelineValue`, `RecommendationRecord`, and `RecommendationFeedback`. Nutrients use stable internal codes, explicit units, nullable amounts, a per-100g basis, confidence, source record/version, and retained raw fixture/provider payloads.

`ScanJob` and observations belong to scanning; experimental vision results remain outside the nutrition ledger until confirmation. Allergy values are normalized strings in the baseline; a controlled vocabulary and food diet tags are required before production restriction matching.

Future `FoodCode`, `ProductBatch`, and append-only `TraceEvent` records are separate from nutrition calculations and will permit a GS1 Digital Link/EPCIS adapter. Clinical and marketplace entities remain disabled bounded contexts.
