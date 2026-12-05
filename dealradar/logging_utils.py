"""Logging setup with a filter that masks secrets before anything is written."""
from __future__ import annotations

import logging
import os
import re
from logging.handlers import RotatingFileHandler

from .config import SECRET_ENV_VARS

# Patterns that look like secrets even if they are not in the environment.
_PATTERNS = [
    re.compile(r"\d{6,12}:[A-Za-z0-9_-]{30,}"),                 # Telegram bot token (also inside /bot<token>/)
    re.compile(r"(?i)([?&](?:key|api_key|token)=)[^&\s]+"),    # key=... in query strings
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._-]{12,}"),         # Authorization: Bearer ...
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),                 # Google API key
    re.compile(r"\b(?:sk|xai)-[A-Za-z0-9_-]{16,}\b"),          # OpenAI / xAI style keys
]


def mask(text: str, secrets: list[str] | None = None) -> str:
    """Replace secret values and secret-looking strings with '***'."""
    values = secrets if secrets is not None else [os.getenv(k, "") for k in SECRET_ENV_VARS]
    for value in sorted({v for v in values if v and len(v) >= 6}, key=len, reverse=True):
        text = text.replace(value, "***")
    for pat in _PATTERNS:
        text = pat.sub(lambda m: (m.group(1) if m.groups() else "") + "***", text)
    return text


class SecretMaskFilter(logging.Filter):
    """Masks TELEGRAM_BOT_TOKEN, GEMINI_API_KEY, OPENAI_API_KEY and HEALTHCHECK_URL in every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        masked = mask(message)
        if masked != message:
            record.msg, record.args = masked, None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = mask(record.exc_text)
        return True


def setup_logging(log_file: str | None = None, level: int = logging.INFO) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_file:
        handlers.append(RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"))
    for h in handlers:
        h.addFilter(SecretMaskFilter())
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers[:] = handlers
    root.setLevel(level)
