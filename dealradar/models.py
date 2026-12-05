"""Plain data types shared by sources, the engine and the notifiers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Offer:
    """One seller's current price for a product."""

    seller: str
    price: int
    title: str = ""
    url: str = ""
    official: bool = False      # an official brand store (never treated as suspicious)
    offer_id: str = ""          # lets the engine recognise "this is the candidate itself"


@dataclass
class Candidate:
    """A possible deal produced by a source adapter."""

    key: str                    # stable id, e.g. "rss:12345" or "demo:laptop-1"
    source: str
    title: str
    price: int                  # the price the source listed
    url: str = ""
    category: str = "general"   # general / digital / laptop / pc_parts / appliance / consumable
    history: list[tuple[str, int]] = field(default_factory=list)  # (YYYY-MM-DD, lowest price that day)
    live_offers: list[Offer] | None = None   # current seller list, used for live re-verification
    elsewhere: list[Offer] = field(default_factory=list)          # same product at other stores
    market_price: int | None = None          # second-hand market price, if the source knows it
    unit_low: float | None = None            # recent lowest price per unit (consumables)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Step:
    """One check in the pipeline and its outcome (printed in demo mode)."""

    name: str
    ok: bool | None             # None = skipped
    detail: str


@dataclass
class UnitView:
    """How a per-unit price compares with the usual per-unit price."""

    units: int
    unit_price: float
    reference: float | None
    limit: float | None         # alert threshold (reference x (1 - min discount))
    recent_low: float | None
    tone: str                   # great / good / soso / usual / bad / unknown
    pct: int | None             # % below the reference (negative = more expensive)


@dataclass
class Resale:
    market: int
    profit: int
    margin: float


@dataclass
class Decision:
    alert: bool
    kind: str                   # "deal" | "unit_deal" | "rejected"
    reason: str
    steps: list[Step] = field(default_factory=list)
    rule: str = ""
    discount: float = 0.0
    usual: int | None = None
    low: int | None = None
    record_low: bool = False
    unit: UnitView | None = None
    other_min: Offer | None = None
    resale: Resale | None = None
    seller: str = ""            # seller that still has the price after re-verification
