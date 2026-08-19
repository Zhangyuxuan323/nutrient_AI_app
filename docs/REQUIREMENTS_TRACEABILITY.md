# Requirements Traceability

| Original app function | Status | Evidence / next boundary |
|---|---|---|
| 1. User account and health profile | Implemented baseline | Argon2 accounts, bearer sessions, ownership, consent profile, secure mobile persistence, export/deletion |
| 2. Allergies and dietary restrictions | Implemented baseline | Allergen hard checks and canonical AND-filtered dietary tags across API/mobile |
| 3. Taste and texture preferences | Implemented baseline | Canonical catalog attributes, ranking reasons, and mobile profile editing |
| 4. Packaged barcode/QR scanning | Implemented baseline | Expo normalization for EAN/UPC/QR/Data Matrix/GS1 Digital Link |
| 5. Product/food identification | Implemented baseline | Fixture plus bounded Open Food Facts adapter, canonical cache, failover, and provenance |
| 6. Fresh/cooked food photography | Implemented baseline | Physical capture/retake, upload/job/provider, confidence, canonical candidate correction/search, retry/cancel, and explicit confirmation |
| 7. Portion/weight estimation | Research baseline | Persisted benchmark observations and MAE/MAPE reports; no meal-ledger integration or production claims |
| 8. Calories and nutrient composition | Implemented baseline | Versioned Decimal per-100g scaling and provenance |
| 9. Add food to meals | Implemented baseline | Idempotent confirmation plus audited mass correction and soft deletion |
| 10. Daily/weekly intake tracking | Implemented baseline | Authenticated daily/weekly APIs and mobile views |
| 11. Versioned nutrition targets | Implemented infrastructure | Validated versioned import/selector; reviewed official dataset remains operational input |
| 12. Deficit/excess analysis | Implemented baseline | Minimum/maximum/within/unknown states exposed by API |
| 13. Personalized recommendations | Implemented baseline | Deterministic nutrient-fit ranking with allergen hard constraint |
| 14. Explain recommendation reasons | Implemented baseline | Computed reasons persisted and shown in mobile |
| 15. Food provenance/traceability | Implemented infrastructure | Source provenance, GS1 resolution, batch/event model, chronological read API; trusted feeds remain external |
| 16. Consumer/nutritionist/producer ecosystem | Deferred | Marketplace and producer contexts intentionally not built |
