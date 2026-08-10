# Status

**Current phase:** Phase 4 preparation. Phase 0-3 baselines are implemented and validated.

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

## Tests passing

- Backend: 13 domain and integration tests.
- Ruff, strict mypy, migration upgrade, and mobile TypeScript checks pass.

## Known limitations and risks

- Only a sanitized local product fixture is connected; Open Food Facts and USDA adapters remain planned.
- Authentication and user-scoped authorization are not yet implemented.
- Targets are conspicuously synthetic development fixtures, not validated official guidance.
- Mobile device scanner and end-to-end device tests are pending.
- Expo's installed dependency tree reports transitive audit advisories; forced breaking upgrades were not applied.
- Portion estimation remains research and clinical features remain disabled.

## Next work

Add the confirmed image scan-job boundary and replaceable recognition fixture, then establish the portion benchmark schema/harness. Add authenticated identity before any non-local deployment.
