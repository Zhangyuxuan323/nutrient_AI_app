# Status

**Current phase:** Phase 4 baseline. Phase 0-3 baselines are implemented and validated.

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

## Tests passing

- Backend: 19 domain and integration tests; mobile photo reducer: 3 tests.
- Ruff, strict mypy, migration upgrade, and mobile TypeScript checks pass.

## Known limitations and risks

- Only a sanitized local product fixture is connected; Open Food Facts and USDA adapters remain planned.
- Authentication and user-scoped authorization are not yet implemented.
- Targets are conspicuously synthetic development fixtures, not validated official guidance.
- Mobile device scanner and end-to-end device tests are pending.
- Expo's installed dependency tree reports transitive audit advisories; forced breaking upgrades were not applied.
- Portion estimation remains research and clinical features remain disabled.
- Recognition is a deterministic development fixture, not a trained model; automated 24-hour image purging remains required before deployment.

## Next work

Phase 4 is complete at development-baseline scope. Stop before Phase 5: the next planned work is the portion benchmark schema/harness, not production portion estimation. Add authenticated identity and automated image purging before any non-local deployment.
