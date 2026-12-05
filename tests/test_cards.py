from PIL import Image, ImageDraw

from dealradar.i18n import Translator
from dealradar.models import Candidate, UnitView
from dealradar.notify.cards import _wrap, render_card
from dealradar.notify.charts import render_chart
from dealradar.notify.local import LocalNotifier
from dealradar.pipeline import unit_message
from dealradar.models import Decision


def _draw() -> ImageDraw.ImageDraw:
    return ImageDraw.Draw(Image.new("RGB", (10, 10)))


def _font():
    from dealradar.notify.fonts import font
    return font(40, True, "en")


def test_wrap_keeps_pack_size_together_after_comma():
    # The width is measured with whatever font this machine has, so the test does not
    # depend on font metrics (CI runners and Windows/macOS have different fonts).
    d, f = _draw(), _font()
    title = "Huggies Little Movers Diapers Size 4, 60 ct x 3"
    max_w = int(d.textlength("Huggies Little Movers Diapers Size 4, 60", font=f)) + 1
    lines = _wrap(d, title, f, max_w)
    assert lines == ["Huggies Little Movers Diapers Size 4,", "60 ct x 3"]


def test_wrap_without_comma_is_plain_greedy():
    d, f = _draw(), _font()
    title = "Samsung Galaxy Book6 Pro 16 Laptop 32GB 1TB"
    max_w = int(d.textlength("Samsung Galaxy Book6 Pro 16 Laptop", font=f)) + 1
    lines = _wrap(d, title, f, max_w)
    assert lines == ["Samsung Galaxy Book6 Pro 16 Laptop", "32GB 1TB"]


def test_usd_keeps_cents_and_krw_stays_whole():
    usd, krw = Translator("en", "USD"), Translator("en", "KRW")
    view = UnitView(units=60, unit_price=19.9 / 60, reference=0.40, limit=0.37, recent_low=0.35,
                    tone="great", pct=17)
    msg = unit_message(view, usd)
    assert msg.startswith("$0.07 (17%) below the usual $0.40 per unit") and "$0.00" not in msg
    assert usd.tidy(59.6) == 59.6 and usd.money(usd.tidy(59.6)) == "$59.60"
    assert krw.money(krw.tidy(2_397_867)) == "₩2,397,900"
    assert krw.money(krw.round(331.7)) == "₩332"


def test_usd_card_and_chart_render():
    t = Translator("en", "USD")
    history = [(f"2026-11-{d:02d}", 60 + d % 3) for d in range(1, 29)]
    c = Candidate(key="demo:x", source="demo", title="Wipes, 60 ct", price=20, url="https://example.com")
    view = UnitView(units=60, unit_price=20 / 60, reference=0.40, limit=0.37, recent_low=0.35,
                    tone="great", pct=17)
    d = Decision(alert=True, kind="unit_deal", reason="test", unit=view)
    assert render_card(c, d, t)[:8] == b"\x89PNG\r\n\x1a\n"
    assert render_chart(history, 55, t)[:8] == b"\x89PNG\r\n\x1a\n"


def test_local_file_name_never_empty(tmp_path):
    n = LocalNotifier(tmp_path, Translator())
    c = Candidate(key="store:기저귀", source="store", title="Diapers", price=10_000, url="https://example.com")
    n.send_deal(c, Decision(alert=True, kind="deal", reason="test"))
    assert (tmp_path / "card_item.png").is_file()
