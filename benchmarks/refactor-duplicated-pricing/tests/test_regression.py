from app import price_game
def test_exact_threshold():
    assert price_game(1, 100) == round(100 * 0.9 * 1.1, 2)
