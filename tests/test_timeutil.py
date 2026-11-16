from datetime import datetime, timezone, timedelta
import pytest
from hct import timeutil

@pytest.mark.parametrize("error", [timeutil.ZoneInfoNotFoundError, ImportError])
def test_no_tzdata(monkeypatch, error):
    def unavailable(*args):
        raise error()
    monkeypatch.setattr(timeutil, "ZoneInfo", unavailable)
    assert timeutil.vietnam_tz().utcoffset(None) == timedelta(hours=7)
    assert timeutil.format_ts(datetime(2026, 11, 16, tzinfo=timezone.utc)) == "2026-11-16 07:00:00.000"
    assert timeutil.parse_ts("2026-11-16 07:00:00.123").utcoffset() == timedelta(hours=7)
    assert timeutil.now_vietnam().utcoffset() == timedelta(hours=7)

def test_timestamp_roundtrip():
    value = "2026-11-16 10:01:02.123"
    assert timeutil.format_ts(timeutil.parse_ts(value)) == value
