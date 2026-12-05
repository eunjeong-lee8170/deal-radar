"""Render an alert as a card image (PNG) with Pillow.

Regular deals show the price, the discount and the usual price. Per-unit deals show the
price per unit, a verdict ("Great price") and a colour gauge: green up to the alert
price, yellow up to the usual price, red above it, with a marker for "now".
"""
from __future__ import annotations

import io
from datetime import date

from PIL import Image, ImageDraw

from ..i18n import Translator
from ..models import Candidate, Decision, UnitView
from ..pipeline import unit_message
from .fonts import font
from .text import detail_lines

WHITE, INK, GREY, LINE = (255, 255, 255), (24, 24, 27), (113, 113, 122), (228, 228, 231)
BAND = {"deal": (224, 49, 49), "unit_deal": (47, 158, 68)}
TONE = {"great": (47, 158, 68), "good": (47, 158, 68), "soso": (217, 119, 6), "usual": (217, 119, 6),
        "bad": (220, 38, 38), "unknown": (113, 113, 122)}
PURPLE = (112, 72, 232)


def _wrap(draw: ImageDraw.ImageDraw, text: str, f, max_w: int, max_lines: int = 3) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    # Avoid an awkward short last line such as "... 60 ct" / "x 3": if the previous line has a
    # comma, move everything after its last comma down when it still fits.
    if len(lines) >= 2 and draw.textlength(lines[-1], font=f) < max_w * 0.3:
        prev = lines[-2].split()
        cut = max((i for i, w in enumerate(prev[:-1]) if w.endswith(",")), default=None)
        if cut is not None:
            moved = f"{' '.join(prev[cut + 1:])} {lines[-1]}"
            if draw.textlength(moved, font=f) <= max_w:
                lines[-2:] = [" ".join(prev[:cut + 1]), moved]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".") + "…"
    return lines


def _pill(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, f, fill, fg=WHITE, pad=14, h=52) -> float:
    w = draw.textlength(text, font=f) + pad * 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 4, fill=fill)
    draw.text((x + pad, y + h / 2), text, font=f, fill=fg, anchor="lm")
    return x + w


def _gauge(draw: ImageDraw.ImageDraw, u: UnitView, x0: int, x1: int, y: int, t: Translator, f) -> None:
    """Colour gauge for a per-unit price (see module docstring)."""
    ref = u.reference or u.unit_price
    pts = [v for v in (u.recent_low, u.limit, ref, u.unit_price) if v]
    lo, hi = min(pts) * 0.95, max(pts) * 1.05
    to_x = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    top, bh = y + 52, 26
    green_end = to_x(u.limit) if u.limit else to_x(ref)
    draw.rectangle([x0, top, green_end, top + bh], fill=(187, 247, 208))
    if u.limit:
        draw.rectangle([green_end, top, to_x(ref), top + bh], fill=(254, 240, 138))
    draw.rectangle([to_x(ref), top, x1, top + bh], fill=(254, 202, 202))
    ticks = []
    if u.recent_low and u.recent_low < (u.limit or ref):
        ticks.append((to_x(u.recent_low), t("gauge.low", price=t.money(t.round(u.recent_low)))))
    if u.limit:
        ticks.append((to_x(u.limit), t("gauge.limit", price=t.money(t.round(u.limit)))))
    ticks.append((to_x(ref), t("gauge.ref", price=t.money(t.round(ref)))))
    prev_right = x0 - 10
    for x, label in sorted(ticks):
        draw.line([x, top - 3, x, top + bh + 3], fill=(82, 82, 91), width=2)
        w = draw.textlength(label, font=f)
        left = min(max(x - w / 2, prev_right + 12, x0), x1 - w)
        draw.text((left, top + bh + 8), label, font=f, fill=GREY)
        prev_right = left + w
    ux = min(max(to_x(u.unit_price), x0 + 10), x1 - 10)
    col = TONE[u.tone]
    draw.polygon([(ux - 12, top - 16), (ux + 12, top - 16), (ux, top + 4)], fill=col)
    label = t("gauge.now", price=t.money(t.round(u.unit_price)))
    w = draw.textlength(label, font=f)
    draw.text((min(max(ux - w / 2, x0), x1 - w), top - 54), label, font=f, fill=col)


def render_card(c: Candidate, d: Decision, t: Translator, width: int = 1100) -> bytes:
    lang = t.lang
    f_badge, f_title = font(26, True, lang), font(40, True, lang)
    f_price, f_pill = font(76, True, lang), font(32, True, lang)
    f_mid, f_small, f_tiny = font(32, False, lang), font(27, False, lang), font(22, False, lang)
    pad, band = 56, 14
    x0, x1 = pad + band, width - pad
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    # ---- layout pass: decide what goes where, then draw once at the final height
    ops: list[tuple] = []
    y = pad
    ops.append(("badge", y)); y += 62
    for line in _wrap(probe, c.title, f_title, x1 - x0, 2):
        ops.append(("title", y, line)); y += 54
    y += 14
    if d.unit:
        ops.append(("unit_price", y)); y += 96
        for line in _wrap(probe, unit_message(d.unit, t), f_mid, x1 - x0, 2):
            ops.append(("unit_msg", y, line)); y += 46
        if d.unit.reference:
            y += 10
            ops.append(("gauge", y)); y += 130
        ops.append(("total", y)); y += 48
    else:
        ops.append(("price", y)); y += 96
        if d.usual:
            ops.append(("usual", y)); y += 50
        if d.record_low:
            ops.append(("record", y + 6)); y += 64
    y += 14
    ops.append(("rule", y)); y += 22
    for text in detail_lines(c, d, t):
        for line in _wrap(probe, text, f_small, x1 - x0, 2):
            ops.append(("detail", y, line)); y += 40
    y += 10
    ops.append(("footer", y)); y += 30 + pad

    img = Image.new("RGB", (width, y), WHITE)
    draw = ImageDraw.Draw(img)
    color = BAND.get(d.kind, BAND["deal"])
    draw.rectangle([0, 0, band, y], fill=color)
    tone = TONE[d.unit.tone] if d.unit else color

    for op in ops:
        kind, oy = op[0], op[1]
        if kind == "badge":
            end = _pill(draw, x0, oy, t(f"band.{d.kind}"), f_badge, color, h=46)
            if d.seller:
                draw.text((end + 16, oy + 23), d.seller, font=f_tiny, fill=GREY, anchor="lm")
        elif kind == "title":
            draw.text((x0, oy), op[2], font=f_title, fill=INK)
        elif kind == "price":
            price = t.money(c.price)
            draw.text((x0, oy), price, font=f_price, fill=INK)
            if d.discount > 0:
                _pill(draw, x0 + draw.textlength(price, font=f_price) + 22, oy + 14,
                      f"-{round(d.discount * 100)}%", f_pill, color, h=58)
        elif kind == "usual":
            text = f"{t('usual')} {t.money(d.usual)}"
            draw.text((x0, oy), text, font=f_mid, fill=GREY)
            w = draw.textlength(text, font=f_mid)
            draw.line([x0, oy + 21, x0 + w, oy + 21], fill=GREY, width=3)
        elif kind == "record":
            _pill(draw, x0, oy, t("detail.record"), f_badge, PURPLE, h=46)
        elif kind == "unit_price":
            text = t("per_unit", price=t.money(t.round(d.unit.unit_price)))
            draw.text((x0, oy), text, font=f_price, fill=INK)
            _pill(draw, x0 + draw.textlength(text, font=f_price) + 22, oy + 14,
                  t(f"tone.{d.unit.tone}"), f_pill, tone, h=58)
        elif kind == "unit_msg":
            draw.text((x0, oy), op[2], font=f_mid, fill=tone)
        elif kind == "gauge":
            _gauge(draw, d.unit, x0, x1, oy, t, f_tiny)
        elif kind == "total":
            draw.text((x0, oy), t("total", price=t.money(c.price), units=d.unit.units), font=f_mid, fill=GREY)
        elif kind == "rule":
            draw.line([x0, oy, x1, oy], fill=LINE, width=2)
        elif kind == "detail":
            draw.text((x0, oy), "· " + op[2], font=f_small, fill=(63, 63, 70))
        elif kind == "footer":
            text = f"deal-radar · {date.today().isoformat()}"
            draw.text((x1 - draw.textlength(text, font=f_tiny), oy), text, font=f_tiny, fill=GREY)

    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()
