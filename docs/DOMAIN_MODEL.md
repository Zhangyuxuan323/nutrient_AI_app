# Domain Model

The implemented core contains `DataSource`, `Food`, `FoodNutrient`, `ProductIdentifier`, `Meal`, and `MealItem`. Nutrients use stable internal codes, explicit units, nullable amounts, a per-100g basis, confidence, source record/version, and retained raw fixture/provider payloads.

Next additions are `Profile`, normalized allergy/restriction preferences, versioned `Guideline`/`GuidelineValue`, and persisted recommendation/feedback records. `ScanJob` and observations belong to scanning; experimental vision results remain outside the nutrition ledger until confirmation.

Future `FoodCode`, `ProductBatch`, and append-only `TraceEvent` records are separate from nutrition calculations and will permit a GS1 Digital Link/EPCIS adapter. Clinical and marketplace entities remain disabled bounded contexts.
