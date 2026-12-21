from app import paginate
def test_empty_items():
    assert paginate([], 1, 10) == []
def test_exact_multiple():
    assert paginate(list(range(20)), 2, 10) == list(range(10, 20))
