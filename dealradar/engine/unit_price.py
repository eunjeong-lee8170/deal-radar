"""Per-unit pricing for multi-pack consumables (diapers, wipes, detergent pods ...).

Bundles hide the real price: "60 ct x 3 for 49,900" and "26 ct for 9,900" cannot be
compared by total price. This module reads the unit count from a listing title and
judges the price per unit against a reference.
"""
from __future__ import annotations

import re

from ..models import UnitView

_UNIT_WORDS = r"(?:ct|count|pcs|pieces|sheets|pads|매|개입|개|장|롤)"
_PACK_WORDS = r"(?:packs?|boxes|box|팩|박스|봉|세트)"

# "60 ct x 3", "48매x3팩", "60 x 3 ct"
_MULTI = [
    re.compile(rf"(\d{{1,4}})\s*{_UNIT_WORDS}\s*[x×*]\s*(\d{{1,3}})\s*{_PACK_WORDS}?", re.I),
    re.compile(rf"(\d{{1,4}})\s*[x×*]\s*(\d{{1,3}})\s*{_UNIT_WORDS}", re.I),
]
# "144 count", "144매"
_SINGLE = re.compile(rf"(\d{{1,4}})\s*{_UNIT_WORDS}(?![a-z])", re.I)
# "3 packs of 60", "60매 3팩" (packs written after a separate count)
_PACKS_OF = re.compile(rf"(\d{{1,3}})\s*{_PACK_WORDS}\s*(?:of\s*)?(\d{{1,4}})\s*{_UNIT_WORDS}?", re.I)
_TRAILING_PACKS = re.compile(rf"(\d{{1,4}})\s*{_UNIT_WORDS}\s+(\d{{1,3}})\s*{_PACK_WORDS}", re.I)


def parse_units(title: str) -> int | None:
    """Return the total number of units in a listing title, or None if unclear."""
    t = title.replace(",", "")
    for pat in _MULTI:
        m = pat.search(t)
        if m:
            return int(m.group(1)) * int(m.group(2))
    m = _TRAILING_PACKS.search(t)
    if m:
        return int(m.group(1)) * int(m.group(2))
    m = _PACKS_OF.search(t)
    if m and re.search(r"\bof\b", m.group(0), re.I):
        return int(m.group(1)) * int(m.group(2))
    m = _SINGLE.search(t)
    if m:
        return int(m.group(1))
    return None


def assess(price: int, units: int, reference: float | None, min_discount: float,
           recent_low: float | None = None) -> UnitView:
    """Compare price-per-unit with the reference and grade it.

    tone:
      great  - at or below the recent per-unit low
      good   - at or below the alert limit (reference x (1 - min_discount))
      soso   - at least 2% below the reference, but above the limit
      usual  - within 2% of the reference
      bad    - more expensive than the reference
    """
    unit = price / units
    if not reference:
        return UnitView(units, unit, None, None, recent_low, "unknown", None)
    limit = reference * (1 - min_discount) if min_discount else None
    pct = round((reference - unit) / reference * 100)
    if recent_low and unit <= recent_low and unit < reference:
        tone = "great"
    elif (limit and unit <= limit) or (not limit and pct >= 10):
        tone = "good"
    elif unit < reference and pct >= 2:
        tone = "soso"
    elif unit <= reference:
        tone = "usual"
    else:
        tone = "bad"
    return UnitView(units, unit, reference, limit, recent_low, tone, pct)


def is_alert_tone(view: UnitView) -> bool:
    return view.tone in ("great", "good")
