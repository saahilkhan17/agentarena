class Counter:
    def __init__(self, start=0):
        self._value = start

    def increment(self, amount=1):
        self._value += 1
        return self._value

    def decrement(self, amount=1):
        self._value -= amount
        return self._value

    @property
    def value(self):
        return self._value

    def reset(self, value=0):
        self._value = value
