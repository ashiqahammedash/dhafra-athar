# Regional discovery and digital impact receipt

Phase 19.2 extends the guided experience and Arabian Oasis presentation layer.

- `/map`: interactive offline schematic of the six seeded communities, with database-backed demo festival listings and active demo offer counts. Existing visitor origin is highlighted. Unknown communities remain in the directory without invented pins. Counts are listings, not real-time availability. Map positions and coastline are illustrative, not survey data or navigation.
- `/pass/<token>/receipt`: read-only printable impact receipt for a valid completed simulated journey. The original bearer pass redirects to the latest completed replacement when recovered. The impact engine validates the completed transaction and transfer chain. No extra transaction, payment, or database migration is introduced. The private URL is not shown in receipt content; disable browser print headers/footers to avoid including it in a saved PDF. Existing bearer-token access and local-demo limitations apply.
- My Journey and completed pass pages link to the receipt; Explore and the homepage link to the map. No new top-level menu items or third-party assets.

Validation: run `python -m pytest -q` (74 tests expected), then check desktop/mobile map selection and print preview for a completed experience. Test using a private local demo session; do not publish pass URLs or QR codes.
