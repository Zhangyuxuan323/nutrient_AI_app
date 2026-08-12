# Privacy and Safety

Health and preference data is sensitive. Collect only fields needed for visible features and attach consent purpose/version/timestamp before broader profile storage. Authentication will use established password hashing or delegated OIDC; transport encryption is mandatory outside local development. Secrets remain in environment or managed secret stores.

Normal logs must contain request/scan/provider/model IDs, latency, and error category, not health observations or raw images. User-scoped authorization must protect read/write/export/deletion operations. Deletion will remove or irreversibly de-identify user-linked records subject to documented retention needs.

In local development, photographed-food images are stored under `data/objects` and are never written to normal logs. The API exposes `DELETE /api/v1/scans/{scan_id}/image` for immediate image deletion while retaining the non-image audit record. The operational target is to purge images within 24 hours after confirmation, cancellation, or failure; an automated purge job and authenticated ownership checks are required before any non-local deployment. Cancelling a pending photo scan prevents later confirmation but does not itself claim secure image erasure.

Photo recognition is assistive only. The current provider is a deterministic development fixture, candidates display confidence and warnings, grams are entered manually, and no meal reaches the nutrition ledger until explicit user confirmation. Allergy checks run again on the selected canonical food at confirmation time.

These controls are engineering foundations, not a claim of legal or clinical compliance. Clinical features require validated data, defined labels, external clinical/regulatory review, safety evaluation, monitoring, and incident processes before enablement.
