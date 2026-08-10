# Test Strategy

Pure domain tests cover scaling, rounding, invalid mass, and unknown nutrient semantics. API integration tests cover barcode resolution, provenance mapping, idempotent confirmation, ledger persistence, and totals. Migration tests upgrade an empty database in CI. Provider contract tests use sanitized fixtures without network access.

Profile/guideline tests will cover cohort matching and effective versions. Recommendation tests must prove allergen/restriction hard constraints and reason-score correspondence. Mobile tests will cover scanner normalization and state transitions. ML software tests remain separate from benchmark reports for top-k accuracy, IoU, mass MAE/MAPE, nutrient error, and calibration.
