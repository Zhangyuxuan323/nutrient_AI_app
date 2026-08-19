# Test Strategy

Pure domain tests cover scaling, rounding, invalid mass, and unknown nutrient semantics. API integration tests cover barcode resolution, provenance mapping, idempotent confirmation, ledger persistence, and totals. Migration tests upgrade an empty database in CI. Provider contract tests use sanitized fixtures without network access.

Profile/guideline tests cover validated imports, cohort matching, and effective versions. Recommendation tests prove allergen/restriction hard constraints, preference scoring, and feedback ownership. Auth tests cover token handling and cross-account isolation; privacy tests cover export/deletion and retention purging. Mobile tests cover API retry boundaries, bearer injection, scanner normalization, and state transitions. ML software tests remain separate from benchmark reports for top-k accuracy, IoU, mass MAE/MAPE, nutrient error, and calibration.

Portion benchmark tests verify deterministic Decimal MAE/MAPE, API persistence and filtered reporting, and the invariant that creating a benchmark does not create a `MealItem`. Dataset-level segmentation, nutrient-error, and confidence-calibration tests remain future Phase 5 work.

Photograph-food integration tests cover accepted image types, recognition failure persistence, canonical confirmation, deterministic nutrient scaling, correction provenance, duplicate confirmation, allergy rejection, cancellation, and explicit image deletion. Mobile reducer tests cover capture-to-candidate progression, retry after upload failure, and retake reset. Physical-device camera behavior remains a human acceptance gate because CI has no iOS camera.

Provider contract tests mock Open Food Facts without live-network dependence. Weekly summary tests cover date boundaries, meal correction tests cover immutable revisions and soft deletion, and trace tests require chronological append-only event output.
