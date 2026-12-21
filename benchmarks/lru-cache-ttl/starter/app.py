import time


class TTLCache:
    def __init__(self, maxsize, ttl_seconds, clock=None):
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds
        self._clock = time.monotonic if clock is None else clock
        self._data = {}

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value

    def delete(self, key):
        if key in self._data:
            del self._data[key]
            return True
        return False

    def clear(self):
        self._data.clear()

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data
