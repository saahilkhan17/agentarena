from app import rank_results


def test_empty_query_returns_empty():
    docs = [{"id": 1, "title": "Hello", "body": "World"}]
    assert rank_results("", docs) == []
    assert rank_results("   ", docs) == []


def test_single_body_match():
    docs = [
        {"id": 1, "title": "Alpha", "body": "Learning python today"},
        {"id": 2, "title": "Beta", "body": "Cooking pasta"},
    ]
    assert rank_results("python", docs) == [1]
