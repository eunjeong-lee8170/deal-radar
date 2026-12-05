"""Optional AI sanity check: "given these numbers, is this a real deal?"

Skipped automatically when no API key is set. It is a plain JSON-over-HTTP call, so
any OpenAI-compatible endpoint works too (set OPENAI_API_KEY and OPENAI_BASE_URL,
e.g. https://api.x.ai/v1 for xAI Grok, and `provider = "openai"` in config.toml).

Failures never block silently: the pipeline gets `None` (unknown) and, after three
consecutive failures, a warning callback is called once per day.
"""
from __future__ import annotations

import json
import logging
from datetime import date
from typing import Callable

import requests

from .config import Secrets, VerifyConfig
from .models import Candidate, Decision

log = logging.getLogger(__name__)

PROMPT = """You check shopping deal alerts. Use only the numbers given. Reply with JSON:
{{"is_real_deal": true or false, "reason": "one short sentence"}}

Product: {title}
Listed price: {price}
Usual price (90-day average): {usual}
Cheapest at another store: {other}
Per-unit price / usual per-unit: {unit}
Checks already passed: {steps}
Answer false if the numbers are inconsistent (e.g. wrong product, accessory, used item)."""


class LLMVerifier:
    def __init__(self, cfg: VerifyConfig, secrets: Secrets, warn: Callable[[str], None] | None = None) -> None:
        self.cfg, self.secrets, self.warn = cfg, secrets, warn
        self.calls_today, self.day = 0, date.today()
        self.fail_streak, self.warned_on = 0, None

    @classmethod
    def from_settings(cls, cfg: VerifyConfig, secrets: Secrets,
                      warn: Callable[[str], None] | None = None) -> "LLMVerifier | None":
        """None when disabled or no key is configured (the pipeline then skips the step)."""
        key = secrets.openai_api_key if cfg.provider == "openai" else secrets.gemini_api_key
        return cls(cfg, secrets, warn) if cfg.enabled and key else None

    def _ask(self, prompt: str) -> dict:
        if self.cfg.provider == "openai":
            base = (self.secrets.openai_base_url or "https://api.openai.com/v1").rstrip("/")
            r = requests.post(f"{base}/chat/completions", timeout=self.cfg.timeout,
                              headers={"Authorization": f"Bearer {self.secrets.openai_api_key}"},
                              json={"model": self.cfg.model, "temperature": 0,
                                    "response_format": {"type": "json_object"},
                                    "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return json.loads(r.json()["choices"][0]["message"]["content"])
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.cfg.model}:generateContent",
            timeout=self.cfg.timeout, headers={"x-goog-api-key": self.secrets.gemini_api_key or ""},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}})
        r.raise_for_status()
        return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])

    def check(self, c: Candidate, d: Decision) -> tuple[bool | None, str]:
        if date.today() != self.day:
            self.calls_today, self.day = 0, date.today()
        if self.calls_today >= self.cfg.daily_cap:
            return None, "daily AI limit reached - skipped"
        unit = (f"{d.unit.unit_price:.0f} / {d.unit.reference:.0f}" if d.unit and d.unit.reference else "n/a")
        prompt = PROMPT.format(title=c.title, price=c.price, usual=d.usual or "unknown",
                               other=d.other_min.price if d.other_min else "unknown", unit=unit,
                               steps="; ".join(s.detail for s in d.steps if s.ok))
        try:
            answer = self._ask(prompt)
            self.calls_today += 1           # only successful calls count towards the cap
            self.fail_streak = 0
            return bool(answer.get("is_real_deal")), str(answer.get("reason", ""))[:200]
        except Exception as e:              # network, quota, model name, bad JSON ...
            self.fail_streak += 1
            log.warning("AI check failed (%d in a row): %s", self.fail_streak, type(e).__name__)
            if self.fail_streak >= 3 and self.warn and self.warned_on != date.today():
                self.warned_on = date.today()
                self.warn(f"{self.fail_streak}|{type(e).__name__}")
            return None, "AI check unavailable - skipped"
