from dealradar.config import HttpConfig, RssSourceConfig
from dealradar.http import PoliteClient
from dealradar.sources.rss import RssSource, parse_price

FEED = """<?xml version="1.0"?>
<rss><channel>
  <item><title>[11st] Samsung Galaxy Book6 Pro 16 32GB 1TB (₩1,850,000 / free shipping)</title>
        <link>https://example.com/deals/1</link><guid>1</guid></item>
  <item><title>[Coupang] Wireless mouse (19,900원)</title><link>https://example.com/deals/2</link></item>
  <item><title>[SSG] Robot vacuum (₩399,000) - sold out</title><link>https://example.com/deals/3</link></item>
  <item><title>Weekly deal roundup</title><link>https://example.com/deals/4</link></item>
</channel></rss>"""


def source() -> RssSource:
    cfg = RssSourceConfig(name="test", url="https://example.com/deals/rss.xml", category_hints={"book6": "laptop"})
    return RssSource(cfg, PoliteClient(HttpConfig()))


def test_parse_price():
    assert parse_price("Mouse (₩19,900)") == 19_900
    assert parse_price("마우스 19,900원") == 19_900
    assert parse_price("Keyboard ($59.99)") == 60
    assert parse_price("no price here") is None


def test_parse_feed_skips_sold_out_and_priceless_items():
    items = source().parse(FEED)
    assert [c.price for c in items] == [1_850_000, 19_900]
    assert items[0].title.startswith("Samsung Galaxy Book6") and items[0].category == "laptop"
    assert items[0].extra["store"] == "11st" and items[0].key.startswith("rss:test:")


def test_invalid_xml_returns_nothing():
    assert source().parse("<not rss") == []
