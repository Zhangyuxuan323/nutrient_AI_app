# Requirements Traceability

| Original app function | Status | Evidence / next boundary |
|---|---|---|
| 1. User account and health profile | In progress | Consent-bearing profile implemented; authentication/authorization planned |
| 2. Allergies and dietary restrictions | In progress | Allergen hard filtering active; restrictions conservatively produce no candidates pending canonical tags |
| 3. Taste and texture preferences | In progress | Taste preference field/ranking hook active; catalog attributes planned in Phase 6 |
| 4. Packaged barcode/QR scanning | Implemented baseline | Expo scanner contract and `/foods/resolve`; EAN fixture |
| 5. Product/food identification | Implemented baseline | Canonical fixture resolver; external adapters planned |
| 6. Fresh/cooked food photography | Implemented baseline | Physical capture/retake, upload/job/provider, confidence, canonical candidate correction/search, retry/cancel, and explicit confirmation |
| 7. Portion/weight estimation | Research | Benchmark-first, no production claims |
| 8. Calories and nutrient composition | Implemented baseline | Versioned Decimal per-100g scaling and provenance |
| 9. Add food to meals | Implemented baseline | Idempotent barcode and photo confirmation create canonical `MealItem` records |
| 10. Daily/weekly intake tracking | In progress | Daily API implemented; weekly/mobile views planned |
| 11. Versioned nutrition targets | In progress | Versioned model/selector active with clearly marked synthetic fixture; validated imports pending |
| 12. Deficit/excess analysis | Implemented baseline | Minimum/maximum/within/unknown states exposed by API |
| 13. Personalized recommendations | Implemented baseline | Deterministic nutrient-fit ranking with allergen hard constraint |
| 14. Explain recommendation reasons | Implemented baseline | Computed reasons persisted and shown in mobile |
| 15. Food provenance/traceability | Deferred | Data provenance active; GS1/EPCIS-compatible trace model later |
| 16. Consumer/nutritionist/producer ecosystem | Deferred | Marketplace and producer contexts intentionally not built |
