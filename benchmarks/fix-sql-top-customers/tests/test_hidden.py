import sqlite3, pytest
from app import init_db, top_customers
@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:"); init_db(c)
    c.executemany("INSERT INTO customers VALUES (?,?)", [(1,"Ada"),(2,"Ben"),(3,"Cid")])
    c.executemany("INSERT INTO orders VALUES (?,?,?,?)", [
        (1,1,40,"paid"),(2,1,60,"paid"),(3,1,500,"cancelled"),
        (4,2,80,"paid"),(5,3,10,"paid")])
    c.commit(); yield c; c.close()
def test_accept_paid_only_totals(conn):
    result = dict(top_customers(conn, 3))
    assert result["Ada"] == 100 and result["Ben"] == 80
def test_accept_ordering(conn):
    names = [n for n,_ in top_customers(conn, 3)]
    assert names == ["Ada", "Ben", "Cid"]
def test_limit(conn):
    assert len(top_customers(conn, 1)) == 1
def test_cancelled_only_customer_excluded():
    c = sqlite3.connect(":memory:"); init_db(c)
    c.execute("INSERT INTO customers VALUES (1,'Dee')")
    c.execute("INSERT INTO orders VALUES (1,1,99,'cancelled')"); c.commit()
    assert top_customers(c, 3) == []
