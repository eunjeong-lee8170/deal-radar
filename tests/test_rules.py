from dealradar.config import RulesConfig
from dealradar.engine.rules import baseline, detect_rule, excluded_word, judge

CFG = RulesConfig()


def test_detect_rule():
    assert detect_rule("Samsung Galaxy Book6 Pro 16 Laptop", CFG) == "laptop"
    assert detect_rule("Apple iPad Air 13 M4", CFG) == "premium"
    assert detect_rule("AMD Ryzen 7 9800X3D", CFG) == "pc_parts"
    assert detect_rule("Dyson V15 Detect", CFG) == "general"


def test_exclusion_words_are_case_and_space_insensitive():
    assert excluded_word("[Refurbished] Galaxy Tab S11", CFG.exclude_words) == "refurbished"
    assert excluded_word("갤럭시탭 S10 단순 개봉", CFG.exclude_words) == "단순개봉"
    assert excluded_word("Galaxy Tab S11 256GB", CFG.exclude_words) is None


def test_baseline_needs_a_week_of_data():
    assert baseline([("2026-01-01", 100_000)] * 6) == (None, None)
    usual, low = baseline([(f"2026-01-{i:02d}", 100_000 + i * 1000) for i in range(1, 11)])
    assert usual == 105_500 and low == 101_000


def test_premium_threshold():
    assert judge("Apple iPad Air 13", 899_000, 1_249_000, 1_200_000, CFG).passed        # 28%
    assert not judge("Apple AirPods Pro 3", 329_000, 399_000, 380_000, CFG).passed     # 18%


def test_laptop_record_low_lowers_the_bar():
    # 17% off is below the 20% laptop threshold, but it is also a new 90-day low
    r = judge("LG gram 16 laptop", 1_660_000, 2_000_000, 1_700_000, CFG)
    assert r.passed and r.record_low
    assert not judge("LG gram 16 laptop", 1_720_000, 2_000_000, 1_700_000, CFG).passed


def test_general_needs_half_price_and_a_minimum_usual_price():
    assert not judge("Dyson V15 Detect", 849_000, 899_000, 860_000, CFG).passed
    assert judge("Dyson V15 Detect", 440_000, 899_000, 860_000, CFG).passed
    assert not judge("Phone cable", 4_000, 30_000, 9_000, CFG).passed      # usual below 50,000


def test_no_usual_price():
    assert not judge("Anything", 10_000, None, None, CFG).passed
