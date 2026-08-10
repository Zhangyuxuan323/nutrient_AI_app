# Privacy and Safety

Health and preference data is sensitive. Collect only fields needed for visible features and attach consent purpose/version/timestamp before broader profile storage. Authentication will use established password hashing or delegated OIDC; transport encryption is mandatory outside local development. Secrets remain in environment or managed secret stores.

Normal logs must contain request/scan/provider/model IDs, latency, and error category, not health observations or raw images. User-scoped authorization must protect read/write/export/deletion operations. Deletion will remove or irreversibly de-identify user-linked records subject to documented retention needs.

These controls are engineering foundations, not a claim of legal or clinical compliance. Clinical features require validated data, defined labels, external clinical/regulatory review, safety evaluation, monitoring, and incident processes before enablement.
