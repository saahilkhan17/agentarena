from app import TTLCache


def test_basic_set_and_get():
    cache = TTLCache(maxsize=5, ttl_seconds=60)
    cache.set("user", "alice")
    assert cache.get("user") == "alice"
    assert cache.get("missing", "fallback") == "fallback"


def test_delete_and_clear():
    cache = TTLCache(maxsize=5, ttl_seconds=60)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.delete("a") is True
    assert cache.delete("a") is False
    cache.clear()
    assert len(cache) == 0
