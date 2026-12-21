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
    user = get_user(conn, user_id)
    if user is None: return None
    new_name = name if name is not None else user["name"]
    new_email = email if email is not None else user["email"]
    conn.execute("UPDATE users SET name=?, email=? WHERE id=?", (new_name, new_email, user_id))
    conn.commit(); return get_user(conn, user_id)

def delete_user(conn, user_id):
    cur = conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit(); return cur.rowcount > 0

def list_users(conn):
    rows = conn.execute("SELECT id,name,email FROM users ORDER BY id").fetchall()
    return [{"id": r[0], "name": r[1], "email": r[2]} for r in rows]
