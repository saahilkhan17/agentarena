import sqlite3
import pytest
from app import init_db, create_user, get_user, update_user, delete_user, list_users
@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:"); init_db(c); yield c; c.close()
def test_accept_create_get(conn):
    uid = create_user(conn, "Ada", "ada@x.dev")
    assert get_user(conn, uid) == {"id": uid, "name": "Ada", "email": "ada@x.dev"}
def test_accept_update_persists(conn):
    uid = create_user(conn, "Ada", "a@x.dev")
    updated = update_user(conn, uid, email="new@x.dev")
    assert updated["email"] == "new@x.dev" and get_user(conn, uid)["email"] == "new@x.dev"
def test_accept_delete_removes(conn):
    uid = create_user(conn, "Ada", "a@x.dev")
    assert delete_user(conn, uid) is True
    assert get_user(conn, uid) is None
def test_get_missing(conn):
    assert get_user(conn, 999) is None
def test_list(conn):
    create_user(conn, "A", "a@x.dev"); create_user(conn, "B", "b@x.dev")
    assert [u["name"] for u in list_users(conn)] == ["A", "B"]
def test_update_missing_returns_none(conn):
    assert update_user(conn, 42, name="X") is None
