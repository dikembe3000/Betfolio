from enum import StrEnum
from typing import Optional
from pydantic import BaseModel, Field

class Status(StrEnum):
    PENDING = "pending"
    WON = "won"
    LOST = "lost"
    VOID = "void"
    LIVE = "live"
    UNKNOWN = "unknown"

class Leg(BaseModel):
    source_text: Optional[str] = None
    player: Optional[str] = None
    player_normalized: Optional[str] = None
    market: Optional[str] = None
    market_key: Optional[str] = None
    team: Optional[str] = None
    team_code: Optional[str] = None
    threshold: Optional[str] = None
    threshold_value: Optional[float] = None
    odds_text: Optional[str] = None
    odds_american: Optional[int] = None
    odds_decimal: Optional[float] = None
    status: Status = Status.UNKNOWN
    status_evidence: Optional[str] = None
    review_required: bool = True

class Position(BaseModel):
    source_text: Optional[str] = None
    bet_type: Optional[str] = None
    stake_text: Optional[str] = None
    stake_amount: Optional[float] = None
    odds_text: Optional[str] = None
    status_summary_text: Optional[str] = None
    status: Status = Status.UNKNOWN
    legs: list[Leg] = Field(default_factory=list)
    profit_boost_text: Optional[str] = None
    round_robin_combinations: Optional[list[list[int]]] = None
    exact_payout_supported: bool = True
    review_required: bool = True

class DraftImport(BaseModel):
    import_id: str
    image_hash: str
    positions: list[Position]
    warnings: list[str] = Field(default_factory=list)
    duplicate: bool = False

