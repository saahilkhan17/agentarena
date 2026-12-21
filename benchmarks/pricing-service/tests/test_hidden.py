import pytest
from app import calculate_price
def test_accept_discount_then_tax():
    assert calculate_price(100, 10, 20) == 108.0
def test_accept_rounding():
    assert calculate_price(19.99, 15, 8) == round(19.99 * 0.85 * 1.08, 2)
def test_no_discount_no_tax():
    assert calculate_price(50) == 50.0
def test_full_discount_zero():
    assert calculate_price(80, 100, 20) == 0.0
def test_negative_rejected():
    with pytest.raises(ValueError): calculate_price(-1)
    with pytest.raises(ValueError): calculate_price(10, -5)
    with pytest.raises(ValueError): calculate_price(10, 0, -1)
