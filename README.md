# Betfolio

Private, read-only wager portfolio ledger. This starter implements the image import review flow and ledger API foundation. It has no odds feed or wagering actions.

## Local setup

Requirements: Python 3.11+ and Node.js 20+.

1. Copy `.env.example` to `.env` and configure `OPENAI_API_KEY` on the server for vision extraction.
2. Backend: `cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && uvicorn app.main:app --reload`
3. Frontend: `cd frontend && npm install && npm run dev`

The backend defaults to localhost-only and requires a bearer access token (`BETFOLIO_AUTH_TOKEN`; development default shown in `.env.example`). Before deployment, replace this shared local token with a real authentication provider and durable database. Uploaded images are held in memory for request processing and are not persisted. See `docs/implementation-checklist.md` and `docs/adr-001-ledger.md`.

## Image import

Upload a long screenshot, review extracted wagers and legs, edit uncertain fields, then explicitly confirm to commit. Segmentation uses overlapping vertical crops; image hash prevents importing identical files twice. Model output is schema constrained, and unknown values remain null. Round robin exact payout is unsupported absent verified component combinations. Boosts are captured independently.

## Limitations

This is a local development slice. The in-memory ledger is not durable and the development auth identity is not production authentication. No real screenshot fixtures are included. No automated wagering, sportsbook credential collection, or live odds integration exists.
