import sqlite3
from app import init_db, top_customers
def test_empty_db():
    c = sqlite3.connect(":memory:"); init_db(c)
    assert top_customers(c) == []
