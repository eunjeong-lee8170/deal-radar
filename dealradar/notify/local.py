"""Local notifier: writes alert cards and charts to a folder instead of sending them."""
from __future__ import annotations

import re
from pathlib import Path

from ..i18n import Translator
from ..models import Candidate, Decision
from .cards import render_card
from .charts import render_chart


class LocalNotifier:
    def __init__(self, out_dir: str | Path, t: Translator) -> None:
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.t = t
        self.saved: list[Path] = []

    def send_text(self, html: str) -> bool:
        print(re.sub(r"<[^>]+>", "", html))
        return True

    def send_deal(self, c: Candidate, d: Decision) -> bool:
        slug = re.sub(r"[^a-z0-9]+", "-", c.key.split(":", 1)[-1].lower()).strip("-") or "item"
        card = self.out / f"card_{slug}.png"
        card.write_bytes(render_card(c, d, self.t))
        self.saved.append(card)
        if c.history:
            chart = self.out / f"chart_{slug}.png"
            chart.write_bytes(render_chart(c.history, c.price, self.t))
            self.saved.append(chart)
        return True
