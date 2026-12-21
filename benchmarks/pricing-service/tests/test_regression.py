from app import calculate_price
def test_tax_only():
    assert calculate_price(100, 0, 10) == 110.0
