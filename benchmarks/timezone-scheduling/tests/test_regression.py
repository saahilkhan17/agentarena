from app import next_business_day, to_timezone


def test_weekday_to_next_weekday():
    assert next_business_day("2024-01-08") == "2024-01-09"


def test_utc_to_utc_unchanged():
    assert (
        to_timezone("2024-06-01T12:00:00+00:00", "UTC")
        == "2024-06-01T12:00:00+00:00"
    )
