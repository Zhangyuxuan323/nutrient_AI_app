# Status

**Current phase:** Product workflow baseline complete through Phase 6 infrastructure, extended with Australian fresh-food identification and the taste standard. Remaining work is model/data quality, a verified composition import, real sensory panel data, and a working iOS install path.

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
- Mobile on Expo SDK 57 with React 19.2.3 and React Native 0.86.3; New Architecture is mandatory from SDK 55 so `newArchEnabled` was removed. 21/21 expo-doctor checks pass and both native bundles export.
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
- Mobile bundle published via EAS Update (Expo CDN) so an installed build does not depend on a locally running Metro process; see ADR-012.
- IFPS PLU produce codes resolve loose fruit and vegetables, which carry no barcode; 1520-code dataset with word-boundary commodity mapping.
- GS1 element strings (DataMatrix, GS1-128, Digital Link) parsed for GTIN, net weight, lot and best-before, so a weighed pack supplies its own portion.
- In-store variable-weight EAN-13 recognised and refused with its item code and both readings of its ambiguous measure.
- Curated Australian food reference: 125 produce, meat, seafood, nut and herb entries under Australian retail names, with 11 nutrients and a typical serve.
- 21-metric taste and mouthfeel standard implemented, with four metrics computed from composition and the rest carried as labelled seed scores; catalog taste/texture tags derived from those scores.
- Web demonstration of the taste standard published as a self-contained page.

## Tests passing

- Backend domain, provider, security, privacy, migration, and integration tests; mobile API,
  scanner, and photo reducer tests.
- Ruff, strict mypy, migration upgrade, and mobile TypeScript checks pass.

## Known limitations and risks

- Open Food Facts quality and availability vary; unknown-value and provenance semantics remain mandatory.
- The Australian food reference is curated and hand-transcribed, not a verified AFCD import. It must not be presented as AFCD data. See `docs/SCANNING_AUSTRALIAN_FOOD.md`.
- Seventeen of the twenty-one taste metrics carry editorial seed scores, not sensory panel output. The API labels them `seed`.
- Tester links must be a public update permalink or `qr.expo.dev` link, never an `expo.dev/accounts/...` dashboard URL, which redirects non-members to a login page. Expo Go loads these updates fine via the permalink path. See ADR-013.
- The EC2 API is served over plain HTTP. Native builds work, but no HTTPS web client can call it, and tester credentials cross the network unencrypted.
- Targets are conspicuously synthetic development fixtures, not validated official guidance.
- Physical-device connectivity is manually validated; camera automation remains outside local CI.
- Expo's installed dependency tree reports transitive audit advisories; forced breaking upgrades were not applied.
- Portion estimation remains research and clinical features remain disabled.
- Recognition is a deterministic development fixture, not a trained model.
- Trace events require trusted producer/EPCIS feeds; the consumer API is intentionally read-only.

## Next work

Import a verified AFCD release to replace the curated reference, collect sensory panel data to replace the
seed taste scores, and terminate TLS in front of the API. Then collect versioned image and portion benchmark datasets, integrate recognition and portion models,
add segmentation IoU and confidence-calibration reports, and import reviewed official guideline
and EPCIS datasets. Do not connect estimated mass to meal confirmation until explicit evidence
gates are defined and met.
