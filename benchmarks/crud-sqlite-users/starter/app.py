def init_db(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    conn.commit()

def create_user(conn, name, email):
    cur = conn.execute("INSERT INTO users(name,email) VALUES (?,?)", (name, email))
    conn.commit(); return cur.lastrowid

def get_user(conn, user_id):
    row = conn.execute("SELECT id,name,email FROM users WHERE id=?", (user_id,)).fetchone()
    return {"id": row[0], "name": row[1], "email": row[2]} if row else None

def update_user(conn, user_id, name=None, email=None):
    # BUG: does nothing
    return get_user(conn, user_id)

def delete_user(conn, user_id):
    # BUG: does nothing
    return False

def list_users(conn):
    rows = conn.execute("SELECT id,name,email FROM users ORDER BY id").fetchall()
    return [{"id": r[0], "name": r[1], "email": r[2]} for r in rows]
