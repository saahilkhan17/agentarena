from app import FixedWindowRateLimiter


def test_allows_within_limit_and_blocks_excess():
    limiter = FixedWindowRateLimiter(limit=2, window_seconds=60)
    assert limiter.allow("client-1") is True
    assert limiter.allow("client-1") is True
    assert limiter.allow("client-1") is False
    assert limiter.remaining("client-1") == 0


def test_reset_clears_count():
    limiter = FixedWindowRateLimiter(limit=1, window_seconds=60)
    assert limiter.allow("client-1") is True
    assert limiter.allow("client-1") is False
    limiter.reset()
    assert limiter.allow("client-1") is True
