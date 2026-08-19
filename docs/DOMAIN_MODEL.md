# Domain Model

The implemented core contains `User`, `DataSource`, `Food`, `FoodNutrient`, `ProductIdentifier`, `Meal`, `MealItem`, `MealItemRevision`, `Profile`, `Guideline`, `GuidelineValue`, `RecommendationRecord`, and `RecommendationFeedback`. Nutrients use stable internal codes, explicit units, nullable amounts, a per-100g basis, confidence, source record/version, and retained raw fixture/provider payloads.

`ScanJob` owns image object metadata, provider/model result, status, warnings, and image deletion timestamp. `ScanConfirmation` records the selected and suggested canonical foods, consumed grams, whether identity was corrected, linked `MealItem`, and idempotency key. Recognition results remain outside the nutrition ledger until explicit confirmation. Allergy values are normalized strings in the baseline; a controlled vocabulary and food diet tags are required before production restriction matching.

`PortionBenchmark` is a research record linked to a `ScanJob` and canonical `Food`. It stores measured and estimated mass, estimation method, confidence, capture/reference metadata, and deterministic absolute and percentage error. It has no relationship to `MealItem`; benchmark output cannot record intake.

`ProductBatch` and append-only `TraceEvent` records are separate from nutrition calculations and provide a GS1 Digital Link/EPCIS-compatible read boundary. Trusted trace ingestion, clinical, and marketplace entities remain external or disabled bounded contexts.
