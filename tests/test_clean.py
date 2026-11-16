"""AC-2 and regression coverage for data spec sections 2–4."""
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import os
import subprocess
import sys

import pytest

from hct.data.clean import MessageCleaner, clean
from hct.db import init_db
from hct.sources.base import BookEvent, RawMessage

ROOT = Path(__file__).resolve().parents[1]
RAW_ROWS = [json.loads(line) for line in (ROOT / "fixtures/raw_sample.jsonl").read_text(encoding="utf-8").splitlines()]
EXPECTED = json.loads((ROOT / "fixtures/expected_clean.json").read_text(encoding="utf-8"))


def message(index=0, **changes):
    return RawMessage(index + 1, **(RAW_ROWS[index] | changes))


def changed(raw=None, **fields):
    raw = raw or message()
    envelope = json.loads(raw.payload)
    content = envelope["Content"]
    if isinstance(content, str):
        content = json.loads(content)
    content.update(fields)
    return replace(raw, payload=json.dumps({"DataType": "X", "Content": content}))


def make_raw(path, rows=RAW_ROWS):
    init_db(path, "raw")
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executemany("INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES (?,?,?,?)",
                         [(r["recv_ts"], r["trading_day"], r["channel"], r["payload"]) for r in rows])
    return path


def snapshot(path, tables):
    with closing(sqlite3.connect(path)) as conn:
        return {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall() for table in tables}


@pytest.fixture
def cleaned(tmp_path):
    raw, out = make_raw(tmp_path / "raw.db"), tmp_path / "hct.db"
    stats = clean(raw, out)
    return raw, out, stats


@pytest.mark.parametrize("expected", EXPECTED, ids=lambda row: row["label"])
def test_fixture_each_line(cleaned, expected):
    _, out, _ = cleaned
    with closing(sqlite3.connect(out)) as conn:
        conn.row_factory = sqlite3.Row
        rid = expected["line"]
        event = conn.execute("SELECT * FROM book_events WHERE raw_id=?", (rid,)).fetchone()
        rejected = conn.execute("SELECT * FROM rejected_messages WHERE raw_id=?", (rid,)).fetchone()
        outcome = expected["expect"]
        if outcome.startswith("accepted"):
            assert event is not None and rejected is None
            assert event["symbol"].isupper()
            assert event["trading_date"] == "2026-11-16"
            if outcome == "accepted_with_null_level":
                assert event["bid1_p"] is None
                assert event["bid1_v"] == 5000
        elif outcome.startswith("rejected:"):
            assert event is None and rejected["reason"] == outcome.split(":")[1]
        else:
            assert event is None and rejected is None


def test_fixture_canonical_fields(cleaned):
    _, out, _ = cleaned
    with closing(sqlite3.connect(out)) as conn:
        conn.row_factory = sqlite3.Row
        event = dict(conn.execute("SELECT * FROM book_events WHERE raw_id=1").fetchone())
    assert event == dict(raw_id=1, symbol="ZAA", trading_date="2026-11-16", recv_ts="2026-11-16 10:00:01.250",
                         exch_time="10:00:01", ceiling=107000, floor=93000, ref=100000,
                         last_price=107000, total_vol=100000, bid1_p=107000, bid1_v=5000,
                         bid2_p=106900, bid2_v=100, bid3_p=106800, bid3_v=50,
                         ask1_p=None, ask1_v=None, ask2_p=None, ask2_v=None, ask3_p=None, ask3_v=None,
                         trading_session="LO", trading_status="N")


def test_idempotence_raw_unchanged_and_quality_ownership(cleaned):
    raw, out, stats = cleaned
    raw_before = snapshot(raw, ["raw_messages", "collector_log"])
    tables = ["book_events", "rejected_messages", "data_quality"]
    with closing(sqlite3.connect(out)) as conn, conn:
        conn.execute("INSERT INTO data_quality VALUES ('2026-11-16','gap_slots',7)")
    before = snapshot(out, tables)
    assert clean(raw, out) == stats
    assert snapshot(out, tables) == before
    assert snapshot(raw, ["raw_messages", "collector_log"]) == raw_before
    quality = {metric: value for _, metric, value in before["data_quality"]}
    assert quality["raw_total"] == 13
    assert quality["accepted"] == 4
    assert quality["symbols_seen"] == 3
    assert quality["skipped:other_channel"] == 1
    assert quality["raw_total"] == quality["accepted"] + quality["skipped:other_channel"] + sum(
        value for key, value in quality.items() if key.startswith("rejected:"))


@pytest.mark.parametrize("key_transform", [str.lower, str.upper, str.swapcase])
@pytest.mark.parametrize("string_content", [False, True])
def test_case_insensitive_fields(key_transform, string_content):
    raw = changed(Symbol="zaa")
    envelope = json.loads(raw.payload)
    content = {key_transform(k): v for k, v in envelope["Content"].items()}
    envelope = {key_transform("DataType"): "X", key_transform("Content"): json.dumps(content) if string_content else content}
    result = MessageCleaner().to_book_event(replace(raw, payload=json.dumps(envelope)))
    assert isinstance(result, BookEvent) and result.symbol == "ZAA"
    assert result.bids[0] == (107000, 5000)


@pytest.mark.parametrize("payload", ["{", "[]", "null", '{"DataType":"X","Content":"{"}',
                                     '{"DataType":"X","Content":[]}', '{"DataType":"X"}',
                                     '{"DataType":"MI","Content":"{"}'])
def test_invalid_json(payload):
    assert MessageCleaner().to_book_event(replace(message(), payload=payload)).reason == "bad_json"


@pytest.mark.parametrize("fields,reason", [
    ({"Symbol": " "}, "missing_symbol"), ({"Symbol": "ETF1"}, "not_in_scope"),
    ({"Exchange": "HNX", "Ceiling": None}, "not_in_scope"),
    ({"Ceiling": -1}, "missing_reference_prices"),
    ({"Ceiling": 90000, "BidVol1": -1}, "price_order"),
    ({"AskVol3": "-0.1", "TradingDate": "15/11/2026"}, "negative_volume"),
    ({"TradingDate": "bad"}, "stale_date"), ({"TradingDate": None}, "stale_date"),
])
def test_reasons_and_priority(fields, reason):
    assert MessageCleaner().to_book_event(changed(**fields)).reason == reason


@pytest.mark.parametrize("value", [0, "", None, "ATO", "ATC", "nan", "inf", "oops"])
def test_empty_and_non_numeric_levels(value):
    event = MessageCleaner().to_book_event(changed(BidPrice1=value, AskVol2=value))
    assert isinstance(event, BookEvent)
    assert event.bids[0][0] is None and event.asks[1][1] is None


def test_scale_warnings_and_optional_fields():
    raw = changed(Ceiling=28.6, Floor=24.8, RefPrice=26.7, LastPrice=28.6,
                  BidPrice1=28.6, AskVol1="oops", TradingSession="aTc", TradingStatus="raw")
    event = MessageCleaner(price_scale=1000).to_book_event(raw)
    assert (event.ceiling, event.floor, event.ref, event.last_price) == (28600, 24800, 26700, 28600)
    assert event.bids[0][0] == 28600
    assert event.trading_session == "aTc" and event.trading_status == "raw"
    assert "warn:fractional_price" not in event.warnings
    assert "warn:fractional_price" in MessageCleaner().to_book_event(raw).warnings


def test_date_uses_recv_not_trading_day():
    assert isinstance(MessageCleaner().to_book_event(replace(message(), trading_day="1999-01-01")), BookEvent)


def test_previous_accepted_only_and_disable_order_filter():
    adapter = MessageCleaner()
    assert isinstance(adapter.to_book_event(message()), BookEvent)
    assert adapter.to_book_event(message(1)).reason == "duplicate"
    assert isinstance(adapter.to_book_event(message(2)), BookEvent)
    assert adapter.to_book_event(message(3)).reason == "out_of_order"
    assert adapter.to_book_event(message(2)).reason == "duplicate"
    relaxed = MessageCleaner(reject_out_of_order=False)
    relaxed.to_book_event(message(2))
    assert isinstance(relaxed.to_book_event(message(3)), BookEvent)
    assert isinstance(adapter.to_book_event(changed(Symbol="ZAB")), BookEvent)


@pytest.mark.parametrize("sec_type", ["S", "ST", "s", "st"])
def test_securities_scope(tmp_path, sec_type):
    raw, out = make_raw(tmp_path / "raw.db"), tmp_path / "hct.db"
    init_db(out)
    with closing(sqlite3.connect(out)) as conn, conn:
        conn.executemany("INSERT INTO securities(symbol,market,sec_type) VALUES (?,?,?)",
                         [("ZAA", "HOSE", sec_type), ("ZAB", "HOSE", "ETF"), ("ZAH", "HNX", "ST")])
    assert clean(raw, out)["accepted"] == 2
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT SUM(value) FROM data_quality WHERE metric='warn:scope_fallback'").fetchone()[0] == 0


def test_quality_warnings_and_strict_clock_boundary(tmp_path, caplog):
    raws = [changed(Time="09:58:01", Ceiling=110000.5), changed(message(4), Time="09:58:59")]
    rows = [dict(recv_ts=r.recv_ts, trading_day=r.trading_day, channel=r.channel, payload=r.payload) for r in raws]
    raw, out = make_raw(tmp_path / "raw.db", rows), tmp_path / "out.db"
    clean(raw, out)
    quality = {metric: value for _, metric, value in snapshot(out, ["data_quality"])["data_quality"]}
    assert quality["clock_skew"] == 2
    assert quality["band_unexpected"] == 1
    assert quality["warn:fractional_price"] == 1
    assert "warn:scope_fallback" in caplog.text
    exact = replace(changed(Time="09:58:01"), recv_ts="2026-11-16 10:00:01.000")
    assert "clock_skew" not in MessageCleaner().to_book_event(exact).warnings


def test_transaction_rollback(cleaned):
    raw, out, _ = cleaned
    before = snapshot(out, ["book_events", "rejected_messages", "data_quality"])
    class FailingSource(MessageCleaner):
        def to_book_event(self, raw):
            if raw.id == 3:
                raise RuntimeError("injected")
            return super().to_book_event(raw)
    with pytest.raises(RuntimeError):
        clean(raw, out, source=FailingSource())
    assert snapshot(out, list(before)) == before


def test_order_by_recv_then_id_and_missing_input(tmp_path):
    raw = make_raw(tmp_path / "raw.db", list(reversed(RAW_ROWS[:3])))
    assert clean(raw, tmp_path / "out.db") == {"accepted": 2, "rejected:duplicate": 1}
    with pytest.raises(ValueError):
        clean(raw, raw)
    with pytest.raises(sqlite3.OperationalError):
        clean(tmp_path / "missing.db", tmp_path / "new.db")
    assert not (tmp_path / "new.db").exists()


def test_removes_obsolete_cleaning_metrics(cleaned):
    raw, out, _ = cleaned
    with closing(sqlite3.connect(raw)) as conn, conn:
        conn.execute("DELETE FROM raw_messages")
    assert clean(raw, out) == {}
    assert snapshot(out, ["book_events", "rejected_messages", "data_quality"]) == {
        "book_events": [], "rejected_messages": [], "data_quality": []}


def test_golden_mock_cleaning_counts(tmp_path):
    raw, out = tmp_path / "mock_raw.db", tmp_path / "hct.db"
    subprocess.run([sys.executable, str(ROOT / "tools/gen_mock.py"), "--db", str(raw)],
                   check=True, capture_output=True, encoding="utf-8",
                   env={**os.environ, "PYTHONUTF8": "1"})
    expected = json.loads((ROOT / "fixtures/golden_mock.json").read_text(encoding="utf-8"))["stats"]
    assert clean(raw, out) == expected
    with closing(sqlite3.connect(out)) as conn:
        totals = dict(conn.execute("SELECT metric, SUM(value) FROM data_quality GROUP BY metric"))
        for metric, count in expected.items():
            assert totals[metric] == count
        assert conn.execute("SELECT COUNT(*) FROM book_events").fetchone()[0] == 69932


def test_invalid_optional_time_and_rebuild_order_setting(tmp_path):
    event = MessageCleaner().to_book_event(changed(Time="bad"))
    assert isinstance(event, BookEvent) and event.exch_time is None
    assert "warn:invalid_exch_time" in event.warnings
    raw = make_raw(tmp_path / "raw.db", RAW_ROWS[:4])
    stats = clean(raw, tmp_path / "out.db", {"cleaning": {"reject_out_of_order": False}})
    assert stats == {"accepted": 3, "rejected:duplicate": 1}
