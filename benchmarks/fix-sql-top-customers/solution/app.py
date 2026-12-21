def init_db(conn):
    conn.executescript("""
    CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
    CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, total REAL, status TEXT);
    """)
    conn.commit()

def top_customers(conn, limit=3):
    rows = conn.execute(
        """SELECT c.name, SUM(o.total) AS spend
           FROM customers c JOIN orders o ON o.customer_id = c.id
           WHERE o.status = 'paid'
           GROUP BY c.id, c.name
           ORDER BY spend DESC
           LIMIT ?""",
        (limit,),
    ).fetchall()
    return [(r[0], r[1]) for r in rows]
