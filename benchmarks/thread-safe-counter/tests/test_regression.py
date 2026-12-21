from app import Counter


def test_default_increment_and_value():
    counter = Counter()
    assert counter.increment() == 1
    assert counter.increment() == 2
    assert counter.value == 2


def test_start_and_reset():
    counter = Counter(10)
    assert counter.value == 10
    counter.reset(3)
    assert counter.value == 3
