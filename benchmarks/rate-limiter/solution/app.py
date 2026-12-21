import time


class FixedWindowRateLimiter:
    def __init__(self, limit, window_seconds, clock=None):
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = time.monotonic if clock is None else clock
        self._windows = {}

    def _current_window(self, key, now):
        entry = self._windows.get(key)
        if entry is None:
            return None
        start, count = entry
        if now - start >= self.window_seconds:
            del self._windows[key]
            return None
        return start, count

    def allow(self, key):
        now = self._clock()
        entry = self._current_window(key, now)
        if entry is None:
            start, count = now, 0
        else:
            start, count = entry
        if count >= self.limit:
            self._windows[key] = (start, count)
            return False
        self._windows[key] = (start, count + 1)
        return True

    def remaining(self, key):
        now = self._clock()
        entry = self._current_window(key, now)
        if entry is None:
            return self.limit
        _, count = entry
        return max(0, self.limit - count)

    def reset(self, key=None):
        if key is None:
            self._windows.clear()
        else:
            self._windows.pop(key, None)
