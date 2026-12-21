from app import price_book, price_game, price_accessory
def test_accept_all_three_agree():
    for fn in (price_book, price_game, price_accessory):
        assert fn(2, 60) == round(120 * 0.9 * 1.1, 2)
def test_accept_below_threshold_no_discount():
    for fn in (price_book, price_game, price_accessory):
        assert fn(1, 50) == 55.0
def test_zero_qty():
    assert price_book(0, 99) == 0.0
