from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def to_timezone(iso_datetime, tz_name):
    dt = datetime.fromisoformat(iso_datetime)
    return dt.replace(tzinfo=ZoneInfo(tz_name)).isoformat()


def next_business_day(iso_date, holidays=None):
    current = date.fromisoformat(iso_date) + timedelta(days=1)
    return current.isoformat()
