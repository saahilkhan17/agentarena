import pytest

from app import parse_csv


def test_accept_quoted_commas():
    text = 'name,address,city\n"Doe, Jane","123 Main St, Apt 4",Boston\n'
    assert parse_csv(text) == [
        {
            "name": "Doe, Jane",
            "address": "123 Main St, Apt 4",
            "city": "Boston",
        }
    ]


def test_accept_escaped_quotes():
    text = 'title,quote\nBook,"She said ""hello"" today"\n'
    assert parse_csv(text) == [
        {"title": "Book", "quote": 'She said "hello" today'}
    ]


def test_accept_duplicate_headers_raise():
    text = "id,name,id\n1,Alice,2\n"
    with pytest.raises(ValueError):
        parse_csv(text)


def test_strips_whitespace():
    text = "  name , role  \n  Alice ,  admin \n"
    assert parse_csv(text) == [{"name": "Alice", "role": "admin"}]


def test_skips_blank_rows():
    text = "\n\nname,age\n\nAlice,30\n   ,   \nBob,25\n\n"
    assert parse_csv(text) == [
        {"name": "Alice", "age": "30"},
        {"name": "Bob", "age": "25"},
    ]


def test_missing_trailing_and_extra_fields():
    text = "a,b,c\n1\n1,2,3,4,5\n"
    assert parse_csv(text) == [
        {"a": "1", "b": "", "c": ""},
        {"a": "1", "b": "2", "c": "3"},
    ]


def test_whitespace_only_input():
    assert parse_csv("   \n\t\n  ") == []
