"""The service loop: fetch → judge → notify, on a fixed interval."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

import requests

from .config import Secrets, Settings
from .i18n import Translator
from .models import Candidate, Decision
from .pipeline import Verifier, evaluate
from .sources.base import Source
from .storage import Storage

log = logging.getLogger(__name__)


class Notifier(Protocol):
    def send_deal(self, c: Candidate, d: Decision) -> bool: ...
    def send_text(self, html: str) -> bool: ...


@dataclass
class Stats:
    checked: int = 0
    alerts: int = 0
    errors: int = 0


class Runner:
    def __init__(self, settings: Settings, secrets: Secrets, sources: list[Source], notifier: Notifier,
                 storage: Storage, t: Translator, verifier: Verifier | None = None) -> None:
        self.settings, self.secrets, self.sources = settings, secrets, sources
        self.notifier, self.storage, self.t, self.verifier = notifier, storage, t, verifier
        self.today = Stats()
        self.day = date.today()

    def judge(self, c: Candidate) -> Decision:
        return evaluate(c, self.settings, self.t, self.verifier)

    def run_once(self) -> Stats:
        stats = Stats()
        for src in self.sources:
            try:
                candidates = src.fetch()
            except Exception:
                log.exception("source %s failed", src.name)
                stats.errors += 1
                continue
            for c in candidates:
                stats.checked += 1
                try:
                    if not c.history:
                        c.history = self.storage.history(c.key)
                    self.storage.record_price(c.key, c.title, c.price, c.source)
                    if self.storage.already_alerted(c.key, c.price, self.settings.realert_drop):
                        continue
                    live = src.live_offers(c)
                    if live is not None:
                        c.live_offers = live
                    d = self.judge(c)
                    log.info("%s %s %s - %s", "ALERT" if d.alert else "skip", c.price, c.title[:50], d.reason)
                    if d.alert and self.notifier.send_deal(c, d):
                        self.storage.mark_alerted(c.key, c.price)
                        stats.alerts += 1
                except Exception:
                    log.exception("failed to process %s", c.key)
                    stats.errors += 1
        return stats

    def _daily(self) -> None:
        if date.today() != self.day:
            self.today, self.day = Stats(), date.today()
            self.storage.prune()
        hh, mm = map(int, self.settings.health_time.split(":"))
        now = datetime.now()
        if (now.hour, now.minute) >= (hh, mm) and self.storage.kv_get("health_sent") != date.today().isoformat():
            body = self.t("health.body", checked=self.today.checked, alerts=self.today.alerts,
                          errors=self.today.errors)
            if self.notifier.send_text(f"<b>{self.t('health.title')}</b>\n{body}"):
                self.storage.kv_set("health_sent", date.today().isoformat())

    def _ping(self) -> None:
        if self.secrets.healthcheck_url:
            try:
                requests.get(self.secrets.healthcheck_url, timeout=10)
            except requests.RequestException as e:
                log.warning("health-check ping failed: %s", type(e).__name__)

    def run_forever(self) -> None:
        log.info("deal-radar started: %d source(s), every %d min", len(self.sources), self.settings.interval_minutes)
        while True:
            started = time.time()
            s = self.run_once()
            self.today.checked += s.checked
            self.today.alerts += s.alerts
            self.today.errors += s.errors
            self._daily()
            self._ping()
            time.sleep(max(5, self.settings.interval_minutes * 60 - (time.time() - started)))
