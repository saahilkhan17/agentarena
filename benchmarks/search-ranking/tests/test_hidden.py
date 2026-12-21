from app import rank_results


def test_accept_title_outranks_body():
    docs = [
        {"id": 1, "title": "General guide", "body": "Deep dive into caching."},
        {"id": 2, "title": "Caching basics", "body": "Overview text."},
    ]
    assert rank_results("caching", docs) == [2, 1]


def test_accept_exact_phrase_bonus_in_body():
    docs = [
        {
            "id": 10,
            "title": "Notes",
            "body": "We limit requests at a steady rate.",
        },
        {
            "id": 20,
            "title": "Notes",
            "body": "Apply a rate limit per API key.",
        },
    ]
    assert rank_results("rate limit", docs) == [20, 10]


def test_accept_exact_phrase_bonus_in_title():
    docs = [
        {"id": 1, "title": "Fast search engine ranking", "body": "Intro."},
        {"id": 2, "title": "Search ranking guide", "body": "Intro."},
    ]
    assert rank_results("search ranking", docs) == [2, 1]


def test_accept_tie_broken_by_ascending_id():
    docs = [
        {"id": 5, "title": "Python tips", "body": "Tricks."},
        {"id": 2, "title": "Python tips", "body": "Tricks."},
        {"id": 9, "title": "Python tips", "body": "Tricks."},
    ]
    assert rank_results("python", docs) == [2, 5, 9]


def test_case_insensitive_matching():
    docs = [
        {"id": 1, "title": "HTTP Security", "body": "TLS setup."},
        {"id": 2, "title": "Notes", "body": "See http details."},
    ]
    assert rank_results("http", docs) == [1, 2]


def test_excludes_zero_score_documents():
    docs = [
        {"id": 1, "title": "Databases", "body": "SQL queries."},
        {"id": 2, "title": "Graphs", "body": "Shortest paths."},
    ]
    assert rank_results("sql", docs) == [1]


def test_empty_documents_and_no_matches():
    assert rank_results("python", []) == []
    docs = [{"id": 1, "title": "Rust", "body": "Systems programming."}]
    assert rank_results("golang", docs) == []
