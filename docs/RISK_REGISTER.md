# Risk Register

| Risk | Likelihood | Impact | Mitigation / gate |
|---|---:|---:|---|
| Single-image portion mass error | High | High | Isolated benchmark; confirmation required; no production integration without MAE/MAPE evidence |
| Provider nutrient inconsistency | High | High | Canonical codes/units, provenance, contract fixtures, confidence and unknown values |
| Allergen false negative | Medium | Critical | Hard constraints before ranking; conservative unknown handling; dedicated invariant tests |
| Guideline misuse across cohorts | Medium | High | Versioned jurisdiction/source/effective dates; validated imports only |
| Sensitive profile disclosure | Medium | High | Minimize logs/data, access control, consent/export/deletion architecture |
| Product resolution mismatch | Medium | Medium | User confirmation/correction and provider/source display |
| External provider outage | High | Medium | Adapter isolation, timeout/error categories, cached canonical records, local fixtures |
| Premature clinical claims | Medium | Critical | Disabled feature boundary; dataset, validation, monitoring, and expert review gates |
| Missing user authorization | High | Critical | Local-only user IDs; implement established auth and object-level authorization before deployment |
| Mobile transitive dependency advisories | Medium | Medium | Track Expo-supported upgrades; do not force incompatible audit fixes; reassess each SDK upgrade |
