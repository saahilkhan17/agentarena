from collections import OrderedDict
import time


class TTLCache:
    def __init__(self, maxsize, ttl_seconds, clock=None):
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds
        self._clock = time.monotonic if clock is None else clock
        self._data = OrderedDict()

    def _is_expired(self, expires_at, now):
        return now >= expires_at

    def _purge_expired(self, now):
        expired_keys = [
            key
            for key, (_, expires_at) in self._data.items()
            if self._is_expired(expires_at, now)
        ]
        for key in expired_keys:
            del self._data[key]

    def get(self, key, default=None):
        item = self._data.get(key)
        if item is None:
            return default
        value, expires_at = item
        if self._is_expired(expires_at, self._clock()):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def set(self, key, value):
        now = self._clock()
        self._purge_expired(now)
        expires_at = now + self.ttl_seconds
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = (value, expires_at)
        while len(self._data) > self.maxsize:
            self._data.popitem(last=False)

    def delete(self, key):
        item = self._data.get(key)
        if item is None:
            return False
        _, expires_at = item
        del self._data[key]
        return not self._is_expired(expires_at, self._clock())

    def clear(self):
        self._data.clear()

    def __len__(self):
        self._purge_expired(self._clock())
        return len(self._data)

    def __contains__(self, key):
        item = self._data.get(key)
        if item is None:
            return False
        _, expires_at = item
        if self._is_expired(expires_at, self._clock()):
            del self._data[key]
            return False
        return True
