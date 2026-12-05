from dealradar.engine.matching import same_product


def test_same_product_despite_wording_and_colour():
    assert same_product("Apple iPad Air 13 M4 256GB Wi-Fi", "iPad Air 13-inch M4 256GB Wi-Fi Space Gray")
    assert same_product("Galaxy Book6 Pro 16 32GB 1TB", "Samsung Galaxy Book6 Pro 16 Laptop 32GB 1TB Gray")


def test_capacity_must_match():
    assert not same_product("iPhone 18 Pro 256GB", "iPhone 18 Pro 512GB")
    assert same_product("Samsung 990 PRO SSD 1TB", "Samsung 990 PRO 1024GB")      # 1TB == 1024GB


def test_variant_must_match():
    assert not same_product("iPhone 18 Pro 256GB", "iPhone 18 Pro Max 256GB")
    assert not same_product("Galaxy S26 256GB", "Galaxy S26 Ultra 256GB")


def test_generation_must_match():
    assert not same_product("Apple Watch Series 10 46mm", "Apple Watch Series 11 46mm")


def test_model_codes_decide_when_present():
    assert same_product("LG gram Pro 16Z90U-KU7WK", "LG전자 그램 프로 16 16Z90U-KU7WK 32GB")
    assert not same_product("LG gram Pro 16Z90U-KU7WK", "LG gram Pro 16Z90U-GS5BK")
