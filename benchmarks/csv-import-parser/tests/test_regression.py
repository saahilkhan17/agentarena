from app import parse_csv


def test_simple_rows():
    text = "name,score\nAlice,10\nBob,20\n"
    assert parse_csv(text) == [
        {"name": "Alice", "score": "10"},
        {"name": "Bob", "score": "20"},
    ]


def test_empty_and_header_only():
    assert parse_csv("") == []
    assert parse_csv("name,score\n") == []
