import time


class FixedWindowRateLimiter:
    def __init__(self, limit, window_seconds, clock=None):
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = time.monotonic if clock is None else clock
        self._count = 0

    def allow(self, key):
        if self._count < self.limit:
            self._count += 1
            return True
        return False

    def remaining(self, key):
        return max(0, self.limit - self._count)

    def reset(self, key=None):
        self._count = 0
