from dealradar.config import SuspectConfig
from dealradar.engine.suspect import split_offers
from dealradar.models import Offer

CFG = SuspectConfig(seller_groups={"Gmarket": "ESM", "Auction": "ESM"}, trusted_sellers=["official", "Hi-Mart"])


def offer(seller: str, price: int, title: str = "", official: bool = False) -> Offer:
    return Offer(seller=seller, price=price, title=title, official=official)


def test_lone_half_price_listing_is_bait():
    clean, sus = split_offers([offer("Gmarket", 856_720), offer("Gmarket", 1_298_620), offer("11st", 2_104_450),
                               offer("11st", 2_106_460), offer("Lotte ON", 2_149_000), offer("SSG", 2_150_370)], CFG)
    assert [s.offer.price for s in sus] == [856_720, 1_298_620]
    assert clean[0].price == 2_104_450


def test_same_marketplace_group_does_not_vouch_for_itself():
    clean, sus = split_offers([offer("Gmarket", 1_632_000), offer("Auction", 1_632_000), offer("11st", 2_410_000),
                               offer("Lotte ON", 2_430_000), offer("SSG", 2_449_000)], CFG)
    assert len(sus) == 2 and clean[0].price == 2_410_000


def test_real_discount_matched_by_an_official_store_is_kept():
    clean, sus = split_offers([offer("Gmarket", 4_398_990), offer("Auction", 4_398_990, official=True),
                               offer("Partner store", 4_399_000), offer("11st", 6_794_700),
                               offer("11st", 7_790_000)], CFG)
    assert not sus and clean[0].price == 4_398_990


def test_trusted_retailer_is_never_flagged():
    clean, sus = split_offers([offer("Hi-Mart", 1_623_600), offer("Gmarket", 2_583_900),
                               offer("Auction", 2_590_000), offer("11st", 2_600_000)], CFG)
    assert not sus and clean[0].seller == "Hi-Mart"


def test_phrases_flag_a_listing_anywhere_in_the_list():
    clean, sus = split_offers([offer("Coupang", 960_000), offer("11st", 950_000, "TV 65 inch - call to order"),
                               offer("SSG", 980_000)], CFG)
    assert sus[0].code == "words" and clean[0].price == 960_000


def test_small_gaps_are_normal():
    clean, sus = split_offers([offer("11st", 900_000), offer("Gmarket", 950_000), offer("Coupang", 960_000)], CFG)
    assert not sus
