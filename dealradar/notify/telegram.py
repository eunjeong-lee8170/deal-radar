"""Telegram Bot API notifier (sendMessage / sendPhoto). Token and chat id come from the environment."""
from __future__ import annotations

import json
import logging

import requests

from ..i18n import Translator
from ..models import Candidate, Decision
from .cards import render_card
from .charts import render_chart
from .text import caption

log = logging.getLogger(__name__)
API = "https://api.telegram.org/bot{token}/{method}"


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str, t: Translator, send_chart: bool = True, timeout: int = 30) -> None:
        self.token, self.chat_id, self.t = token, chat_id, t
        self.send_chart, self.timeout = send_chart, timeout

    def _post(self, method: str, **kw) -> bool:
        try:
            r = requests.post(API.format(token=self.token, method=method), timeout=self.timeout, **kw)
        except requests.RequestException as e:
            log.error("telegram %s failed: %s", method, type(e).__name__)
            return False
        if not r.ok:
            log.error("telegram %s failed: %s %s", method, r.status_code, r.text[:200])
        return r.ok

    def send_text(self, html: str) -> bool:
        return self._post("sendMessage", json={"chat_id": self.chat_id, "text": html[:4000], "parse_mode": "HTML",
                                               "disable_web_page_preview": True})

    def send_photo(self, png: bytes, html_caption: str, button_url: str = "") -> bool:
        data = {"chat_id": self.chat_id, "caption": html_caption[:1000], "parse_mode": "HTML"}
        if button_url:
            data["reply_markup"] = json.dumps({"inline_keyboard": [[{"text": "Open ↗", "url": button_url}]]})
        return self._post("sendPhoto", data=data, files={"photo": ("card.png", png, "image/png")})

    def send_deal(self, c: Candidate, d: Decision) -> bool:
        """Send the card (and the 90-day chart). Returns False if Telegram did not accept it."""
        ok = self.send_photo(render_card(c, d, self.t), caption(c, d, self.t), c.url)
        if ok and self.send_chart and c.history:
            self.send_photo(render_chart(c.history, c.price, self.t), self.t("chart.title"))
        return ok
