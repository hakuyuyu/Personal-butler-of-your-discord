from dataclasses import dataclass, field
from typing import List, Optional, Dict, Literal
from datetime import datetime

@dataclass
class RawDiscordMessage:
    source: Literal["discord"]
    source_id: str
    source_type: Literal["channel", "user"]
    message_id: str
    author_id: str
    timestamp: str  # ISO8601
    content: str
    attachments: List[str] = field(default_factory=list)

@dataclass
class NormalizedFlow:
    ticker: str
    underlying: str
    option_type: Literal["call", "put"]
    strike: float
    expiration: str  # YYYY-MM-DD
    premium_usd: float
    labels: Dict[str, any]  # {"sentiment": "bullish", "flags": ["STO"]}
    classified_position: Literal["long_call", "long_put", "short_call", "short_put", "close_call", "close_put", "unknown"]
    contract_applied: str

@dataclass
class MarketData:
    price: float
    vwap_pct: Optional[float] = None
    atr_pct: Optional[float] = None
    iv_pct: Optional[float] = None
    delta: Optional[float] = None
    vega: Optional[str] = None  # "high", "low", etc. or number

@dataclass
class ComputedData:
    dte: int
    horizon: str  # "Short", "Medium", "Long"

@dataclass
class EnrichedFlow:
    normalized_flow: NormalizedFlow
    market: MarketData
    computed: ComputedData
