import threading


class Counter:
    def __init__(self, start=0):
        self._value = start
        self._lock = threading.Lock()

    def increment(self, amount=1):
        if amount <= 0:
            raise ValueError("amount must be positive")
        with self._lock:
            self._value += amount
            return self._value

    def decrement(self, amount=1):
        if amount <= 0:
            raise ValueError("amount must be positive")
        with self._lock:
            self._value -= amount
            return self._value

    @property
    def value(self):
        with self._lock:
            return self._value

    def reset(self, value=0):
        with self._lock:
            self._value = value
