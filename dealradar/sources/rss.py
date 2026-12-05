"""Generic RSS adapter for deal feeds that are published for public consumption.

Only use feeds whose terms allow automated reading. The adapter reads item titles such as
"[Store] Product name (₩129,000 / free shipping)" and extracts the price. RSS items carry
no price history, so the pipeline compares them with your `[[watchlist]]` prices.
"""
from __future__ import annotations

import hashlib
import logging
import re
import xml.etree.ElementTree as ET

from ..config import RssSourceConfig
from ..http import PoliteClient
from ..models import Candidate
from .base import Source

log = logging.getLogger(__name__)

_PRICE = re.compile(r"(?:₩|\$|€|¥)\s*([\d,]+(?:\.\d+)?)|([\d,]{4,})\s*(?:원|won|krw)", re.I)
_STORE = re.compile(r"^\s*\[([^\]]{1,30})\]")
_SKIP = re.compile(r"sold out|expired|ended|price error|품절|종료|마감|가격오류", re.I)


def parse_price(title: str) -> int | None:
    m = _PRICE.search(title)
    if not m:
        return None
    raw = (m.group(1) or m.group(2)).replace(",", "")
    try:
        return round(float(raw))             # amounts are whole currency units: $59.99 -> 60
    except ValueError:
        return None


class RssSource(Source):
    def __init__(self, cfg: RssSourceConfig, client: PoliteClient) -> None:
        self.cfg = cfg
        self.client = client
        self.name = f"rss:{cfg.name}"

    def _category(self, title: str) -> str:
        t = title.lower()
        for word, category in self.cfg.category_hints.items():
            if word.lower() in t:
                return category
        return "general"

    def parse(self, xml_text: str) -> list[Candidate]:
        out: list[Candidate] = []
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as e:
            log.warning("%s: invalid RSS (%s)", self.name, e)
            return out
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            if not title or _SKIP.search(title):
                continue
            price = parse_price(title)
            if not price:
                continue
            guid = item.findtext("guid") or link or title
            store = _STORE.match(title)
            out.append(Candidate(
                key=f"{self.name}:{hashlib.sha1(guid.encode()).hexdigest()[:12]}",
                source=self.name, title=_STORE.sub("", title).strip(), price=price, url=link,
                category=self._category(title), extra={"store": store.group(1) if store else ""}))
        return out

    def fetch(self) -> list[Candidate]:
        r = self.client.get(self.cfg.url)
        if r is None or r.status_code != 200:
            return []
        return self.parse(r.text)

    def live_offers(self, candidate: Candidate):   # RSS posts have no seller list
        return None
