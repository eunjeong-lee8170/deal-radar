"""Load settings from config.toml (Python 3.11+ `tomllib`) and secrets from the environment.

Secrets (bot token, API keys, health-check URL) are never read from config.toml:
they come from environment variables or a local `.env` file (see .env.example).
"""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PACKAGE_DIR = Path(__file__).resolve().parent
EXAMPLE_CONFIG = PACKAGE_DIR.parent / "config.example.toml"

DEFAULT_EXCLUDE = ["refurbished", "refurb", "renewed", "open box", "open-box", "used", "pre-owned",
                   "display model", "returned", "리퍼", "중고", "반품", "전시", "단순개봉", "개봉상품"]
DEFAULT_SUSPECT_WORDS = ["call to order", "call for stock", "contact before ordering", "bank transfer only",
                         "전화문의", "재고문의", "재고확인", "구매전문의", "카톡문의", "계좌이체", "무통장"]


@dataclass
class ConsumableRule:
    name: str
    keywords: list[str]
    reference_unit_price: float
    min_discount: float = 0.07


@dataclass
class RulesConfig:
    exclude_words: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDE))
    general_min_usual: int = 50_000
    general_min_discount: float = 0.50
    premium_words: list[str] = field(default_factory=lambda: ["apple", "iphone", "ipad", "macbook", "airpods",
                                                              "samsung galaxy", "galaxy s", "galaxy tab"])
    premium_min_usual: int = 100_000
    premium_min_discount: float = 0.25
    laptop_words: list[str] = field(default_factory=lambda: ["laptop", "notebook", "gram", "galaxy book",
                                                             "macbook", "thinkpad", "zenbook"])
    laptop_min_discount: float = 0.20
    laptop_record_low_discount: float = 0.15
    pc_words: list[str] = field(default_factory=lambda: ["ryzen", "core ultra", "geforce", "rtx", "radeon",
                                                         "ssd", "ddr5", "motherboard", "monitor"])
    pc_min_discount: float = 0.15
    pc_record_low_discount: float = 0.10
    consumables: list[ConsumableRule] = field(default_factory=list)


@dataclass
class SuspectConfig:
    categories: list[str] = field(default_factory=lambda: ["digital", "laptop", "pc_parts", "appliance"])
    price_ratio: float = 0.70          # below 70% of the other sellers' median = suspicious
    near_ratio: float = 1.05           # another independent seller within 5% clears the listing
    words: list[str] = field(default_factory=lambda: list(DEFAULT_SUSPECT_WORDS))
    trusted_sellers: list[str] = field(default_factory=lambda: ["official"])
    seller_groups: dict[str, str] = field(default_factory=dict)  # marketplaces that share one seller pool


@dataclass
class ResaleConfig:
    categories: list[str] = field(default_factory=lambda: ["digital", "laptop", "pc_parts"])
    fee: float = 0.06
    shipping: int = 4_000
    packing: int = 1_500
    min_profit: int = 50_000
    ratios: dict[str, float] = field(default_factory=lambda: {"premium": 0.92, "laptop": 0.85,
                                                              "pc_parts": 0.85, "default": 0.70})


@dataclass
class VerifyConfig:
    enabled: bool = True
    provider: str = "gemini"           # "gemini" or "openai" (any OpenAI-compatible API, e.g. xAI)
    model: str = "gemini-flash-lite-latest"
    daily_cap: int = 200
    timeout: int = 60


@dataclass
class HttpConfig:
    user_agent: str = "deal-radar/0.1 (+https://github.com/eunjeong-lee8170/deal-radar)"
    min_interval_seconds: float = 2.0  # per host
    timeout: int = 20
    max_backoff_minutes: int = 360


@dataclass
class RssSourceConfig:
    name: str
    url: str
    category_hints: dict[str, str] = field(default_factory=dict)


@dataclass
class WatchItem:
    """A product you care about, with the price you consider 'usual'."""

    name: str
    usual_price: int
    category: str = "general"


@dataclass
class Settings:
    lang: str = "en"
    currency: str = "KRW"
    interval_minutes: int = 10
    health_time: str = "22:00"
    realert_drop: float = 0.05         # alert again only if the price drops another 5%
    db_path: str = "dealradar.db"
    send_chart: bool = True
    rules: RulesConfig = field(default_factory=RulesConfig)
    suspect: SuspectConfig = field(default_factory=SuspectConfig)
    resale: ResaleConfig = field(default_factory=ResaleConfig)
    verify: VerifyConfig = field(default_factory=VerifyConfig)
    http: HttpConfig = field(default_factory=HttpConfig)
    rss: list[RssSourceConfig] = field(default_factory=list)
    watchlist: list[WatchItem] = field(default_factory=list)


@dataclass
class Secrets:
    telegram_token: str | None
    telegram_chat_id: str | None
    gemini_api_key: str | None
    openai_api_key: str | None
    openai_base_url: str | None
    healthcheck_url: str | None

    @classmethod
    def from_env(cls) -> "Secrets":
        get = lambda k: (os.getenv(k) or "").strip() or None  # noqa: E731
        return cls(get("TELEGRAM_BOT_TOKEN"), get("TELEGRAM_CHAT_ID"), get("GEMINI_API_KEY"),
                   get("OPENAI_API_KEY"), get("OPENAI_BASE_URL"), get("HEALTHCHECK_URL"))


SECRET_ENV_VARS = ["TELEGRAM_BOT_TOKEN", "GEMINI_API_KEY", "OPENAI_API_KEY", "HEALTHCHECK_URL"]


def load_dotenv_if_present() -> None:
    """Load a local .env file if python-dotenv is installed (optional)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _pick(cls: type, raw: dict[str, Any]) -> Any:
    """Build a dataclass from a dict, ignoring unknown keys."""
    names = cls.__dataclass_fields__.keys()
    return cls(**{k: v for k, v in raw.items() if k in names})


def load_settings(path: str | Path | None = None) -> Settings:
    """Read config.toml. Falls back to config.example.toml, then to built-in defaults."""
    candidates = [Path(path)] if path else [Path(os.getenv("DEALRADAR_CONFIG", "config.toml")), EXAMPLE_CONFIG]
    raw: dict[str, Any] = {}
    for p in candidates:
        if p.is_file():
            with p.open("rb") as fh:
                raw = tomllib.load(fh)
            break
    general = raw.get("general", {})
    rules_raw = dict(raw.get("rules", {}))
    consumables = [_pick(ConsumableRule, c) for c in rules_raw.pop("consumables", [])]
    s = Settings(
        lang=general.get("lang", "en"),
        currency=general.get("currency", "KRW"),
        interval_minutes=general.get("interval_minutes", 10),
        health_time=general.get("health_time", "22:00"),
        realert_drop=general.get("realert_drop", 0.05),
        db_path=general.get("db_path", "dealradar.db"),
        send_chart=general.get("send_chart", True),
        rules=_pick(RulesConfig, rules_raw),
        suspect=_pick(SuspectConfig, raw.get("suspect", {})),
        resale=_pick(ResaleConfig, raw.get("resale", {})),
        verify=_pick(VerifyConfig, raw.get("verify", {})),
        http=_pick(HttpConfig, raw.get("http", {})),
        rss=[_pick(RssSourceConfig, r) for r in raw.get("sources", {}).get("rss", [])],
        watchlist=[_pick(WatchItem, w) for w in raw.get("watchlist", [])],
    )
    s.rules.consumables = consumables
    return s
