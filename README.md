# Betfolio

Private, read-only wager portfolio ledger. This starter implements the image import review flow and ledger API foundation. It has no odds feed or wagering actions.

## Local setup

Requirements: Python 3.11+ and Node.js 20+.

1. From the repository root, copy `.env.example` to `.env` and put your key after `OPENAI_API_KEY=`. Keep `.env` private; it is ignored by Git.
2. Backend (macOS/Linux): `cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && set -a && source ../.env && set +a && uvicorn app.main:app --reload`
3. In a second terminal, start the frontend: `cd frontend && npm install && npm run dev`
4. Open `http://localhost:3000` and enter the local access token from `.env.example` (`local-dev-token-change-me` unless you changed it).

The backend defaults to localhost-only and requires a bearer access token (`BETFOLIO_AUTH_TOKEN`; development default shown in `.env.example`). Before deployment, replace this shared local token with a real authentication provider and durable database. Uploaded images are held in memory for request processing and are not persisted. See `docs/implementation-checklist.md` and `docs/adr-001-ledger.md`.

## Image import

Upload a long screenshot, review extracted wagers and legs, edit uncertain fields, then explicitly confirm to commit. Segmentation uses overlapping vertical crops; image hash prevents importing identical files twice. Model output is schema constrained, and unknown values remain null. Round robin exact payout is unsupported absent verified component combinations. Boosts are captured independently.

## Limitations

This is a local development slice. The in-memory ledger is not durable and the development auth identity is not production authentication. No real screenshot fixtures are included. No automated wagering, sportsbook credential collection, or live odds integration exists.
