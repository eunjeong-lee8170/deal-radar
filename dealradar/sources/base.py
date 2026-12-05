"""The interface every data source implements.

Write your own adapter for a store or feed you are allowed to use (an official API,
an affiliate feed, a public RSS feed, your own CSV export ...). Only `fetch()` is
required; the optional methods let the engine do more checks.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Candidate, Offer


class Source(ABC):
    #: short name used in candidate keys and logs
    name: str = "source"

    @abstractmethod
    def fetch(self) -> list[Candidate]:
        """Return the current candidates (possible deals)."""

    def live_offers(self, candidate: Candidate) -> list[Offer] | None:
        """Current seller list for the candidate's product, used for re-verification.

        Return None if this source cannot provide it (the step is then skipped).
        """
        return candidate.live_offers

    def history(self, candidate: Candidate) -> list[tuple[str, int]]:
        """Daily lowest prices for the product (oldest first). Empty if unknown."""
        return candidate.history
