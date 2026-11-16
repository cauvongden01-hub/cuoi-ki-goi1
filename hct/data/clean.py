"""Ordered, transactional raw-to-canonical cleaning (data spec sections 2–4)."""
from contextlib import closing
from datetime import datetime
import json
import logging
import math
from pathlib import Path
import re
import sqlite3

from hct.config import load_config
from hct.db import init_db
from hct.sources.base import BookEvent, RawMessage, Reject, Source
from hct.timeutil import format_ts, parse_ts
from .quality import CleaningQuality

LOGGER = logging.getLogger(__name__)


def _fields(value):
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return {key.casefold(): item for key, item in value.items()}


def _number(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _integer(value, scale=1):
    number = _number(value)
    if number is None or number <= 0:
        return None
    result = round(number * scale)
    return result if result > 0 else None


def in_scope(symbol, exchange, securities=None):
    if str(exchange).upper() != "HOSE":
        return False
    return symbol in securities if securities is not None else re.fullmatch(r"[A-Z]{3}", symbol) is not None


class MessageCleaner:
    """Replay adapter for the documented envelope; one instance per rebuild.

    Only accepted events advance the per-symbol/day duplicate/order baseline.
    """
    def __init__(self, messages=(), *, price_scale=1, reject_out_of_order=True, securities=None):
        if not math.isfinite(price_scale) or price_scale <= 0:
            raise ValueError("price_scale phải là số dương hữu hạn")
        self._messages = messages
        self.price_scale = price_scale
        self.reject_out_of_order = reject_out_of_order
        self.securities = securities
        self.previous = {}

    def messages(self):
        return iter(self._messages)

    def to_book_event(self, raw):
        try:
            envelope = _fields(json.loads(raw.payload))
            content = envelope.get("content")
            if isinstance(content, str):
                content = json.loads(content)
            # Rule 1 precedes the channel filter, including malformed Content.
            if "content" in envelope:
                content = _fields(content)
        except (ValueError, TypeError, RecursionError):
            return Reject("bad_json", "Invalid JSON envelope or Content")
        if envelope.get("datatype") != "X":
            return Reject("other_channel")
        if not isinstance(content, dict):
            return Reject("bad_json", "Content must be an object")
        symbol = str(content.get("symbol") or "").strip().upper()
        if not symbol:
            return Reject("missing_symbol")
        if not in_scope(symbol, content.get("exchange"), self.securities):
            return Reject("not_in_scope")
        reference = tuple(_integer(content.get(key), self.price_scale)
                          for key in ("ceiling", "floor", "refprice"))
        ceiling, floor, ref = reference
        if any(value is None for value in reference):
            return Reject("missing_reference_prices")
        if not floor <= ref <= ceiling:
            return Reject("price_order")
        volumes = [_number(content.get(f"{side}vol{level}"))
                   for side in ("bid", "ask") for level in range(1, 4)]
        if any(value is not None and value < 0 for value in volumes):
            return Reject("negative_volume")
        try:
            trading_date = datetime.strptime(content.get("tradingdate", ""), "%d/%m/%Y").date()
            received = parse_ts(raw.recv_ts)
        except (ValueError, TypeError):
            return Reject("stale_date", "Invalid trading date or receive timestamp")
        if trading_date != received.date():
            return Reject("stale_date")
        warnings = []
        if self.securities is None:
            warnings.append("warn:scope_fallback")
        price_keys = ["ceiling", "floor", "refprice", "lastprice"] + [
            f"{side}price{level}" for side in ("bid", "ask") for level in range(1, 4)]
        if self.price_scale == 1 and any(
            (n := _number(content.get(key))) is not None and not n.is_integer() for key in price_keys
        ):
            warnings.append("warn:fractional_price")
        if not 1.05 <= ceiling / ref <= 1.09:
            warnings.append("band_unexpected")
        exch_time = content.get("time") or None
        if exch_time is not None:
            try:
                parsed_time = datetime.strptime(str(exch_time), "%H:%M:%S").time()
                exch_time = parsed_time.isoformat()
                exchange_ts = datetime.combine(trading_date, parsed_time, tzinfo=received.tzinfo)
                if abs((received - exchange_ts).total_seconds()) > 120:
                    warnings.append("clock_skew")
            except ValueError:
                # TODO(decision): no rejection rule exists for malformed Time.
                # Keep nullable exch_time and warn, like a missing optional time.
                exch_time = None
                warnings.append("warn:invalid_exch_time")
        sides = [tuple((_integer(content.get(f"{side}price{level}"), self.price_scale),
                        _integer(content.get(f"{side}vol{level}"))) for level in range(1, 4))
                 for side in ("bid", "ask")]
        event = BookEvent(raw.id, symbol, trading_date.isoformat(), format_ts(received), exch_time,
                          ceiling, floor, ref, _integer(content.get("lastprice"), self.price_scale),
                          _integer(content.get("totalvol")), *sides,
                          content.get("tradingsession"), content.get("tradingstatus"), tuple(warnings))
        key = (event.symbol, event.trading_date)
        previous = self.previous.get(key)
        if previous is not None:
            if previous.signature() == event.signature():
                return Reject("duplicate")
            if (self.reject_out_of_order and event.exch_time and previous.exch_time
                    and event.exch_time < previous.exch_time):
                return Reject("out_of_order")
        self.previous[key] = event
        return event


def clean(raw, out, config=None, *, source: Source | None = None):
    """Rebuild book_events/rejections and cleaning quality; return outcome counts.

    Open raw via SQLite mode=ro. Metadata and metrics owned by later stages
    remain intact. Errors roll back all derived-row mutations.
    """
    raw, out = Path(raw).resolve(), Path(out).resolve()
    if raw == out or (raw.exists() and out.exists() and raw.samefile(out)):
        raise ValueError("Tệp dữ liệu thô và tệp dẫn xuất phải khác nhau")
    cfg = load_config() if config is None else config
    with closing(sqlite3.connect(raw.as_uri() + "?mode=ro", uri=True)) as reader:
        reader.row_factory = sqlite3.Row
        reader.execute("PRAGMA query_only=ON")
        # Fail before creating output if raw schema is absent.
        rows = reader.execute("SELECT * FROM raw_messages ORDER BY recv_ts, id")
        init_db(out)
        with closing(sqlite3.connect(out)) as writer, writer:
            securities_rows = writer.execute("SELECT symbol, market, sec_type FROM securities").fetchall()
            securities = {symbol.upper() for symbol, market, sec_type in securities_rows
                          if (market or "").upper() == "HOSE" and (sec_type or "").upper() in {"S", "ST"}}
            adapter = source if source is not None else MessageCleaner(
                price_scale=cfg.get("price_scale", 1),
                reject_out_of_order=cfg.get("cleaning", {}).get("reject_out_of_order", True),
                securities=securities if securities_rows else None)
            writer.execute("DELETE FROM book_events")
            writer.execute("DELETE FROM rejected_messages")
            quality = CleaningQuality()
            for row in rows:
                message = RawMessage(**dict(row))
                result = adapter.to_book_event(message)
                day = parse_ts(message.recv_ts).date().isoformat()
                if isinstance(result, BookEvent):
                    writer.execute("INSERT INTO book_events VALUES (" + ",".join(["?"] * 24) + ")",
                                   result.db_values())
                    quality.record(day, "accepted", result)
                else:
                    skipped = result.reason == "other_channel"
                    outcome = ("skipped:" if skipped else "rejected:") + result.reason
                    quality.record(day, outcome)
                    if not skipped:
                        writer.execute("INSERT INTO rejected_messages VALUES (?, ?, ?)",
                                       (message.id, result.reason, result.detail))
            quality.write(writer)
        for day, counts in quality.days.items():
            for metric, count in counts.items():
                if count and (metric.startswith("warn:") or metric in {"clock_skew", "band_unexpected"}):
                    LOGGER.warning("%s %s: %d", day, metric, count)
        return dict(quality.stats)
