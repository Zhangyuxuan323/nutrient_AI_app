# Data Flow

## Packaged food

Camera -> Expo barcode decoder -> normalized ProductIdentifier -> `/foods/resolve` -> internal provider priority -> external provider adapter -> canonical Food/FoodNutrient/DataSource -> confirmation -> idempotent MealItem -> versioned nutrition calculation -> daily summary.

Barcode payloads identify products; they do not supply nutrition unless a future proprietary structured identifier explicitly does so. Unknown provider nutrients remain null, never zero.

## Photograph food

Camera capture -> JPEG upload -> ScanJob/object storage -> recognition provider -> canonical Food candidates -> confidence/warnings -> user selection or canonical catalog search -> manual consumed grams -> server nutrition preview -> explicit confirmation -> idempotent MealItem. Unconfirmed scans cannot enter the meal ledger.

The default local recognition provider is a conspicuous no-model fixture. A configurable Hugging Face adapter sends actual image bytes to a hosted image-classification model and maps supported fruit labels into the canonical catalog. Both paths record an object key, model version, confidence, warnings, and an `awaiting_confirmation` job. Neither path segments mixed meals, estimates mass, or derives nutrients from pixels; canonical catalog data and the shared deterministic nutrition service remain authoritative after identity confirmation and manual grams.

Cancellation changes an awaiting scan to `cancelled`. Image deletion is a separate explicit operation so non-image confirmation and correction provenance can remain auditable.

## Account and nutrition tracking

Registration/login -> signed session -> consent profile -> safety/preferences -> daily or Monday-normalized weekly ledger -> guideline state -> safety-filtered recommendations -> explicit feedback. Meal mass corrections append revisions; soft deletion removes the item from calculations without destroying its audit history. Account export and deletion are authenticated ownership operations.

## External product and trace data

EAN/UPC or GS1 Digital Link -> canonical cache -> fixture/Open Food Facts provider chain -> normalized food, nutrients, attributes, and provenance. Provider failures fall through without exposing provider internals. Trusted EPCIS feeds may populate product batches and append-only trace events; the consumer trace endpoint is read-only.

A normal EAN/UPC carries a GTIN product-class identifier, not a public history of the physical item. Verified by GS1 can verify the GTIN licensee/brand owner, GDSN distributes subscribed product master data, and GS1 Digital Link can encode or resolve GTIN plus batch/serial attributes. Source-to-store events require permissioned EPCIS 2.0 data from participating producers, processors, logistics providers, and retailers. FoodTaste must display missing stages as unavailable and never infer them from a barcode prefix.

## Portion research

Existing ScanJob + canonical Food -> research method metadata -> measured ground-truth mass + estimated mass -> `PortionBenchmark` -> deterministic absolute error and absolute percentage error -> aggregate MAE/MAPE report.

This flow is evidence collection, not intake tracking. It does not create or update `Meal`, `MealItem`, `ScanConfirmation`, nutrition summaries, or recommendations. The normal photograph-food flow continues to require user-entered grams and explicit confirmation.
