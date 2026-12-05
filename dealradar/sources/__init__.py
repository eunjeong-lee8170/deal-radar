"""Source adapters. Each adapter turns some data feed into `Candidate` objects."""
from .base import Source
from .demo import DemoSource
from .rss import RssSource

__all__ = ["Source", "DemoSource", "RssSource"]
