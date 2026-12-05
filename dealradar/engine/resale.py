"""Resale profit estimate: could you buy this deal and resell it unopened at a profit?

No marketplace is scraped here. The market price comes from the source adapter
(`Candidate.market_price`) when it knows it; otherwise it is estimated from the price
other stores ask, scaled by a per-category ratio (sealed second-hand items sell below
the cheapest new price).
"""
from __future__ import annotations

from ..config import ResaleConfig
from ..models import Resale


def market_price(adapter_price: int | None, usual: int | None, other_min: int | None,
                 rule: str, cfg: ResaleConfig) -> int | None:
    """Best guess of what a buyer would pay for a sealed unit."""
    if adapter_price:
        return adapter_price
    new_prices = [p for p in (usual, other_min) if p]
    if not new_prices:
        return None
    ratio = cfg.ratios.get(rule, cfg.ratios.get("default", 0.70))
    return round(min(new_prices) * ratio)


def estimate(buy: int, market: int, cfg: ResaleConfig) -> Resale:
    """Profit after marketplace fee, shipping and packing."""
    profit = round(market * (1 - cfg.fee) - cfg.shipping - cfg.packing - buy)
    return Resale(market=market, profit=profit, margin=profit / buy if buy else 0.0)
