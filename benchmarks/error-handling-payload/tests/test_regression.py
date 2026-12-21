from app import process_scores
def test_empty_list():
    assert process_scores([]) == ([], [])
