"""Transactional offline v3 cleaning; no SDK, network, or secrets."""
from contextlib import closing
from datetime import datetime
import json
import logging
import math
from pathlib import Path
import sqlite3
from hct.config import load_config
from hct.db import init_db
from hct.sources.base import BookEvent, Context, RawMessage, Reject, Skip, Source
from hct.timeutil import format_ts, parse_ts
from .quality import CleaningQuality
from .events import event_timestamp
from .provenance import raw_source

LOGGER = logging.getLogger(__name__)

def _fields(value):
    return {key.casefold(): item for key, item in value.items()}

def normalize_day(value):
    return datetime.strptime(str(value).replace("/", "-"), "%Y-%m-%d").date().isoformat()

def _number(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None

def _integer(value):
    number = _number(value)
    return round(number) if number is not None and number > 0 and round(number) > 0 else None

def in_scope(symbol, universe):
    return symbol in universe

def load_context(reader):
    """Use the newest received HOSE snapshot, ordered by capture id."""
    universe = {str(row[0]).strip().upper() for row in reader.execute("SELECT DISTINCT symbol FROM daily_ohlc") if row[0]}
    master = {}
    for row in reader.execute("SELECT * FROM master_snapshot ORDER BY id"):
        try:
            item = _fields(json.loads(row["payload"]))
            if str(item.get("board", "")).upper() != "HOSE":
                continue
            day = normalize_day(row["trading_day"])
            symbol = str(row["symbol"] or item.get("symbol") or "").strip().upper()
            master[(day, symbol)] = item
        except (ValueError, TypeError, AttributeError):
            LOGGER.warning("Invalid master snapshot id=%s", row["id"])
    return Context(master, universe)

class MessageCleaner:
    def __init__(self, messages=(), *, reject_out_of_order=True, context=None):
        self._messages = messages
        self.reject_out_of_order = reject_out_of_order
        self.context = context
        self.previous = {}

    def messages(self):
        return iter(self._messages)

    def to_book_event(self, raw, ctx=None):
        ctx = ctx if ctx is not None else self.context
        if ctx is None:
            raise ValueError("Cần master_snapshot và universe từ daily_ohlc")
        try:
            payload = json.loads(raw.payload)
        except (ValueError, TypeError, RecursionError):
            return Reject("bad_json", "Invalid JSON")
        if not isinstance(payload, dict):
            return Skip()
        content = _fields(payload)
        if content.get("_type") != "QuoteMessage":
            return Skip()
        symbol = str(content.get("symbol") or "").strip().upper()
        if not symbol:
            return Reject("missing_symbol")
        if not in_scope(symbol, ctx.universe):
            return Reject("not_in_scope")
        try:
            raw_day = normalize_day(raw.trading_day)
        except ValueError:
            return Reject("stale_date")
        reference = ctx.master.get((raw_day, symbol), {})
        ceiling, floor, ref = (_integer(reference.get(key)) for key in ("ceiling", "floor", "ref_price"))
        if any(value is None for value in (ceiling, floor, ref)):
            return Reject("missing_reference_prices")
        if not floor <= ref <= ceiling:
            return Reject("price_order")
        arrays = {}
        for key in ("bid_prices", "bid_volumes", "ask_prices", "ask_volumes"):
            array = content.get(key)
            arrays[key] = array if isinstance(array, (list, tuple)) else []
        if any((n := _number(value)) is not None and n < 0
               for key in ("bid_volumes", "ask_volumes") for value in arrays[key][:3]):
            return Reject("negative_volume")
        try:
            trading = datetime.strptime(content.get("trading_time", "").replace("-", "/"), "%Y/%m/%d %H:%M:%S")
        except (ValueError, TypeError, AttributeError):
            return Reject("stale_date", "Invalid trading_time")
        if trading.date().isoformat() != raw_day:
            return Reject("stale_date")
        warnings = []
        if not 1.05 <= ceiling / ref <= 1.09:
            warnings.append("band_unexpected")
        def levels(side):
            prices, volumes = arrays[side + "_prices"], arrays[side + "_volumes"]
            return tuple((_integer(prices[k]) if k < len(prices) else None,
                          _integer(volumes[k]) if k < len(volumes) else None) for k in range(3))
        event = BookEvent(raw.id, symbol, raw_day, trading.strftime("%Y-%m-%d %H:%M:%S"), raw.recv_ts,
                          ceiling, floor, ref, levels("bid"), levels("ask"), tuple(warnings))
        key = event.symbol, event.trading_date
        previous = self.previous.get(key)
        if previous is not None:
            if previous.signature() == event.signature():
                return Reject("duplicate")
            if self.reject_out_of_order and event.event_ts < previous.event_ts:
                return Reject("out_of_order")
        self.previous[key] = event
        return event

def clean(raw, out, config=None, *, source: Source | None = None):
    raw, out = Path(raw).resolve(), Path(out).resolve()
    if raw == out or (raw.exists() and out.exists() and raw.samefile(out)):
        raise ValueError("Tệp dữ liệu thô và dẫn xuất phải khác nhau")
    cfg = load_config() if config is None else config
    provenance = raw_source(raw)
    with closing(sqlite3.connect(raw.as_uri() + "?mode=ro", uri=True)) as reader:
        reader.row_factory = sqlite3.Row
        reader.execute("PRAGMA query_only=ON")
        ctx = load_context(reader)
        for (raw_day,) in reader.execute('SELECT DISTINCT trading_day FROM raw_messages'):
            day = normalize_day(raw_day)
            if not any(master_day == day for master_day, _ in ctx.master):
                LOGGER.warning('Thiếu master_snapshot ngày %s; ngày chưa dùng được để chấm điểm', day)
        rows = reader.execute("SELECT * FROM raw_messages ORDER BY id")
        init_db(out)
        with closing(sqlite3.connect(out)) as writer, writer:
            for table in ("book_events", "rejected_messages", "securities", "daily_volume", "reference_prices"):
                writer.execute(f"DELETE FROM {table}")
            writer.executemany("INSERT INTO securities VALUES (?, 'HOSE', ?)",
                               [(symbol, None) for symbol in sorted(ctx.universe)])
            writer.executemany("INSERT INTO reference_prices VALUES (?,?,?,?,?)",
                               [(day, symbol, _integer(item.get("ceiling")), _integer(item.get("floor")), _integer(item.get("ref_price")))
                                for (day, symbol), item in sorted(ctx.master.items())])
            daily = {}
            for item in reader.execute("SELECT * FROM daily_ohlc ORDER BY trading_date,symbol"):
                day = normalize_day(item["trading_date"])
                daily[(day, item["symbol"].upper())] = (day, item["symbol"].upper(), item["volume"], item["close"], provenance)
            writer.executemany("INSERT INTO daily_volume VALUES (?,?,?,?,?)", daily.values())
            adapter = source if source is not None else MessageCleaner(
                reject_out_of_order=cfg.get("cleaning", {}).get("reject_out_of_order", True))
            quality = CleaningQuality()
            for row in rows:
                message = RawMessage(**dict(row))
                result = adapter.to_book_event(message, ctx)
                day = normalize_day(message.trading_day)
                stamp = event_timestamp(message.payload)
                if stamp is not None:
                    try:
                        quality.record_offset(day, (parse_ts(message.recv_ts) - parse_ts(stamp)).total_seconds())
                    except (ValueError, TypeError):
                        pass
                if isinstance(result, BookEvent):
                    writer.execute("INSERT INTO book_events VALUES (" + ",".join(["?"] * 20) + ")", result.db_values())
                    quality.record(day, "accepted", result)
                elif isinstance(result, Skip):
                    quality.record(day, "skipped:" + result.reason)
                else:
                    quality.record(day, "rejected:" + result.reason)
                    writer.execute("INSERT INTO rejected_messages VALUES (?,?,?)", (message.id, result.reason, result.detail))
            quality.write(writer)
            writer.execute("DELETE FROM data_quality WHERE metric='source_mock'")
            writer.executemany("INSERT INTO data_quality VALUES (?, 'source_mock', ?)",
                               [(day, int(provenance == "mock")) for day in quality.days])
        for day, counts in quality.days.items():
            for metric in ("clock_skew", "band_unexpected"):
                if counts[metric]:
                    LOGGER.warning("%s %s: %d", day, metric, counts[metric])
        return dict(quality.stats)
