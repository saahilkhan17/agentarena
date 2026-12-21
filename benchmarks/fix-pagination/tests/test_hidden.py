from app import paginate
DATA = list(range(1, 26))
def test_accept_first_page():
    assert paginate(DATA, 1, 10) == list(range(1, 11))
def test_accept_second_page_no_overlap():
    assert paginate(DATA, 2, 10) == list(range(11, 21))
def test_accept_last_partial_page():
    assert paginate(DATA, 3, 10) == [21, 22, 23, 24, 25]
def test_page_beyond_end_empty():
    assert paginate(DATA, 9, 10) == []
def test_per_page_one():
    assert paginate(DATA, 25, 1) == [25]
def test_invalid_args():
    assert paginate(DATA, 0, 10) == [] and paginate(DATA, 1, 0) == []
