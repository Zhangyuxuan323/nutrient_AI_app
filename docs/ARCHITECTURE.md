# Architecture

FoodTaste AI starts as a domain-oriented FastAPI modular monolith with one PostgreSQL database and an Expo React Native client. ML/vision remains behind a future worker boundary. Modules own business rules but share one deployable API and transaction boundary.

## Runtime boundaries

- Mobile normalizes camera output to `{scheme, value, raw_value}` and never calculates authoritative nutrition.
- API resolves identifiers, canonicalizes provider records, applies safety rules, writes the meal ledger, and calculates nutrition.
- PostgreSQL stores canonical records, provenance, idempotency keys, and future profile/guideline state.
- Product providers and future vision models implement explicit typed boundaries. Fixture providers keep local development deterministic.

No Redis, Kafka, Kubernetes, blockchain, or microservice split is justified at current load. Synchronous provider resolution is acceptable for the MVP; expensive image inference will later use one explicit worker boundary.
