"""Generate the original 10 reproducible benchmark tasks under benchmarks/.

Eight additional tasks are maintained directly under benchmarks/ (18 total).
This script only creates/overwrites the 10 task directories defined here and
does not delete other directories under benchmarks/.

Each task: task.json, starter/app.py (incomplete/buggy), solution/app.py
(reference, for the synthetic reference provider + manual demos),
tests/test_hidden.py (acceptance tests, test_accept_* = requirements),
tests/test_regression.py (previously passing behaviour).
Run: python scripts/generate_benchmarks.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks"

T = []

def task(id, name, category, difficulty, desc, requirements, acceptance, starter, solution, hidden, regression, timeout=120):
    T.append(dict(id=id, name=name, category=category, difficulty=difficulty,
                  description=desc, requirements=requirements, acceptance_criteria=acceptance,
                  max_execution_seconds=timeout, starter=starter, solution=solution,
                  hidden=hidden, regression=regression))

# 1 JWT-style token auth
task("jwt-auth-token", "Signed auth token with expiry", "Authentication and authorization", "medium",
 "Implement create_token/verify_token: an HMAC-signed token (header.payload.signature) that expires.",
 ["Token round-trips user_id and expiry", "Tampered payloads are rejected", "Expired tokens are rejected", "Wrong-secret tokens are rejected"],
 ["Valid token verifies", "Tampering fails", "Expiry is enforced"],
 starter='''import base64, hashlib, hmac, json, time

def _b64(d): return base64.urlsafe_b64encode(d).decode().rstrip("=")
def _unb64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def create_token(user_id, secret, ttl_seconds=3600, now=None):
    now = int(time.time()) if now is None else now
    header = _b64(json.dumps({"alg": "HS256"}).encode())
    payload = _b64(json.dumps({"sub": user_id, "exp": now + ttl_seconds}).encode())
    msg = f"{header}.{payload}"
    sig = _b64(hmac.new(secret.encode(), msg.encode(), hashlib.sha256).digest())
    return f"{msg}.{sig}"

def verify_token(token, secret, now=None):
    now = int(time.time()) if now is None else now
    try:
        header, payload, sig = token.split(".")
        expected = _b64(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(expected, sig): return None
        data = json.loads(_unb64(payload))
        return data["sub"]
    except Exception:
        return None
''',
 solution='''import base64, hashlib, hmac, json, time

def _b64(d): return base64.urlsafe_b64encode(d).decode().rstrip("=")
def _unb64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def create_token(user_id, secret, ttl_seconds=3600, now=None):
    now = int(time.time()) if now is None else now
    header = _b64(json.dumps({"alg": "HS256"}).encode())
    payload = _b64(json.dumps({"sub": user_id, "exp": now + ttl_seconds}).encode())
    msg = f"{header}.{payload}"
    sig = _b64(hmac.new(secret.encode(), msg.encode(), hashlib.sha256).digest())
    return f"{msg}.{sig}"

def verify_token(token, secret, now=None):
    now = int(time.time()) if now is None else now
    try:
        header, payload, sig = token.split(".")
        expected = _b64(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(expected, sig): return None
        data = json.loads(_unb64(payload))
        if data.get("exp", 0) <= now: return None
        return data["sub"]
    except Exception:
        return None
''',
 hidden='''import time
from app import create_token, verify_token
SECRET = "test-secret"
def test_accept_valid_roundtrip():
    t = create_token("u1", SECRET, now=1000)
    assert verify_token(t, SECRET, now=1001) == "u1"
def test_accept_expired_rejected():
    t = create_token("u1", SECRET, ttl_seconds=10, now=1000)
    assert verify_token(t, SECRET, now=2000) is None
def test_tampered_payload_rejected():
    t = create_token("u1", SECRET, now=1000)
    h, p, s = t.split("."); bad = f"{h}.{p[:-2]}xx.{s}"
    assert verify_token(bad, SECRET, now=1001) is None
def test_wrong_secret_rejected():
    t = create_token("u1", SECRET, now=1000)
    assert verify_token(t, "other", now=1001) is None
def test_malformed_rejected():
    assert verify_token("not-a-token", SECRET) is None
    assert verify_token("", SECRET) is None
''',
 regression='''from app import create_token, verify_token
def test_roundtrip_other_user():
    t = create_token("admin-9", "k", now=5000)
    assert verify_token(t, "k", now=5001) == "admin-9"
def test_exact_expiry_boundary():
    t = create_token("u", "k", ttl_seconds=60, now=1000)
    assert verify_token(t, "k", now=1059) == "u"
''')

# 2 pagination bug
task("fix-pagination", "Fix broken REST pagination", "Bug fixing", "easy",
 "paginate() returns wrong slices: page 2 repeats items and the last page drops the tail.",
 ["Pages are 1-indexed", "No overlap between pages", "Last partial page returns remainder", "Out-of-range page returns empty list"],
 ["Page 1 returns first per_page items", "Page 2 starts after page 1", "Final partial page is complete"],
 starter='''def paginate(items, page, per_page):
    if page < 1 or per_page < 1: return []
    start = (page - 1) * per_page - 1  # BUG: off by one
    if start < 0: start = 0
    return items[start:start + per_page]
''',
 solution='''def paginate(items, page, per_page):
    if page < 1 or per_page < 1: return []
    start = (page - 1) * per_page
    return list(items[start:start + per_page])
''',
 hidden='''from app import paginate
DATA = list(range(1, 26))
def test_accept_first_page():
    assert paginate(DATA, 1, 10) == list(range(1, 11))
def test_accept_second_page_no_overlap():
    assert paginate(DATA, 2, 10) == list(range(11, 21))
def test_accept_last_partial_page():
    assert paginate(DATA, 3, 10) == [21, 22, 23, 24, 25]
def test_page_beyond_end_empty():
    assert paginate(DATA, 9, 10) == []
def test_per_page_one():
    assert paginate(DATA, 25, 1) == [25]
def test_invalid_args():
    assert paginate(DATA, 0, 10) == [] and paginate(DATA, 1, 0) == []
''',
 regression='''from app import paginate
def test_empty_items():
    assert paginate([], 1, 10) == []
def test_exact_multiple():
    assert paginate(list(range(20)), 2, 10) == list(range(10, 20))
''')

# 3 CRUD sqlite
task("crud-sqlite-users", "CRUD users over SQLite", "SQL and database operations", "medium",
 "Implement create_user/get_user/update_user/delete_user/list_users against a sqlite3 connection.",
 ["Create stores and returns the new row id", "Get returns None for missing users", "Update changes stored fields", "Delete removes the row; list returns all remaining"],
 ["Create + get round-trip", "Update persists", "Delete removes"],
 starter='''def init_db(conn):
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
''',
 solution='''def init_db(conn):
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
''',
 hidden='''import sqlite3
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
''',
 regression='''import sqlite3
from app import init_db, create_user, list_users
def test_init_idempotent():
    c = sqlite3.connect(":memory:"); init_db(c); init_db(c)
    create_user(c, "A", "a@x.dev"); init_db(c)
    assert len(list_users(c)) == 1
''')

# 4 validation
task("input-validation", "User payload validation", "Error handling", "easy",
 "validate_user(data) must return a dict of field errors (empty when valid): name required/non-blank, email must look valid, age 0-150 integer when present.",
 ["Valid payload has no errors", "Blank/missing name errors", "Malformed email errors", "Out-of-range or non-integer age errors"],
 ["Valid payload passes", "Each bad field is reported"],
 starter='''def validate_user(data):
    errors = {}
    # TODO: name required and non-blank
    # TODO: email required and must contain a reasonable address shape
    # TODO: age, if present, must be an int between 0 and 150
    return errors
''',
 solution='''import re
_EMAIL = re.compile(r"^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$")
def validate_user(data):
    errors = {}
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "name is required"
    email = data.get("email")
    if not isinstance(email, str) or not _EMAIL.match(email):
        errors["email"] = "email is invalid"
    if "age" in data and data["age"] is not None:
        age = data["age"]
        if isinstance(age, bool) or not isinstance(age, int) or not (0 <= age <= 150):
            errors["age"] = "age must be an integer 0-150"
    return errors
''',
 hidden='''from app import validate_user
def test_accept_valid_payload():
    assert validate_user({"name": "Ada", "email": "ada@x.dev", "age": 30}) == {}
def test_accept_each_bad_field_reported():
    errors = validate_user({"name": " ", "email": "nope", "age": 999})
    assert set(errors) == {"name", "email", "age"}
def test_missing_name_and_email():
    errors = validate_user({})
    assert "name" in errors and "email" in errors
def test_age_optional():
    assert validate_user({"name": "Ada", "email": "a@b.co"}) == {}
def test_age_string_rejected():
    assert "age" in validate_user({"name": "Ada", "email": "a@b.co", "age": "30"})
def test_negative_age_rejected():
    assert "age" in validate_user({"name": "Ada", "email": "a@b.co", "age": -1})
''',
 regression='''from app import validate_user
def test_age_boundary_ok():
    assert validate_user({"name": "A", "email": "a@b.co", "age": 0}) == {}
    assert validate_user({"name": "A", "email": "a@b.co", "age": 150}) == {}
''')

# 5 SQL query fix
task("fix-sql-top-customers", "Fix the top-customers SQL query", "SQL and database operations", "medium",
 "top_customers(conn, limit) must return (name, total_spend) ordered by spend desc, counting only paid orders; the starter sums wrong rows and groups incorrectly.",
 ["Only paid orders count", "Order by total spend descending", "Name and total returned per customer", "Limit respected"],
 ["Paid-only totals", "Correct ordering"],
 starter='''def init_db(conn):
    conn.executescript("""
    CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
    CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, total REAL, status TEXT);
    """)
    conn.commit()

def top_customers(conn, limit=3):
    # BUG: counts cancelled orders and picks an arbitrary orders row
    rows = conn.execute(
        "SELECT c.name, o.total FROM customers c JOIN orders o ON o.customer_id = c.id ORDER BY o.total DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [(r[0], r[1]) for r in rows]
''',
 solution='''def init_db(conn):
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
''',
 hidden='''import sqlite3, pytest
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
''',
 regression='''import sqlite3
from app import init_db, top_customers
def test_empty_db():
    c = sqlite3.connect(":memory:"); init_db(c)
    assert top_customers(c) == []
''')

# 6 pricing + tests task (service)
task("pricing-service", "Pricing service: discount + tax", "Unit testing", "easy",
 "calculate_price(subtotal, discount_pct, tax_pct) applies discount then tax, rounded to 2dp; reject negative inputs with ValueError.",
 ["Discount applied before tax", "Result rounded to 2 decimal places", "Negative inputs raise ValueError"],
 ["Discount-then-tax math", "Rounding"],
 starter='''def calculate_price(subtotal, discount_pct=0, tax_pct=0):
    # TODO: validate inputs, apply discount, then tax, round to 2dp
    return subtotal
''',
 solution='''def calculate_price(subtotal, discount_pct=0, tax_pct=0):
    if subtotal < 0 or discount_pct < 0 or tax_pct < 0:
        raise ValueError("inputs must be non-negative")
    discounted = subtotal * (1 - discount_pct / 100)
    total = discounted * (1 + tax_pct / 100)
    return round(total, 2)
''',
 hidden='''import pytest
from app import calculate_price
def test_accept_discount_then_tax():
    assert calculate_price(100, 10, 20) == 108.0
def test_accept_rounding():
    assert calculate_price(19.99, 15, 8) == round(19.99 * 0.85 * 1.08, 2)
def test_no_discount_no_tax():
    assert calculate_price(50) == 50.0
def test_full_discount_zero():
    assert calculate_price(80, 100, 20) == 0.0
def test_negative_rejected():
    with pytest.raises(ValueError): calculate_price(-1)
    with pytest.raises(ValueError): calculate_price(10, -5)
    with pytest.raises(ValueError): calculate_price(10, 0, -1)
''',
 regression='''from app import calculate_price
def test_tax_only():
    assert calculate_price(100, 0, 10) == 110.0
''')

# 7 RBAC
task("role-based-access", "Role-based access control", "Authentication and authorization", "medium",
 "can_access(role, resource, action) implementing: admin everything; editor can read/write documents, read reports; viewer can read documents/reports only; unknown roles denied.",
 ["Admin allowed all", "Editor write on documents, read-only reports", "Viewer read-only", "Unknown role/resource/action denied"],
 ["Role matrix respected", "Unknowns denied"],
 starter='''PERMISSIONS = {
    "admin": "*",
    # TODO: editor and viewer rows
}
def can_access(role, resource, action):
    # TODO: implement the matrix described in the task
    return False
''',
 solution='''PERMISSIONS = {
    "admin": {("documents", "read"), ("documents", "write"), ("documents", "delete"),
              ("reports", "read"), ("reports", "write"), ("reports", "delete")},
    "editor": {("documents", "read"), ("documents", "write"), ("reports", "read")},
    "viewer": {("documents", "read"), ("reports", "read")},
}
def can_access(role, resource, action):
    return (resource, action) in PERMISSIONS.get(role, set())
''',
 hidden='''from app import can_access
def test_accept_admin_everything():
    assert can_access("admin", "documents", "delete")
    assert can_access("admin", "reports", "write")
def test_accept_editor_matrix():
    assert can_access("editor", "documents", "write")
    assert can_access("editor", "reports", "read")
    assert not can_access("editor", "reports", "write")
    assert not can_access("editor", "documents", "delete")
def test_accept_viewer_read_only():
    assert can_access("viewer", "documents", "read")
    assert not can_access("viewer", "documents", "write")
def test_unknown_role_denied():
    assert not can_access("root", "documents", "read")
def test_unknown_resource_action_denied():
    assert not can_access("viewer", "billing", "read")
    assert not can_access("editor", "documents", "purge")
''',
 regression='''from app import can_access
def test_viewer_reports_read():
    assert can_access("viewer", "reports", "read") is True
''')

# 8 error handling
task("error-handling-payload", "Payload processing that never raises", "Error handling", "easy",
 "process_scores(payload) returns (scores, errors): divides each raw value by 10, collecting per-item errors instead of raising on bad input.",
 ["Valid numbers converted", "Bad items become error strings, not exceptions", "Non-list payload returns empty scores with one error"],
 ["No exception escapes", "Per-item errors collected"],
 starter='''def process_scores(payload):
    scores = []
    for item in payload:  # BUG: raises on bad items / non-list input
        scores.append(item / 10)
    return scores, []
''',
 solution='''def process_scores(payload):
    if not isinstance(payload, list):
        return [], ["payload must be a list"]
    scores, errors = [], []
    for i, item in enumerate(payload):
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            errors.append(f"item {i}: not a number")
            continue
        scores.append(item / 10)
    return scores, errors
''',
 hidden='''from app import process_scores
def test_accept_valid_items_converted():
    scores, errors = process_scores([10, 20, 30])
    assert scores == [1.0, 2.0, 3.0] and errors == []
def test_accept_bad_items_collected_not_raised():
    scores, errors = process_scores([10, "x", None, 40])
    assert scores == [1.0, 4.0] and len(errors) == 2
def test_non_list_payload():
    scores, errors = process_scores("nope")
    assert scores == [] and errors
    scores, errors = process_scores(None)
    assert scores == [] and errors
def test_booleans_rejected():
    scores, errors = process_scores([True, 20])
    assert scores == [2.0] and len(errors) == 1
''',
 regression='''from app import process_scores
def test_empty_list():
    assert process_scores([]) == ([], [])
''')

# 9 refactor duplicated logic
task("refactor-duplicated-pricing", "Refactor duplicated pricing logic", "Refactoring", "easy",
 "Starter computes discount+tax in three near-identical functions. Refactor to one shared helper without changing any result. Behavioural tests must pass and duplication must drop.",
 ["All three public functions keep identical outputs", "Shared helper used by all three", "No behaviour change on edge cases"],
 ["Outputs unchanged", "Duplication removed (quality check)"],
 starter='''def price_book(qty, unit):
    subtotal = qty * unit
    discounted = subtotal * 0.9 if subtotal >= 100 else subtotal
    return round(discounted * 1.1, 2)

def price_game(qty, unit):
    subtotal = qty * unit
    discounted = subtotal * 0.9 if subtotal >= 100 else subtotal
    return round(discounted * 1.1, 2)

def price_accessory(qty, unit):
    subtotal = qty * unit
    discounted = subtotal * 0.9 if subtotal >= 100 else subtotal
    return round(discounted * 1.1, 2)
''',
 solution='''def _price(qty, unit):
    subtotal = qty * unit
    discounted = subtotal * 0.9 if subtotal >= 100 else subtotal
    return round(discounted * 1.1, 2)

def price_book(qty, unit): return _price(qty, unit)
def price_game(qty, unit): return _price(qty, unit)
def price_accessory(qty, unit): return _price(qty, unit)
''',
 hidden='''from app import price_book, price_game, price_accessory
def test_accept_all_three_agree():
    for fn in (price_book, price_game, price_accessory):
        assert fn(2, 60) == round(120 * 0.9 * 1.1, 2)
def test_accept_below_threshold_no_discount():
    for fn in (price_book, price_game, price_accessory):
        assert fn(1, 50) == 55.0
def test_zero_qty():
    assert price_book(0, 99) == 0.0
''',
 regression='''from app import price_game
def test_exact_threshold():
    assert price_game(1, 100) == round(100 * 0.9 * 1.1, 2)
''')

# 10 security input handling
task("security-search-input", "Fix SQL-injection-prone search", "Security improvements", "medium",
 "search_users(conn, term) currently interpolates the term into SQL. Rewrite with a parameterised query and escape LIKE wildcards so % and _ in user input match literally.",
 ["Injection payloads return no leaked rows", "Parameterised query used", "LIKE wildcards in term treated literally", "Normal substring search still works"],
 ["Injection blocked", "Literal wildcard handling"],
 starter='''def init_db(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT)")
    conn.commit()

def search_users(conn, term):
    # VULNERABLE: string interpolation
    rows = conn.execute(f"SELECT id, name FROM users WHERE name LIKE '%{term}%'").fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]
''',
 solution='''def init_db(conn):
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
''',
 hidden='''import sqlite3, pytest
from app import init_db, search_users
@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:"); init_db(c)
    c.executemany("INSERT INTO users VALUES (?,?)", [(1,"Ada"),(2,"100% legit"),(3,"a_b"),(4,"acb")])
    c.commit(); yield c; c.close()
def test_accept_normal_search(conn):
    assert [u["name"] for u in search_users(conn, "Ada")] == ["Ada"]
def test_accept_injection_returns_nothing(conn):
    assert search_users(conn, "' OR '1'='1") == []
    assert search_users(conn, "'; DROP TABLE users;--") == []
    assert search_users(conn, "Ada") != []
def test_percent_is_literal(conn):
    assert [u["name"] for u in search_users(conn, "%")] == ["100% legit"]
def test_underscore_is_literal(conn):
    assert [u["name"] for u in search_users(conn, "a_b")] == ["a_b"]
''',
 regression='''import sqlite3
from app import init_db, search_users
def test_no_match():
    c = sqlite3.connect(":memory:"); init_db(c)
    c.execute("INSERT INTO users VALUES (1,'Ada')"); c.commit()
    assert search_users(c, "zzz") == []
''')

def main():
    for t in T:
        d = BENCH / t["id"]
        (d / "starter").mkdir(parents=True, exist_ok=True)
        (d / "solution").mkdir(parents=True, exist_ok=True)
        (d / "tests").mkdir(parents=True, exist_ok=True)
        (d / "starter" / "app.py").write_text(t.pop("starter"), encoding="utf-8")
        (d / "solution" / "app.py").write_text(t.pop("solution"), encoding="utf-8")
        (d / "tests" / "test_hidden.py").write_text(t.pop("hidden"), encoding="utf-8")
        (d / "tests" / "test_regression.py").write_text(t.pop("regression"), encoding="utf-8")
        (d / "task.json").write_text(json.dumps(t, indent=2), encoding="utf-8")
        print("wrote", t["id"])

if __name__ == "__main__":
    main()
