"""Vietnam timestamps with a tzdata-independent fallback."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def vietnam_tz():
    try:
        return ZoneInfo("Asia/Ho_Chi_Minh")
    except (ZoneInfoNotFoundError, ImportError):
        return timezone(timedelta(hours=7))


def now_vietnam():
    return datetime.now(vietnam_tz())


def format_ts(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=vietnam_tz())
    return value.astimezone(vietnam_tz()).isoformat(sep=" ", timespec="milliseconds")[:-6]


def parse_ts(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=vietnam_tz())
    return parsed.astimezone(vietnam_tz())
