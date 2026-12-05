"""90-day price chart (PNG) drawn with Pillow - no plotting library needed."""
from __future__ import annotations

import io
import math
from statistics import mean

from PIL import Image, ImageDraw

from ..i18n import Translator
from .fonts import font

INK, GREY, GRID, LINE_COL = (24, 24, 27), (113, 113, 122), (235, 235, 238), (37, 99, 235)
LOW_COL, NOW_COL = (47, 158, 68), (224, 49, 49)


def _nice_step(span: float, ticks: int = 5) -> float:
    raw = span / ticks
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def _short(value: float, t: Translator) -> str:
    """Compact axis label: 2.45M / 620k (or 245만 in Korean)."""
    if t.lang == "ko" and t.symbol == "₩" and value >= 10_000:
        return f"{value / 10_000:,.0f}만"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}".rstrip("0").rstrip(".") + "M"
    if value >= 10_000:
        return f"{value / 1000:,.0f}k"
    return t.money(value)


def render_chart(history: list[tuple[str, int]], current: int, t: Translator,
                 width: int = 1100, height: int = 620) -> bytes:
    """Daily lowest prices + the current price as the last point."""
    lang = t.lang
    f_title, f_axis, f_label = font(30, True, lang), font(21, False, lang), font(23, True, lang)
    points = [(d, p) for d, p in history if p > 0] + [("now", current)]
    prices = [p for _, p in points]
    avg, low, high = mean(p for _, p in history) if history else current, min(prices), max(prices)

    left, right, top, bottom = 110, width - 50, 90, height - 70
    span = max(high - low, avg * 0.05)
    step = _nice_step(span * 1.3)
    y_min = math.floor((low - span * 0.15) / step) * step
    y_max = math.ceil((high + span * 0.15) / step) * step
    to_y = lambda v: bottom - (v - y_min) / (y_max - y_min) * (bottom - top)  # noqa: E731
    to_x = lambda i: left + i / max(1, len(points) - 1) * (right - left)  # noqa: E731

    img = Image.new("RGB", (width, height), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((left, 30), t("chart.title"), font=f_title, fill=INK)

    v = y_min
    while v <= y_max + 1e-6:
        y = to_y(v)
        d.line([left, y, right, y], fill=GRID, width=1)
        d.text((left - 12, y), _short(v, t), font=f_axis, fill=GREY, anchor="rm")
        v += step
    for i in range(0, len(points) - 1, 15):
        d.text((to_x(i), bottom + 16), points[i][0][5:], font=f_axis, fill=GREY, anchor="mt")

    ya = to_y(avg)                                              # dashed average line
    for x in range(left, right, 18):
        d.line([x, ya, min(x + 9, right), ya], fill=GREY, width=2)
    avg_label = t("chart.avg", price=t.money(t.tidy(avg)))
    aw = d.textlength(avg_label, font=f_axis)
    d.rectangle([right - aw - 12, ya - 30, right, ya - 4], fill=(255, 255, 255))
    d.text((right - 6, ya - 6), avg_label, font=f_axis, fill=GREY, anchor="rb")

    xy = [(to_x(i), to_y(p)) for i, (_, p) in enumerate(points)]
    d.line(xy[:-1], fill=LINE_COL, width=4, joint="curve")
    d.line(xy[-2:], fill=NOW_COL, width=4)

    li = min(range(len(points) - 1), key=lambda i: points[i][1]) if len(points) > 1 else 0
    lx, ly = xy[li]
    d.ellipse([lx - 7, ly - 7, lx + 7, ly + 7], fill=LOW_COL)
    d.text((lx, ly + 14), t("chart.low", price=t.money(points[li][1])), font=f_axis, fill=LOW_COL, anchor="mt")

    nx, ny = xy[-1]
    d.ellipse([nx - 9, ny - 9, nx + 9, ny + 9], fill=NOW_COL)
    label = t("chart.now", price=t.money(current))
    d.text((min(nx, right - d.textlength(label, font=f_label) / 2 - 6), ny - 16), label,
           font=f_label, fill=NOW_COL, anchor="mb")

    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()
