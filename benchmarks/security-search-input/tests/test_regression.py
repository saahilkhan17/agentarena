import sqlite3
from app import init_db, search_users
def test_no_match():
    c = sqlite3.connect(":memory:"); init_db(c)
    c.execute("INSERT INTO users VALUES (1,'Ada')"); c.commit()
    assert search_users(c, "zzz") == []
