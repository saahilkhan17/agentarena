import sqlite3
from app import init_db, create_user, list_users
def test_init_idempotent():
    c = sqlite3.connect(":memory:"); init_db(c); init_db(c)
    create_user(c, "A", "a@x.dev"); init_db(c)
    assert len(list_users(c)) == 1
