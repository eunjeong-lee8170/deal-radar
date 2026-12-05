"""Text parts of an alert: the detail lines and the Telegram caption."""
from __future__ import annotations

from html import escape

from ..i18n import Translator
from ..models import Candidate, Decision
from ..pipeline import unit_message

TONE_EMOJI = {"great": "🟢", "good": "🟢", "soso": "🟡", "usual": "🟡", "bad": "🔴", "unknown": "⚪"}


def detail_lines(c: Candidate, d: Decision, t: Translator) -> list[str]:
    lines = []
    if d.usual:
        lines.append(t("detail.usual", usual=t.money(d.usual), low=t.money(d.low)))
    if d.other_min:
        lines.append(t("detail.elsewhere", price=t.money(d.other_min.price), seller=d.other_min.seller))
    if d.seller:
        lines.append(t("detail.recheck", price=t.money(c.price), seller=d.seller))
    if d.resale:
        lines.append(t("detail.resale", profit=t.money(d.resale.profit), market=t.money(d.resale.market)))
    ai = next((s for s in d.steps if s.name == t("step.ai") and s.ok), None)
    if ai:
        lines.append(t("detail.ai", text=ai.detail))
    return lines


def caption(c: Candidate, d: Decision, t: Translator) -> str:
    """Short HTML caption for the Telegram photo."""
    title = escape(c.title[:80])
    if d.unit:
        u = d.unit
        head = (f"{TONE_EMOJI[u.tone]} <b>{escape(t('per_unit', price=t.money(t.round(u.unit_price))))} — "
                f"{escape(t('tone.' + u.tone))}</b>")
        body = escape(unit_message(u, t))
        total = escape(t("total", price=t.money(c.price), units=u.units))
        return f"{head}\n{title}\n{body}\n{total}"
    pct = f" (-{round(d.discount * 100)}%)" if d.discount > 0 else ""
    usual = f" · {t('usual')} {t.money(d.usual)}" if d.usual else ""
    lines = [f"🔥 <b>{t.money(c.price)}</b>{pct}{escape(usual)}", title]
    if d.record_low:
        lines.append("🟣 " + escape(t("detail.record")))
    lines += [escape(x) for x in detail_lines(c, d, t)[1:3]]
    return "\n".join(lines)
