import logging

from dealradar.logging_utils import SecretMaskFilter, mask

TOKEN = "123456789:AAH" + "x" * 32
GEMINI = "AIza" + "y" * 35
HEALTH = "https://hc-ping.com/0f3e2a7c-1111-2222-3333-444455556666"


def test_mask_env_secrets(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    monkeypatch.setenv("GEMINI_API_KEY", GEMINI)
    monkeypatch.setenv("HEALTHCHECK_URL", HEALTH)
    text = f"POST https://api.telegram.org/bot{TOKEN}/sendPhoto key={GEMINI} ping {HEALTH}"
    out = mask(text)
    assert TOKEN not in out and GEMINI not in out and HEALTH not in out


def test_mask_patterns_without_env():
    out = mask(f"bot{TOKEN} Authorization: Bearer sk-abcdefghijklmnopqrstuv", secrets=[])
    assert "AAH" not in out and "sk-abc" not in out


def test_filter_masks_log_records(monkeypatch, caplog):
    monkeypatch.setenv("GEMINI_API_KEY", GEMINI)
    logger = logging.getLogger("t")
    logger.addFilter(SecretMaskFilter())
    with caplog.at_level(logging.INFO, logger="t"):
        logger.info("calling with %s", GEMINI)
    assert GEMINI not in caplog.text and "***" in caplog.text
