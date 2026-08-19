# Privacy and Safety

Health and preference data is sensitive. Collect only fields needed for visible features and attach consent purpose/version/timestamp before broader profile storage. Local accounts use Argon2 password hashing and signed expiring bearer tokens stored with Expo SecureStore. Production startup rejects the development signing secret; transport encryption remains mandatory outside local development.

Normal logs must contain request/scan/provider/model IDs, latency, and error category, not health observations or raw images. User-scoped authorization protects profile, meal, recommendation, scan, benchmark, export, and deletion operations. Account deletion removes user-linked records and images while shared canonical foods remain intact.

In local development, photographed-food images are stored under `data/objects` and are never written to normal logs. The API exposes `DELETE /api/v1/scans/{scan_id}/image` for immediate deletion while retaining the non-image audit record. A lifecycle task purges terminal-scan images after the configured retention period (24 hours by default). Cancelling a pending photo scan prevents later confirmation but does not itself claim immediate secure erasure.

Photo recognition is assistive only. The current provider is a deterministic development fixture, candidates display confidence and warnings, grams are entered manually, and no meal reaches the nutrition ledger until explicit user confirmation. Allergy checks run again on the selected canonical food at confirmation time.

These controls are engineering foundations, not a claim of legal or clinical compliance. Clinical features require validated data, defined labels, external clinical/regulatory review, safety evaluation, monitoring, and incident processes before enablement.
