"""A polite HTTP client: honest User-Agent, per-host rate limit, and back-off when refused.

If a site answers 403 / 429 / 503 the host is paused (15 min, doubling up to
`max_backoff_minutes`). The pause is never worked around - no proxy rotation, no
browser impersonation. When a storage object is given, pauses survive restarts.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any
from urllib.parse import urlparse

import requests

from .config import HttpConfig

log = logging.getLogger(__name__)


class PoliteClient:
    def __init__(self, cfg: HttpConfig, storage: Any | None = None) -> None:
        self.cfg = cfg
        self.storage = storage
        self.session = requests.Session()
        self.session.headers["User-Agent"] = cfg.user_agent
        self._last: dict[str, float] = {}
        self._pause: dict[str, tuple[float, int]] = {}   # host -> (resume_at, consecutive refusals)
        if storage:
            try:
                for h, (until, n) in json.loads(storage.kv_get("http_pause", "{}")).items():
                    self._pause[h] = (float(until), int(n))
            except (ValueError, TypeError):
                pass

    def _save(self) -> None:
        if self.storage:
            self.storage.kv_set("http_pause", json.dumps(self._pause))

    def paused(self, host: str) -> int:
        """Minutes left for a paused host (0 = not paused)."""
        until = self._pause.get(host, (0.0, 0))[0]
        return max(0, int((until - time.time()) / 60))

    def get(self, url: str) -> requests.Response | None:
        host = urlparse(url).netloc
        if self.paused(host):
            return None
        wait = self.cfg.min_interval_seconds - (time.time() - self._last.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        self._last[host] = time.time()
        try:
            r = self.session.get(url, timeout=self.cfg.timeout)
        except requests.RequestException as e:
            log.warning("request to %s failed: %s", host, type(e).__name__)
            return None
        if r.status_code in (403, 429, 503):
            n = self._pause.get(host, (0.0, 0))[1] + 1
            minutes = min(self.cfg.max_backoff_minutes, 15 * 2 ** (n - 1))
            self._pause[host] = (time.time() + minutes * 60, n)
            self._save()
            log.warning("%s refused the request (%s) - pausing %d min, not retrying around it",
                        host, r.status_code, minutes)
            return None
        if host in self._pause:
            self._pause.pop(host)
            self._save()
        return r
