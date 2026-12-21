from app import create_token, verify_token
def test_roundtrip_other_user():
    t = create_token("admin-9", "k", now=5000)
    assert verify_token(t, "k", now=5001) == "admin-9"
def test_exact_expiry_boundary():
    t = create_token("u", "k", ttl_seconds=60, now=1000)
    assert verify_token(t, "k", now=1059) == "u"
