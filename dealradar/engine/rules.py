"""Discount rules: is the listed price far enough below what the product usually costs?

Different product groups need different thresholds. A 25% drop on a flagship phone is
rare and worth knowing; a 25% "discount" on a generic gadget usually is not.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

from ..config import ConsumableRule, RulesConfig


@dataclass
class RuleResult:
    passed: bool
    rule: str            # premium / laptop / pc_parts / general
    discount: float      # 0.30 = 30% below usual
    usual: int | None
    low: int | None
    record_low: bool
    need: float          # required discount for this rule
    min_usual: int = 0


def excluded_word(title: str, words: list[str]) -> str | None:
    """Return the first exclusion word found in the title (case- and space-insensitive)."""
    t = title.lower().replace(" ", "")
    for w in words:
        if w.lower().replace(" ", "") in t:
            return w
    return None


def _has_any(title: str, words: list[str]) -> bool:
    t = title.lower()
    return any(w.lower() in t for w in words)


def detect_rule(title: str, cfg: RulesConfig) -> str:
    if _has_any(title, cfg.laptop_words):
        return "laptop"
    if _has_any(title, cfg.premium_words):
        return "premium"
    if _has_any(title, cfg.pc_words):
        return "pc_parts"
    return "general"


def baseline(history: list[tuple[str, int]]) -> tuple[int | None, int | None]:
    """Usual price (average) and lowest price from a daily price history."""
    prices = [p for _, p in history if p > 0]
    if len(prices) < 7:
        return None, None
    avg = mean(prices)
    step = 100 if avg >= 10_000 else 1       # display-friendly: ₩2,397,900 rather than ₩2,397,867
    return int(round(avg / step) * step), min(prices)


def judge(title: str, price: int, usual: int | None, low: int | None, cfg: RulesConfig) -> RuleResult:
    """Apply the threshold of the rule that matches the title."""
    rule = detect_rule(title, cfg)
    if not usual:
        return RuleResult(False, rule, 0.0, None, low, False, 0.0)
    discount = 1 - price / usual
    record_low = bool(low) and price < low   # strictly below everything seen in the window

    if rule == "premium":
        need, min_usual = cfg.premium_min_discount, cfg.premium_min_usual
        passed = discount >= need
    elif rule == "laptop":
        need, min_usual = cfg.laptop_min_discount, cfg.general_min_usual
        passed = discount >= need or (record_low and discount >= cfg.laptop_record_low_discount)
    elif rule == "pc_parts":
        need, min_usual = cfg.pc_min_discount, cfg.general_min_usual
        passed = discount >= need or (record_low and discount >= cfg.pc_record_low_discount)
    else:
        need, min_usual = cfg.general_min_discount, cfg.general_min_usual
        passed = discount >= need
    if usual < min_usual:
        passed = False
    return RuleResult(passed, rule, discount, usual, low, record_low, need, min_usual)


def consumable_rule(title: str, cfg: RulesConfig) -> ConsumableRule | None:
    """The consumable rule whose keywords all appear in the title, if any."""
    t = title.lower()
    for rule in cfg.consumables:
        if all(k.lower() in t for k in rule.keywords):
            return rule
    return None
