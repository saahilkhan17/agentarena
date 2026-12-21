from app import next_business_day, to_timezone


def test_accept_convert_utc_z_to_ny_winter():
    result = to_timezone("2024-01-15T15:00:00Z", "America/New_York")
    assert result == "2024-01-15T10:00:00-05:00"


def test_accept_naive_treated_as_utc():
    result = to_timezone("2024-01-15T15:00:00", "America/New_York")
    assert result == "2024-01-15T10:00:00-05:00"


def test_accept_skip_weekend():
    assert next_business_day("2024-01-12") == "2024-01-15"
    assert next_business_day("2024-01-13") == "2024-01-15"
    assert next_business_day("2024-01-14") == "2024-01-15"


def test_convert_offset_to_tokyo():
    result = to_timezone("2024-03-10T18:30:00+02:00", "Asia/Tokyo")
    assert result == "2024-03-11T01:30:00+09:00"


def test_dst_summer_offset():
    result = to_timezone("2024-07-15T15:00:00Z", "America/New_York")
    assert result == "2024-07-15T11:00:00-04:00"


def test_skip_holidays():
    holidays = ["2024-01-01", "2024-12-25"]
    assert next_business_day("2024-12-24", holidays=holidays) == "2024-12-26"


def test_skip_holiday_weekend_and_monday_holiday():
    holidays = {"2024-01-12", "2024-01-15"}
    assert next_business_day("2024-01-11", holidays=holidays) == "2024-01-16"
