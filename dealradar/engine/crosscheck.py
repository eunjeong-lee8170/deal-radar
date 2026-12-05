"""Cross-check: skip the alert if the same product is already cheaper somewhere else."""
from __future__ import annotations

from dataclasses import dataclass

from ..models import Candidate, Offer
from .matching import same_product


@dataclass
class CrossCheck:
    ok: bool
    cheapest: Offer | None      # cheapest matching offer at another store (None = nothing found)


def cross_check(candidate: Candidate, offers: list[Offer], tolerance: float = 0.0) -> CrossCheck:
    """Compare the candidate with offers from other stores.

    Offers that are the candidate itself (same offer_id) are ignored - comparing a
    listing with itself would make every price look like the market price.
    """
    matching = [o for o in offers
                if o.offer_id != candidate.key
                and o.price > candidate.price * 0.5         # ignore obvious accessories / parts
                and (not o.title or same_product(candidate.title, o.title))]
    if not matching:
        return CrossCheck(True, None)
    cheapest = min(matching, key=lambda o: o.price)
    return CrossCheck(cheapest.price >= candidate.price * (1 - tolerance), cheapest)
