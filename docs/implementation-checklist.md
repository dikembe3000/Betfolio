# Image ingestion and ledger checklist

- [x] Scaffold frontend/backend/docs and synthetic fixtures only
- [x] Authenticated upload boundary (development identity, localhost only)
- [x] Long screenshot preprocessing with overlapping crops
- [x] Schema constrained vision extraction and provenance text fields
- [x] Separate parent wagers, legs, and independent boost data
- [x] Editable preview and explicit commit operation
- [x] Content hash duplicate detection
- [x] Ledger status model and audit events
- [x] Round robin combination support with unsupported exact payout state
- [ ] Replace development identity with production authentication
- [ ] Persist ledger, imports, snapshots, and audit trail in PostgreSQL with ownership policies
- [ ] Add reconciliation of successive exports and disappearance verification workflow
- [ ] Add full synthetic acceptance fixtures and automated tests
- [ ] Verify platform-specific pick'em settlement rules with documented source
- [ ] Review deployment, retention, deletion, and image storage controls

## Image import contract

`POST /imports/image/preview` accepts one image and returns a draft import with source hash, parent positions, legs, source text, normalized fields, and review warnings. `POST /imports/{id}/commit` requires explicit confirmation. Unknown fields are null; conflicting status evidence is flagged.
