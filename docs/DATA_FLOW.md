# Data Flow

## Packaged food

Camera -> Expo barcode decoder -> normalized ProductIdentifier -> `/foods/resolve` -> internal provider priority -> external provider adapter -> canonical Food/FoodNutrient/DataSource -> confirmation -> idempotent MealItem -> versioned nutrition calculation -> daily summary.

Barcode payloads identify products; they do not supply nutrition unless a future proprietary structured identifier explicitly does so. Unknown provider nutrients remain null, never zero.

## Photograph food

Camera capture -> JPEG upload -> ScanJob/object storage -> recognition provider -> canonical Food candidates -> confidence/warnings -> user selection or canonical catalog search -> manual consumed grams -> server nutrition preview -> explicit confirmation -> idempotent MealItem. Unconfirmed scans cannot enter the meal ledger.

The current local recognition provider is a conspicuous no-model fixture that deterministically returns Apple, Banana, and Carrot candidates. It records an object key, model version, confidence, warnings, and an `awaiting_confirmation` job. It does not segment food, estimate mass, or calculate nutrients; canonical catalog data and the shared deterministic nutrition service remain authoritative after the user enters grams.

Cancellation changes an awaiting scan to `cancelled`. Image deletion is a separate explicit operation so non-image confirmation and correction provenance can remain auditable.
