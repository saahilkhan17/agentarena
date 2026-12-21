from app import process_scores
def test_accept_valid_items_converted():
    scores, errors = process_scores([10, 20, 30])
    assert scores == [1.0, 2.0, 3.0] and errors == []
def test_accept_bad_items_collected_not_raised():
    scores, errors = process_scores([10, "x", None, 40])
    assert scores == [1.0, 4.0] and len(errors) == 2
def test_non_list_payload():
    scores, errors = process_scores("nope")
    assert scores == [] and errors
    scores, errors = process_scores(None)
    assert scores == [] and errors
def test_booleans_rejected():
    scores, errors = process_scores([True, 20])
    assert scores == [2.0] and len(errors) == 1
