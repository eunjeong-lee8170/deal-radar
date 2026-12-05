from dealradar.config import EXAMPLE_CONFIG, load_settings
from dealradar.i18n import Translator
from dealradar.models import Candidate, Offer
from dealradar.notify.local import LocalNotifier
from dealradar.pipeline import evaluate
from dealradar.sources.demo import DemoSource

SETTINGS = load_settings(EXAMPLE_CONFIG)
T = Translator("en", "KRW")


def decisions():
    return {c.key: (c, evaluate(c, SETTINGS, T)) for c in DemoSource().fetch()}


def test_demo_alerts_only_the_real_deals():
    alerts = sorted(k for k, (_, d) in decisions().items() if d.alert)
    assert alerts == ["demo:cpu-1", "demo:diapers-1", "demo:laptop-1"]


def test_demo_rejection_reasons():
    d = {k: dec for k, (_, dec) in decisions().items()}
    assert "suspicious seller" in d["demo:laptop-2"].reason
    assert "is gone" in d["demo:headphones-1"].reason
    assert "cheaper elsewhere" in d["demo:tablet-1"].reason
    assert "above the usual" in d["demo:diapers-2"].reason
    assert "refurbished" in d["demo:tablet-2"].reason
    assert "needs 50%" in d["demo:vacuum-1"].reason


def test_cross_check_ignores_the_candidate_itself():
    c = Candidate(key="x:1", source="x", title="AMD Ryzen 7 9800X3D", price=489_000,
                  history=[(f"2026-01-{i:02d}", 629_000) for i in range(1, 31)],
                  elsewhere=[Offer("Self", 489_000, "AMD Ryzen 7 9800X3D", offer_id="x:1")])
    d = evaluate(c, SETTINGS, T)
    assert d.other_min is None


def test_resale_uses_adapter_market_price_or_estimate():
    base = dict(source="x", title="AMD Ryzen 7 9800X3D", price=489_000, category="pc_parts",
                history=[(f"2026-01-{i:02d}", 629_000) for i in range(1, 31)])
    with_market = evaluate(Candidate(key="x:2", market_price=600_000, **base), SETTINGS, T)
    assert with_market.alert and with_market.resale.profit == 69_500
    estimated = evaluate(Candidate(key="x:3", **base), SETTINGS, T)     # 629,000 x 0.85 -> loss
    assert not estimated.alert and "estimated profit" in estimated.reason


def test_watchlist_price_is_used_without_history():
    c = Candidate(key="rss:1", source="rss", title="Samsung Galaxy Book6 Pro 16 32GB 1TB", price=1_850_000,
                  category="laptop", market_price=2_250_000)
    d = evaluate(c, SETTINGS, T)
    assert d.usual == 2_450_000 and d.alert


def test_local_notifier_writes_card_and_chart(tmp_path):
    notifier = LocalNotifier(tmp_path, T)
    for c, d in decisions().values():
        if d.alert:
            assert notifier.send_deal(c, d)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert "card_laptop-1.png" in names and "chart_laptop-1.png" in names and "card_diapers-1.png" in names
    assert all((tmp_path / n).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for n in names)


def test_korean_output():
    t = Translator("ko", "KRW")
    d = evaluate(DemoSource().fetch()[0], SETTINGS, t)
    assert d.alert and "노트북" in d.reason
