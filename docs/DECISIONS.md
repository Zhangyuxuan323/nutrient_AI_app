# Decisions

## Active decisions

- **ADR-001 Modular monolith:** one API and database reduce solo-development overhead; domain boundaries permit later extraction based on evidence.
- **ADR-002 PostgreSQL authority:** relational constraints and transactions fit the canonical catalog and meal ledger. SQLite is only a local/test fallback.
- **ADR-003 Canonical ingestion:** external structures are mapped at provider boundaries; raw payloads may be retained for audit/debugging.
- **ADR-004 Deterministic nutrition:** calculations use decimal arithmetic and an explicit version. Missing values remain unknown.
- **ADR-005 Provider order:** FoodTaste internal data has priority, then appropriate external adapters, then search/manual correction. Fixtures substitute locally.
- **ADR-006 Rule-based recommendations first:** hard safety constraints precede transparent ranking; learned ranking is a replaceable future strategy.
- **ADR-007 Portion estimation research:** mass from ordinary RGB images is not assumed reliable and cannot write unconfirmed intake.
- **ADR-008 Clinical isolation:** clinical functionality is disabled by default and cannot be inferred from general wellness features.
- **ADR-009 No blockchain in MVP:** PostgreSQL audit records precede any distributed-ledger decision.
- **ADR-010 Python 3.10 baseline:** selected to match the available local runtime; CI also validates on modern Python.
