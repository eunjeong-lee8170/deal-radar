"""Filter out 'bait' listings: half-price offers posted by unknown marketplace sellers.

A common scam on open marketplaces: an unknown seller lists an expensive appliance far
below every other store, then asks buyers to "call to confirm stock" and pay by bank
transfer. Real discounts rarely look like that - when a price really drops, other
stores or the official store usually match it.

A listing is treated as suspicious when
  1. its text contains phrases such as "call to order" or "bank transfer only", or
  2. it is more than (1 - price_ratio) cheaper than the median of the next sellers AND
     no independent seller (different marketplace group, or an official store) is within
     `near_ratio` of its price.
Official stores and trusted sellers are never flagged.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from ..config import SuspectConfig
from ..models import Offer


@dataclass
class Suspect:
    offer: Offer
    code: str           # "words" or "alone"
    word: str = ""
    pct: int = 0
    reference: int = 0


def _group(offer: Offer, cfg: SuspectConfig) -> str:
    return cfg.seller_groups.get(offer.seller, offer.seller)


def _trusted(offer: Offer, cfg: SuspectConfig) -> bool:
    name = offer.seller.lower()
    return offer.official or any(t.lower() in name for t in cfg.trusted_sellers)


def _word_hit(offer: Offer, cfg: SuspectConfig) -> str | None:
    text = offer.title.lower().replace(" ", "")
    for w in cfg.words:
        if w.lower().replace(" ", "") in text:
            return w
    return None


def suspect_reason(offer: Offer, others: list[Offer], cfg: SuspectConfig) -> Suspect | None:
    """Why `offer` looks like bait, or None. `others` are the remaining offers, cheapest first."""
    word = _word_hit(offer, cfg)
    if word:
        return Suspect(offer, "words", word=word)
    if _trusted(offer, cfg):
        return None
    for o in others:
        if o.price <= offer.price * cfg.near_ratio and (o.official or _group(o, cfg) != _group(offer, cfg)):
            return None                      # an independent seller confirms the price
    ref_prices = [o.price for o in others[:5]]
    if not ref_prices:
        return None
    ref = median(ref_prices)
    if offer.price < ref * cfg.price_ratio:
        return Suspect(offer, "alone", pct=round((1 - offer.price / ref) * 100), reference=int(ref))
    return None


def split_offers(offers: list[Offer], cfg: SuspectConfig) -> tuple[list[Offer], list[Suspect]]:
    """Remove suspicious offers from the cheap end. Returns (clean offers, suspects)."""
    rows = sorted(offers, key=lambda o: o.price)
    suspects: list[Suspect] = []
    while rows:
        s = suspect_reason(rows[0], rows[1:], cfg)
        if not s:
            break
        suspects.append(s)
        rows.pop(0)
    # phrase-based suspects can sit anywhere in the list
    clean: list[Offer] = []
    for o in rows:
        word = _word_hit(o, cfg)
        if word:
            suspects.append(Suspect(o, "words", word=word))
        else:
            clean.append(o)
    return clean, suspects
