import pytest

from dealradar.engine.unit_price import assess, is_alert_tone, parse_units


@pytest.mark.parametrize("title, units", [
    ("Huggies Little Movers Diapers Size 4, 60 ct x 3", 180),
    ("Pampers Baby-Dry Diapers Size 4, 26 ct", 26),
    ("Laundry pods 3 packs of 42", 126),
    ("Wipes 80 sheets x 10 packs", 800),
    ("하기스 네이처메이드 밴드형 3단계 48매x3팩", 144),
    ("하기스 맥스드라이 4단계 60매 2팩", 120),
    ("기저귀 144매", 144),
])
def test_parse_units(title, units):
    assert parse_units(title) == units


def test_parse_units_unknown():
    assert parse_units("Samsung Galaxy Book6 Pro 16") is None


def test_bundle_total_cannot_hide_a_higher_unit_price():
    # "31% off" on the bundle, but each unit costs more than usual
    view = assess(10_900, 26, reference=395, min_discount=0.07)
    assert view.tone == "bad" and not is_alert_tone(view)


@pytest.mark.parametrize("price, tone", [
    (59_700, "great"),   # 332 / unit, below the recent low 340
    (64_800, "good"),    # 360 / unit, below the alert limit 367
    (69_300, "soso"),    # 385 / unit, cheaper but above the limit
    (71_000, "usual"),   # 394 / unit
    (75_600, "bad"),     # 420 / unit
])
def test_tones(price, tone):
    assert assess(price, 180, reference=395, min_discount=0.07, recent_low=340).tone == tone


def test_no_reference():
    view = assess(10_000, 50, reference=None, min_discount=0.07)
    assert view.tone == "unknown" and view.pct is None
