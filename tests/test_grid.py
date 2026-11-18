"""AC-3, seed parity, and integration checks for mock → clean → grid."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import pytest

from hct.data.clean import MessageCleaner, clean
from hct.db import init_db
from hct.finance.features import features
from hct.finance.grid import build_grid, gap_flags, grid_for_symbol, minute_slots
from hct.sources.base import RawMessage
from hct.sources.mock import MockSource

ROOT = Path(__file__).resolve().parents[1]
DAY = "2026-11-16"
SAMPLE = json.loads((ROOT / "fixtures/raw_sample.jsonl").read_text(encoding="utf-8").splitlines()[0])


def event(stamp="10:00:00.000", rid=1, **updates):
    from tests.v3_helpers import context
    content = json.loads(SAMPLE["payload"])
    content.update(updates)
    content["trading_time"] = DAY.replace("-", "/") + " " + stamp[:8]
    raw = RawMessage(rid, f"{DAY} {stamp}", DAY, "QuoteMessage", json.dumps(content))
    result = MessageCleaner().to_book_event(raw, context())
    columns = ["raw_id", "symbol", "trading_date", "event_ts", "recv_ts", "ceiling", "floor", "ref"]
    columns += [f"{side}{level}_{field}" for side in ("bid", "ask") for level in range(1, 4) for field in ("p", "v")]
    return dict(zip(columns, result.db_values()))


def test_slots_include_endpoints_and_skip_lunch():
    slots = minute_slots()
    assert len(slots) == 227
    assert (slots[0], slots[-1]) == ("09:15", "14:30")
    assert slots[135:137] == ["11:30", "13:00"]
    assert not any("11:30" < slot < "13:00" for slot in slots)


def test_exact_boundary_and_same_timestamp_id_tie():
    slots = ["09:59", "10:00", "10:01"]
    events = [event(), event("10:00:01.000", rid=2, bid_volumes=[7000,100,50])]
    rows = grid_for_symbol(events, DAY, [e["event_ts"] for e in events], slots=slots)
    assert [(r["state"], r["q"]) for r in rows] == [("NONE", None), ("CEIL", 5000), ("CEIL", 7000)]
    rows = grid_for_symbol([event(rid=2, bid_volumes=[9000,100,50]), event()], DAY, (), slots=["10:00"], gaps=[0])
    assert rows[0]["q"] == 9000


@pytest.mark.parametrize("stamp,expected", [
    ("09:58:29.999", 1), ("09:58:30.000", 1), ("09:58:30.001", 0),
    ("10:00:00.000", 0), ("10:00:01.000", 1),
])
def test_gap_exact_interval(stamp, expected):
    assert gap_flags(DAY, [f"{DAY} {stamp}"], ["10:00"]) == [expected]


def test_lunch_continues_streak_without_adding_90_minutes():
    slots = minute_slots((("11:25", "11:30"), ("13:00", "13:05")))
    heartbeat = [f"{DAY} {slot}:00.000" for slot in slots]
    rows = grid_for_symbol([event("11:25:00.000")], DAY, heartbeat, slots=slots)
    result = features(rows, 6, vbar=2000)
    assert result == {"side": "CEIL", "d": 6, "status": "OK", "r": 2.5, "t": 0}


def test_gap_propagates_until_streak_breaks():
    slots = minute_slots((("10:00", "10:10"),))
    heartbeat = [f"{DAY} {slot}:00.000" for slot in slots if slot not in ("10:03", "10:04")]
    rows = grid_for_symbol([event()], DAY, heartbeat, slots=slots)
    assert rows[4]["gap"] == 1
    assert rows[5]["gap"] == 0 and rows[5]["q"] == 5000
    assert features(rows, 5, vbar=2000)["status"] == "NOT_SCORED_GAP"
    rows = grid_for_symbol([event(), event("10:06:00.000", rid=2, bid_prices=[100000,99900,99800]),
                            event("10:07:00.000", rid=3)], DAY, heartbeat, slots=slots)
    assert features(rows, 10, w=3, vbar=2000)["status"] == "OK"


def test_no_future_or_previous_day_state():
    previous = event("09:00:00.000") | {"trading_date": "2026-11-15"}
    rows = grid_for_symbol([previous, event("10:00:01.000")], DAY, (), slots=["10:00"], gaps=[0])
    assert rows[0]["state"] == "NONE"
    first = grid_for_symbol([event()], DAY, (), slots=["10:00"], gaps=[0])
    future = grid_for_symbol([event(), event("10:00:01.000", rid=2, bid_volumes=[100,100,50])], DAY, (), slots=["10:00"], gaps=[0])
    assert first == future


def test_floor_contested_and_volumes():
    floor = event(bid_prices=[0], bid_volumes=[0], ask_prices=[93000], ask_volumes=[8000])
    contested = event("10:01:00.000", rid=2, ask_prices=[107000], ask_volumes=[100])
    rows = grid_for_symbol([floor, contested], DAY, (), slots=["10:00", "10:01"], gaps=[0, 0])
    assert [(r["state"], r["q"]) for r in rows] == [("FLOOR", 8000), ("CONTESTED", None)]
    assert rows[0]["ask1_v"] == 8000


def test_gap_uses_rejected_and_other_channel_messages(tmp_path):
    raw, out = tmp_path / "raw.db", tmp_path / "hct.db"
    from tests.v3_helpers import make_raw
    make_raw(raw, rows=[])
    heartbeat = [(f"{DAY} 10:0{i}:00.000", DAY, "TradeMessage", json.dumps({"_type":"TradeMessage","trading_time":f"2026/11/16 10:0{i}:00"})) for i in range(1, 4)]
    heartbeat.append((f"{DAY} 10:04:00.000", DAY, None, "{bad"))
    event_payload = json.loads(SAMPLE["payload"])
    event_payload["trading_time"] = "2026/11/16 10:00:00"
    event_payload = json.dumps(event_payload)
    with closing(sqlite3.connect(raw)) as conn, conn:
        conn.executemany("INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES (?,?,?,?)",
                         [(f"{DAY} 10:00:00.000", DAY, "QuoteMessage", event_payload), *heartbeat])
    clean(raw, out)
    config = {"grid": {"sessions": [["10:00", "10:06"]], "gap_silence_seconds": 90}}
    assert build_grid(out, raw, config) == 7
    with closing(sqlite3.connect(out)) as conn:
        rows = conn.execute("SELECT slot,q,gap FROM grid_states ORDER BY slot").fetchall()
        assert [gap for _, _, gap in rows] == [0, 0, 0, 0, 0, 1, 1]
        assert all(q == 5000 for _, q, _ in rows)
        assert conn.execute("SELECT value FROM data_quality WHERE metric='gap_slots'").fetchone()[0] == 2


@pytest.fixture(scope="module")
def mock_pipeline(tmp_path_factory):
    directory = tmp_path_factory.mktemp("stage3")
    raw, reference, out = directory / "raw.db", directory / "reference.db", directory / "hct.db"
    source = MockSource()
    assert source.write(raw) == 171
    first_hash = hashlib.sha256(raw.read_bytes()).digest()
    truth = raw.with_name("raw_ground_truth.csv").read_bytes()
    assert source.write(raw) == 171
    assert hashlib.sha256(raw.read_bytes()).digest() == first_hash
    assert raw.with_name("raw_ground_truth.csv").read_bytes() == truth
    subprocess.run([sys.executable, str(ROOT / "tools/gen_mock.py"), "--db", str(reference)],
                   check=True, capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    stats = clean(raw, out)
    count = build_grid(out, raw)
    return raw, reference, out, stats, count


def test_mock_exact_reference_messages_history_logs_and_golden(mock_pipeline):
    raw, reference, out, stats, count = mock_pipeline
    with closing(sqlite3.connect(raw)) as actual, closing(sqlite3.connect(reference)) as expected:
        for table in ("raw_messages", "collector_log", "master_snapshot", "daily_ohlc"):
            assert actual.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall() == expected.execute(
                f"SELECT * FROM {table} ORDER BY 1,2").fetchall()
        assert actual.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert stats == json.loads((ROOT / "fixtures/golden_mock.json").read_text(encoding="utf-8"))["stats"]
    assert count == 5 * 100 * 227
    assert raw.with_name("raw_ground_truth.csv").read_bytes() == reference.with_name("reference_ground_truth.csv").read_bytes()


def test_grid_rebuild_quality_and_mock_outage(mock_pipeline):
    raw, _, out, _, count = mock_pipeline
    with closing(sqlite3.connect(out)) as conn:
        before = conn.execute("SELECT * FROM grid_states ORDER BY trading_date,symbol,slot").fetchall()
        quality = conn.execute("SELECT * FROM data_quality ORDER BY trading_date,metric").fetchall()
        assert conn.execute("SELECT COUNT(*) FROM grid_states WHERE trading_date='2026-11-03' AND slot='10:22' AND gap=1").fetchone()[0] == 100
        assert conn.execute("SELECT COUNT(*) FROM grid_states WHERE trading_date='2026-11-03' AND slot='10:24' AND gap=1").fetchone()[0] == 0
    raw_hash = hashlib.sha256(raw.read_bytes()).digest()
    assert build_grid(out, raw) == count
    assert hashlib.sha256(raw.read_bytes()).digest() == raw_hash
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT * FROM grid_states ORDER BY trading_date,symbol,slot").fetchall() == before
        assert conn.execute("SELECT * FROM data_quality ORDER BY trading_date,metric").fetchall() == quality


def test_source_protocol_replay_and_rng_isolation():
    state = random.getstate()
    source = MockSource(days=["2026-11-02"], faults=False)
    iterator = source.messages()
    first = next(iterator)
    assert isinstance(first, RawMessage) and first.id == 1
    from hct.sources.base import Context
    ctx = Context({("2026-11-02",json.loads(first.payload)["symbol"]): {"ceiling":1000000,"floor":100,"ref_price":10000}}, {json.loads(first.payload)["symbol"]})
    assert source.to_book_event(first,ctx).symbol in {f"Z{a}{b}" for a in "ABCD" for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
    assert next(MockSource(days=["2026-11-02"], faults=False).messages()) == first
    assert random.getstate() == state


@pytest.mark.parametrize("sessions", [(("11:00", "10:00"),), (("09:00", "10:00"), ("10:00", "11:00"))])
def test_invalid_sessions(sessions):
    with pytest.raises(ValueError):
        minute_slots(sessions)


def test_configurable_silence_and_no_tzdata(monkeypatch):
    from hct import timeutil
    def unavailable(*args):
        raise timeutil.ZoneInfoNotFoundError()
    monkeypatch.setattr(timeutil, "ZoneInfo", unavailable)
    assert gap_flags(DAY, [f"{DAY} 09:59:00.000"], ["10:00"], 61) == [0]
    assert gap_flags(DAY, [f"{DAY} 09:59:00.000"], ["10:00"], 59) == [1]
    with pytest.raises(ValueError):
        gap_flags(DAY, [], ["10:00"], 0)


def test_grid_rollback_on_missing_raw_day(tmp_path):
    raw, out = tmp_path / "raw.db", tmp_path / "hct.db"
    init_db(raw, "raw")
    init_db(out)
    values = event()
    with closing(sqlite3.connect(out)) as conn, conn:
        conn.execute("INSERT INTO book_events VALUES (" + ",".join(["?"] * 20) + ")", tuple(values.values()))
        conn.execute("INSERT INTO grid_states(trading_date,symbol,slot,state) VALUES (?,?,?,?)", (DAY,"ZAA","10:00","CEIL"))
        conn.execute("INSERT INTO data_quality VALUES (?, 'gap_slots', 7)", (DAY,))
    with pytest.raises(ValueError, match="raw"):
        build_grid(out, raw)
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT state FROM grid_states").fetchone()[0] == "CEIL"
        assert conn.execute("SELECT value FROM data_quality WHERE metric='gap_slots'").fetchone()[0] == 7


def test_empty_grid_and_separate_databases(tmp_path):
    raw, out = tmp_path / "raw.db", tmp_path / "hct.db"
    init_db(raw, "raw")
    init_db(out)
    assert build_grid(out, raw) == 0
    with pytest.raises(ValueError):
        build_grid(raw, raw)


def test_seed_changes_output_and_faults_are_optional():
    first = next(MockSource(days=["2026-11-02"], faults=False).messages())
    other = next(MockSource(days=["2026-11-02"], seed=123, faults=False).messages())
    assert first != other
    with pytest.raises(ValueError):
        MockSource(days=[])


def test_mock_refuses_to_overwrite_unidentified_raw(tmp_path):
    path = init_db(tmp_path / "unknown.db", "raw")
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("INSERT INTO raw_messages(recv_ts,trading_day,payload) VALUES (?,?,?)", (f"{DAY} 10:00:00.000", DAY, "preserve"))
    with pytest.raises(ValueError, match="mock"):
        MockSource().write(path)
    with closing(sqlite3.connect(path)) as conn:
        assert conn.execute("SELECT payload FROM raw_messages").fetchone()[0] == "preserve"
