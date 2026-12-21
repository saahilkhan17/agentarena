def init_db(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT)")
    conn.commit()

def _escape(term):
    return term.replace("!", "!!").replace("%", "!%").replace("_", "!_")

def search_users(conn, term):
    pattern = "%" + _escape(term) + "%"
    rows = conn.execute(
        "SELECT id, name FROM users WHERE name LIKE ? ESCAPE '!' ORDER BY id",
        (pattern,),
    ).fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]
