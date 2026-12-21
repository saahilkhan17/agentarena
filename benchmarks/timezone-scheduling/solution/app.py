from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def to_timezone(iso_datetime, tz_name):
    dt = datetime.fromisoformat(iso_datetime)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ZoneInfo(tz_name)).isoformat()


def next_business_day(iso_date, holidays=None):
    holiday_set = set(holidays) if holidays else set()
    current = date.fromisoformat(iso_date) + timedelta(days=1)
    while current.weekday() >= 5 or current.isoformat() in holiday_set:
        current += timedelta(days=1)
    return current.isoformat()
