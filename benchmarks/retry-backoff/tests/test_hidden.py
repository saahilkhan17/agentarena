import pytest

from app import retry


def test_accept_retries_until_success():
    attempts = []
    delays = []

    def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise RuntimeError("transient")
        return "done"

    result = retry(flaky, max_attempts=4, base_delay=0.1, sleep=delays.append)
    assert result == "done"
    assert len(attempts) == 3
    assert delays == [0.1, 0.2]


def test_accept_exponential_backoff_and_max_delay_cap():
    delays = []

    def always_fail():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        retry(
            always_fail,
            max_attempts=5,
            base_delay=0.5,
            max_delay=1.5,
            sleep=delays.append,
        )
    assert delays == [0.5, 1.0, 1.5, 1.5]


def test_accept_exhausts_attempts_and_reraises_last():
    counter = {"n": 0}
    delays = []

    def failing():
        counter["n"] += 1
        raise RuntimeError(f"err-{counter['n']}")

    with pytest.raises(RuntimeError, match="err-3"):
        retry(failing, max_attempts=3, sleep=delays.append)
    assert counter["n"] == 3
    assert len(delays) == 2


def test_non_retryable_stops_after_partial_retries():
    calls = {"n": 0}
    delays = []

    def mixed():
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("retry me")
        raise KeyError("stop now")

    with pytest.raises(KeyError):
        retry(
            mixed,
            max_attempts=4,
            base_delay=0.2,
            sleep=delays.append,
            retry_on=(TimeoutError,),
        )
    assert calls["n"] == 2
    assert delays == [0.2]


def test_max_attempts_invalid_raises():
    with pytest.raises(ValueError):
        retry(lambda: 1, max_attempts=0, sleep=lambda _: None)
    with pytest.raises(ValueError):
        retry(lambda: 1, max_attempts=-2, sleep=lambda _: None)


def test_single_attempt_no_sleep_on_failure():
    delays = []

    def fail():
        raise RuntimeError("once")

    with pytest.raises(RuntimeError, match="once"):
        retry(fail, max_attempts=1, sleep=delays.append)
    assert delays == []


def test_retry_on_multiple_exception_types():
    calls = {"n": 0}
    delays = []

    def flaky():
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("t")
        if calls["n"] == 2:
            raise ConnectionError("c")
        return 42

    result = retry(
        flaky,
        max_attempts=3,
        base_delay=0.1,
        sleep=delays.append,
        retry_on=(TimeoutError, ConnectionError),
    )
    assert result == 42
    assert delays == [0.1, 0.2]
