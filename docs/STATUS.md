# Status

**Current phase:** Product workflow baseline complete through Phase 6 infrastructure. Remaining work is model/data quality and trusted external feed operations.

## Completed

- Canonical food, nutrient, source, identifier, meal, and meal-item persistence model.
- Fixture-backed EAN-13 resolution with provider isolation and provenance.
- Deterministic, versioned nutrition scaling with unknown-not-zero behavior.
- Idempotent confirmation and daily summary API.
- PostgreSQL Compose service, Alembic migration, CI, and local commands.
- Consent-bearing profile with allergy, restriction, taste, goal, and jurisdiction fields.
- Versioned cohort-aware development guideline fixture and structured nutrient gap states.
- Deterministic recommendation ranking, allergen filtering, structured reasons, audit records, and feedback events.
- Expo scanner, confirmation, dashboard, profile consent, and recommendation explanation workflow.
- Mobile upgraded to Expo SDK 54 with React 19.1, React Native 0.81, explicit New Architecture, current Expo Go support, and Expo Web dependencies.
- Validated JPEG/PNG image upload, local object-storage adapter, persisted scan job, replaceable recognition provider, model version, confidence/warnings, and mandatory confirmation state.
- Expo Photograph Food flow with permission handling, capture/retake, bounded upload, candidate confidence, correction/search, manual grams, server nutrition preview, retry/cancel, and meal confirmation.
- Canonical development food catalog and auditable photo `ScanConfirmation` records linked to deterministic `MealItem` calculations.
- Explicit pending-scan cancellation and image deletion API with retained non-image provenance.
- Research-only portion benchmark observations for depth, guided multi-view, reference-object,
  and serving-fallback methods, with deterministic per-sample and aggregate mass MAE/MAPE.
- Portion benchmark persistence and reporting remain isolated from `Meal` and `MealItem`.
- Argon2 accounts, signed bearer sessions, secure mobile session storage, and user ownership checks.
- Automated terminal-scan image retention, account export/deletion, and retained audit provenance.
- Dietary, taste, and texture attributes with safety filtering and preference-aware ranking.
- Weekly nutrition views, nutrient states, recommendation feedback, and audited meal corrections.
- Bounded Open Food Facts resolution, GS1 Digital Link parsing, and canonical provider caching.
- Validated guideline imports and GS1/EPCIS-compatible product batch and trace read models.
- API and Postgres deployed to a single AWS EC2 instance (Elastic IP, restart-on-boot) so testers can use Expo Go without the developer's machine staying on; see ADR-011.
- Mobile bundle published via EAS Update (Expo CDN) so Expo Go does not depend on a locally running Metro process; see ADR-012.

## Tests passing

- Backend domain, provider, security, privacy, migration, and integration tests; mobile API,
  scanner, and photo reducer tests.
- Ruff, strict mypy, migration upgrade, and mobile TypeScript checks pass.

## Known limitations and risks

- Open Food Facts quality and availability vary; unknown-value and provenance semantics remain mandatory.
- Targets are conspicuously synthetic development fixtures, not validated official guidance.
- Physical-device connectivity is manually validated; camera automation remains outside local CI.
- Expo's installed dependency tree reports transitive audit advisories; forced breaking upgrades were not applied.
- Portion estimation remains research and clinical features remain disabled.
- Recognition is a deterministic development fixture, not a trained model.
- Trace events require trusted producer/EPCIS feeds; the consumer API is intentionally read-only.

## Next work

Collect versioned image and portion benchmark datasets, integrate recognition and portion models,
add segmentation IoU and confidence-calibration reports, and import reviewed official guideline
and EPCIS datasets. Do not connect estimated mass to meal confirmation until explicit evidence
gates are defined and met.
