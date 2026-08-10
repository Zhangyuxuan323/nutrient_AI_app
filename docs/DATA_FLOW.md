# Data Flow

## Packaged food

Camera -> Expo barcode decoder -> normalized ProductIdentifier -> `/foods/resolve` -> internal provider priority -> external provider adapter -> canonical Food/FoodNutrient/DataSource -> confirmation -> idempotent MealItem -> versioned nutrition calculation -> daily summary.

Barcode payloads identify products; they do not supply nutrition unless a future proprietary structured identifier explicitly does so. Unknown provider nutrients remain null, never zero.

## Future image flow

Upload -> ScanJob -> detection -> segmentation -> classification -> portion estimate -> food resolution -> nutrient estimate -> confidence/warnings -> user correction -> confirmed MealItem. Unconfirmed estimates cannot enter the meal ledger.

The current local recognition provider is a conspicuous no-model fixture. It records an object key, model version, low-confidence candidate, warnings, and an `awaiting_confirmation` job; it does not estimate mass or create a meal item.
