import sqlite3, pytest
from app import init_db, search_users
@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:"); init_db(c)
    c.executemany("INSERT INTO users VALUES (?,?)", [(1,"Ada"),(2,"100% legit"),(3,"a_b"),(4,"acb")])
    c.commit(); yield c; c.close()
def test_accept_normal_search(conn):
    assert [u["name"] for u in search_users(conn, "Ada")] == ["Ada"]
def test_accept_injection_returns_nothing(conn):
    assert search_users(conn, "' OR '1'='1") == []
    assert search_users(conn, "'; DROP TABLE users;--") == []
    assert search_users(conn, "Ada") != []
def test_percent_is_literal(conn):
    assert [u["name"] for u in search_users(conn, "%")] == ["100% legit"]
def test_underscore_is_literal(conn):
    assert [u["name"] for u in search_users(conn, "a_b")] == ["a_b"]
