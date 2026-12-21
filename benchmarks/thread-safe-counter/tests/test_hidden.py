import threading

import pytest

from app import Counter


def test_accept_increment_by_amount():
    counter = Counter(5)
    assert counter.increment(3) == 8
    assert counter.increment(10) == 18
    assert counter.value == 18


def test_accept_decrement_by_amount():
    counter = Counter(20)
    assert counter.decrement(4) == 16
    assert counter.decrement() == 15
    assert counter.value == 15


def test_accept_thread_safe_concurrent_increments():
    counter = Counter(0)
    thread_count = 16
    iterations = 2000
    barrier = threading.Barrier(thread_count)

    def worker():
        barrier.wait()
        for _ in range(iterations):
            counter.increment(1)

    threads = [threading.Thread(target=worker) for _ in range(thread_count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert counter.value == thread_count * iterations


def test_concurrent_increment_and_decrement():
    counter = Counter(0)
    thread_count = 8
    iterations = 1500
    barrier = threading.Barrier(thread_count * 2)

    def inc_worker():
        barrier.wait()
        for _ in range(iterations):
            counter.increment(2)

    def dec_worker():
        barrier.wait()
        for _ in range(iterations):
            counter.decrement(2)

    threads = [
        threading.Thread(target=inc_worker) for _ in range(thread_count)
    ] + [
        threading.Thread(target=dec_worker) for _ in range(thread_count)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert counter.value == 0


def test_invalid_increment_amount_raises():
    counter = Counter(10)
    with pytest.raises(ValueError):
        counter.increment(0)
    with pytest.raises(ValueError):
        counter.increment(-3)
    assert counter.value == 10


def test_invalid_decrement_amount_raises():
    counter = Counter(10)
    with pytest.raises(ValueError):
        counter.decrement(0)
    with pytest.raises(ValueError):
        counter.decrement(-5)
    assert counter.value == 10


def test_reset_default_zero():
    counter = Counter(42)
    counter.reset()
    assert counter.value == 0
