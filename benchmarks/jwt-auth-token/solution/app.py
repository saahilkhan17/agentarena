import base64, hashlib, hmac, json, time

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
