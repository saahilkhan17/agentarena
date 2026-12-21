import pytest

from app import retry


def test_succeeds_first_attempt():
    delays = []
    assert retry(lambda: "ok", sleep=delays.append) == "ok"
    assert delays == []


def test_non_retryable_propagates_immediately():
    delays = []

    def fail():
        raise KeyError("bad key")

    with pytest.raises(KeyError):
        retry(fail, sleep=delays.append, retry_on=(ValueError,))
    assert delays == []
