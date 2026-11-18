"""Exchange-time extraction shared by raw liveness and canonical cleaning."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import sqlite3


def event_timestamp(payload):
    try:
        message = json.loads(payload) if isinstance(payload, str) else payload
        value = next((v for k, v in message.items() if k.casefold() == "trading_time"), None)
        return datetime.strptime(value.replace("-", "/"), "%Y/%m/%d %H:%M:%S").strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError, AttributeError, RecursionError):
        return None


def read_event_times(raw):
    """All types/scopes/rejections with valid exchange time; no recv fallback."""
    times = defaultdict(list)
    with closing(sqlite3.connect(Path(raw).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        for (payload,) in conn.execute("SELECT payload FROM raw_messages ORDER BY id"):
            stamp = event_timestamp(payload)
            if stamp is not None:
                times[stamp[:10]].append(stamp)
    return dict(times)
