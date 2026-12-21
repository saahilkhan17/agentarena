import time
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
