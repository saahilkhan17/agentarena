from app import TTLCache


class FakeClock:
    def __init__(self, start=0.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_accept_lru_eviction():
    clock = FakeClock()
    cache = TTLCache(maxsize=2, ttl_seconds=60, clock=clock)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    assert "a" not in cache
    assert cache.get("b") == 2
    assert cache.get("c") == 3
    assert len(cache) == 2


def test_accept_get_refreshes_recency():
    clock = FakeClock()
    cache = TTLCache(maxsize=2, ttl_seconds=60, clock=clock)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1
    cache.set("c", 3)
    assert cache.get("a") == 1
    assert "b" not in cache
    assert cache.get("c") == 3


def test_accept_ttl_expiry():
    clock = FakeClock(start=100.0)
    cache = TTLCache(maxsize=3, ttl_seconds=10, clock=clock)
    cache.set("k", "v")
    clock.advance(9.9)
    assert cache.get("k") == "v"
    clock.advance(0.1)
    assert cache.get("k", "missing") == "missing"
    assert len(cache) == 0


def test_contains_false_for_expired():
    clock = FakeClock()
    cache = TTLCache(maxsize=2, ttl_seconds=5, clock=clock)
    cache.set("x", 42)
    assert "x" in cache
    clock.advance(5)
    assert "x" not in cache


def test_update_existing_key_resets_ttl_and_recency():
    clock = FakeClock()
    cache = TTLCache(maxsize=2, ttl_seconds=10, clock=clock)
    cache.set("a", 1)
    cache.set("b", 2)
    clock.advance(6)
    cache.set("a", 10)
    cache.set("c", 3)
    assert "b" not in cache
    assert cache.get("a") == 10
    clock.advance(5)
    assert cache.get("a") == 10


def test_len_excludes_expired_entries():
    clock = FakeClock()
    cache = TTLCache(maxsize=5, ttl_seconds=10, clock=clock)
    cache.set("a", 1)
    clock.advance(6)
    cache.set("b", 2)
    clock.advance(4)
    assert len(cache) == 1
    assert "b" in cache


def test_delete_expired_returns_false():
    clock = FakeClock()
    cache = TTLCache(maxsize=2, ttl_seconds=5, clock=clock)
    cache.set("a", 1)
    clock.advance(5)
    assert cache.delete("a") is False
    assert len(cache) == 0


def test_maxsize_one_replaces_entry():
    clock = FakeClock()
    cache = TTLCache(maxsize=1, ttl_seconds=30, clock=clock)
    cache.set("first", 1)
    cache.set("second", 2)
    assert cache.get("first") is None
    assert cache.get("second") == 2
    assert len(cache) == 1
