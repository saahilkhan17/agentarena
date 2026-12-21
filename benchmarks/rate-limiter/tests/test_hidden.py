from app import FixedWindowRateLimiter


class FakeClock:
    def __init__(self, start=0.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_accept_per_key_isolation():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=10, clock=clock)
    assert limiter.allow("alice") is True
    assert limiter.allow("alice") is True
    assert limiter.allow("alice") is False
    assert limiter.allow("bob") is True
    assert limiter.remaining("bob") == 1
    assert limiter.remaining("alice") == 0


def test_accept_window_resets_after_duration():
    clock = FakeClock(start=50.0)
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=10, clock=clock)
    assert limiter.allow("u1") is True
    assert limiter.allow("u1") is True
    assert limiter.allow("u1") is False
    clock.advance(9.9)
    assert limiter.allow("u1") is False
    clock.advance(0.1)
    assert limiter.remaining("u1") == 2
    assert limiter.allow("u1") is True
    assert limiter.remaining("u1") == 1


def test_accept_remaining_never_negative():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=30, clock=clock)
    assert limiter.allow("k") is True
    assert limiter.allow("k") is False
    assert limiter.allow("k") is False
    assert limiter.remaining("k") == 0


def test_window_starts_on_first_request():
    clock = FakeClock(start=0.0)
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=10, clock=clock)
    clock.advance(4.0)
    assert limiter.allow("k") is True
    clock.advance(7.0)
    assert limiter.allow("k") is True
    assert limiter.remaining("k") == 0
    clock.advance(3.0)
    assert limiter.remaining("k") == 2


def test_reset_single_key_only():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=clock)
    assert limiter.allow("a") is True
    assert limiter.allow("b") is True
    limiter.reset("a")
    assert limiter.remaining("a") == 1
    assert limiter.remaining("b") == 0


def test_reset_all_keys():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60, clock=clock)
    assert limiter.allow("a") is True
    assert limiter.allow("b") is True
    limiter.reset()
    assert limiter.remaining("a") == 1
    assert limiter.remaining("b") == 1


def test_reset_unknown_key_safe():
    clock = FakeClock()
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=10, clock=clock)
    limiter.reset("missing")
    assert limiter.remaining("missing") == 2
