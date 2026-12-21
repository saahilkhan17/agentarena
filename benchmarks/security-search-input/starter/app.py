def init_db(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT)")
    conn.commit()

def search_users(conn, term):
    # VULNERABLE: string interpolation
    rows = conn.execute(f"SELECT id, name FROM users WHERE name LIKE '%{term}%'").fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]
