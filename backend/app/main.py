import hashlib
import io
import os
import re
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from pydantic import BaseModel

from .models import DraftImport, Position

app = FastAPI(title="Betfolio Image Ledger", version="0.1.0")
allowed_origins = ["http://localhost:3000"]
frontend_origin = os.getenv("BETFOLIO_FRONTEND_ORIGIN")
if frontend_origin:
    allowed_origins.append(frontend_origin.rstrip("/"))
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_origin_regex=r"https://.*-3000\.app\.github\.dev", allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Content-Type", "Authorization"])
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024
drafts: dict[str, DraftImport] = {}
committed: dict[str, list[dict]] = {}
seen_hashes: set[str] = set()
audit: list[dict] = []

def require_auth(authorization: str | None) -> None:
    expected = os.getenv("BETFOLIO_AUTH_TOKEN", "local-dev-token-change-me")
    if not authorization or authorization != f"Bearer {expected}":
        raise HTTPException(401, "Sign in with the configured local access token")

def user_id() -> str:
    # Local-only development identity. Replace with verified auth before deployment.
    if os.getenv("BETFOLIO_ENV") == "production":
        raise HTTPException(401, "Production authentication is not configured")
    return os.getenv("BETFOLIO_DEV_USER", "local-user")

def image_segments(image: Image.Image, max_height: int = 1800, overlap: int = 180) -> list[Image.Image]:
    """Split tall screenshots into readable crops with overlap to preserve card boundaries."""
    width, height = image.size
    if height <= max_height:
        return [image]
    stride = max_height - overlap
    out = []
    for top in range(0, height, stride):
        bottom = min(height, top + max_height)
        out.append(image.crop((0, top, width, bottom)))
        if bottom == height:
            break
    return out

async def extract_positions(segments: list[Image.Image]) -> tuple[list[Position], list[str]]:
    """Vision extraction is schema constrained; absent evidence must remain null/unknown."""
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(503, "Image extraction requires a server-side OpenAI API key")
    from openai import APIStatusError, AuthenticationError, OpenAI, RateLimitError
    from pydantic import BaseModel as SchemaModel
    from typing import Literal

    class ExtractedLeg(SchemaModel):
        source_text: str | None = None
        player: str | None = None
        player_normalized: str | None = None
        market: str | None = None
        market_key: str | None = None
        team: str | None = None
        team_code: str | None = None
        threshold: str | None = None
        threshold_value: float | None = None
        odds_text: str | None = None
        odds_american: int | None = None
        odds_decimal: float | None = None
        status: Literal["pending", "won", "lost", "void", "live", "unknown"] = "unknown"
        status_evidence: str | None = None

    class ExtractedPosition(SchemaModel):
        source_text: str | None = None
        bet_type: str | None = None
        stake_text: str | None = None
        odds_text: str | None = None
        status_summary_text: str | None = None
        status: Literal["pending", "won", "lost", "void", "live", "unknown"] = "unknown"
        legs: list[ExtractedLeg]
        profit_boost_text: str | None = None

    class Extraction(SchemaModel):
        positions: list[ExtractedPosition]
        warnings: list[str]

    client = OpenAI()
    positions: list[Position] = []
    warnings: list[str] = []
    for index, segment in enumerate(segments):
        buffer = io.BytesIO()
        segment.save(buffer, format="PNG")
        import base64
        data = base64.b64encode(buffer.getvalue()).decode()
        try:
            response = client.responses.parse(
                model=os.getenv("OPENAI_VISION_MODEL", "gpt-6-luna"),
                input=[{"role": "user", "content": [
                    {"type": "input_text", "text": "Extract every visible wager card in reading order. Preserve visible wording in source_text and status evidence. Fill normalized player, market key, team code, numeric threshold, and American/decimal odds only when directly supported by the text; otherwise null. Never infer obscured or missing values. Separate parent wagers from legs. Status colors alone are not conclusive; flag conflicts between visual evidence and textual settlement counts. Treat boosts as independent metadata. Round robin payout is unsupported unless exact component combinations are visible."},
                    {"type": "input_image", "image_url": f"data:image/png;base64,{data}"}
                ]}],
                text_format=Extraction,
            )
        except RateLimitError as exc:
            raise HTTPException(429, "OpenAI API quota, credit balance, or rate limit reached. Check API billing and usage limits.") from exc
        except AuthenticationError as exc:
            raise HTTPException(503, "OpenAI rejected the configured API key. Check the OPENAI_API_KEY Codespaces secret.") from exc
        except APIStatusError as exc:
            raise HTTPException(502, f"OpenAI vision request failed (HTTP {exc.status_code}).") from exc
        parsed = response.output_parsed
        if not parsed:
            warnings.append(f"Segment {index + 1}: model returned no structured result")
            continue
        warnings.extend(parsed.warnings)
        for item in parsed.positions:
            p = Position.model_validate(item.model_dump())
            p.review_required = True
            for leg in p.legs:
                leg.review_required = True
            # Compare visible textual counts with extracted leg statuses. Keep all
            # extracted values and surface disagreements instead of silently fixing them.
            summary = (p.status_summary_text or "").lower()
            labels = {"won": r"\b(?:wins?|won)\b", "lost": r"\bloss(?:es)?\b", "pending": r"\bopen\b", "void": r"\bvoids?\b"}
            for status, pattern in labels.items():
                found = re.search(rf"(\d+)\s*{pattern}", summary)
                if found:
                    declared = int(found.group(1))
                    extracted = sum(leg.status.value == status for leg in p.legs)
                    if declared != extracted:
                        warnings.append(f"Settlement count mismatch: summary shows {declared} {status}, extracted {extracted} {status} legs")
            if p.bet_type and "round robin" in p.bet_type.lower() and not p.round_robin_combinations:
                p.exact_payout_supported = False
                warnings.append("Round robin exact payout unsupported until combinations are verified")
            positions.append(p)
    return positions, warnings

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/imports/image/preview", response_model=DraftImport)
async def preview_image(file: UploadFile = File(...), authorization: str | None = Header(default=None)):
    require_auth(authorization)
    owner = user_id()
    raw = await file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Image exceeds configured size limit")
    digest = hashlib.sha256(raw).hexdigest()
    if digest in seen_hashes:
        return DraftImport(import_id="", image_hash=digest, positions=[], duplicate=True, warnings=["Identical image was already imported"])
    try:
        image = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as exc:
        raise HTTPException(415, "Upload must be a supported image") from exc
    positions, warnings = await extract_positions(image_segments(image))
    draft = DraftImport(import_id=str(uuid.uuid4()), image_hash=digest, positions=positions, warnings=warnings)
    drafts[draft.import_id] = draft
    audit.append({"user_id": owner, "action": "image_previewed", "entity_id": draft.import_id, "at": datetime.now(timezone.utc).isoformat()})
    return draft

class CommitRequest(BaseModel):
    confirmed: bool
    positions: list[Position]

@app.post("/imports/{import_id}/commit")
def commit_import(import_id: str, request: CommitRequest, authorization: str | None = Header(default=None)):
    require_auth(authorization)
    owner = user_id()
    draft = drafts.get(import_id)
    if not draft:
        raise HTTPException(404, "Import draft not found")
    if not request.confirmed:
        raise HTTPException(400, "Explicit confirmation is required")
    if draft.image_hash in seen_hashes:
        raise HTTPException(409, "Identical image was already committed")
    rows = [p.model_dump() for p in request.positions]
    committed.setdefault(owner, []).extend(rows)
    seen_hashes.add(draft.image_hash)
    audit.append({"user_id": owner, "action": "import_committed", "entity_id": import_id, "at": datetime.now(timezone.utc).isoformat(), "count": len(rows)})
    return {"import_id": import_id, "committed": len(rows), "positions": rows}

@app.get("/bets")
def list_bets(authorization: str | None = Header(default=None)):
    require_auth(authorization)
    return committed.get(user_id(), [])

@app.get("/audit")
def list_audit(authorization: str | None = Header(default=None)):
    require_auth(authorization)
    owner = user_id()
    return [event for event in audit if event["user_id"] == owner]
