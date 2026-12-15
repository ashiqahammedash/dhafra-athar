# Guided experience — local demo update

This patch is based on source commit 7267d99. No schema migration, data deletion or new dependency is required.

- Start at the homepage or festival welcome page. The first festival is remembered; visiting another festival does not silently replace the origin. The festival page has an explicit start-from-this-festival action.
- My Journey keeps up to 12 recent journeys in the signed browser session. It resolves transfer chains to the current pass and displays one card per original journey. Open a private pass link to restore a journey from an older session. This is not a cross-device visitor account.
- The business dashboard defaults to the authenticated business and puts pending/confirmed requests first. Login/logout rotate CSRF state but preserve visitor context in the same browser. Use separate browser profiles during a two-role demo.
- Confirmed reservation rows have a local-demo completion shortcut, requiring business authentication, explicit completion attestation, ownership, current confirmed pass and existing atomic redemption checks. It is not proof of customer possession; use QR/token verification for that. Do not expose this prototype publicly.
- CSRF rejection remains HTTP 400; a friendly recovery page links to a fresh GET. It never automatically repeats a mutation.
- Existing data and service engines are retained. The original and replacement records remain available for audit/impact deduplication.

Validation: run `python -m pytest -q` in the existing virtual environment before recording. The update adds five regression tests to the previous 64. Check the visitor and business flow in two independent browser sessions, including origin retention, decline, recovery, confirmation, completion and impact. Use a persistent local SECRET_KEY environment variable and never record it. No real payments or transactions are represented.
