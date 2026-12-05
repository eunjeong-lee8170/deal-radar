"""Demo adapter: fictional products from demo_data.json, no network access.

Each product is crafted to exercise one part of the pipeline (a real deal, a bait
listing, a vanished price, a bundle that only looks cheap ...).
"""
from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from ..models import Candidate, Offer
from .base import Source

DATA_FILE = Path(__file__).with_name("demo_data.json")


def make_history(spec: dict[str, Any], days: int = 90, end: date | None = None) -> list[tuple[str, int]]:
    """Deterministic daily prices: base x trend x small noise, with optional dips."""
    rng = random.Random(spec.get("seed", 1))
    end = end or date.today() - timedelta(days=1)
    base, noise, trend = spec["base"], spec.get("noise", 0.01), spec.get("trend", 0.0)
    dips = {int(day): float(factor) for day, factor in spec.get("dips", [])}
    out = []
    for i in range(days):
        level = base * (1 + trend * i / days) * (1 + rng.uniform(-noise, noise)) * dips.get(i, 1.0)
        step = 1000 if base >= 100_000 else 100
        out.append(((end - timedelta(days=days - 1 - i)).isoformat(), int(round(level / step) * step)))
    return out


class DemoSource(Source):
    name = "demo"

    def __init__(self, path: Path = DATA_FILE) -> None:
        self.path = path

    def fetch(self) -> list[Candidate]:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        out = []
        for c in raw["candidates"]:
            key = f"demo:{c['id']}"

            def offers(rows: list[dict[str, Any]] | None) -> list[Offer]:
                return [Offer(seller=o["seller"], price=o["price"], title=o.get("title", ""),
                              official=o.get("official", False), offer_id=key if o.get("self") else "")
                        for o in rows or []]

            out.append(Candidate(
                key=key, source=self.name, title=c["title"], price=c["price"], url=c.get("url", ""),
                category=c.get("category", "general"),
                history=make_history(c["history"]) if "history" in c else [],
                live_offers=offers(c["live_offers"]) if "live_offers" in c else None,
                elsewhere=offers(c.get("elsewhere")),
                market_price=c.get("market_price"), unit_low=c.get("unit_low"),
                extra={k: c[k] for k in ("store_says",) if k in c}))
        return out
