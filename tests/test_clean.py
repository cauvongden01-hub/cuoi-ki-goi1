"""AC-2: every v3 fixture row plus ordering, context and normalization edges."""
from contextlib import closing
from dataclasses import replace
import json
import os
import sqlite3
import subprocess
import sys
import pytest
from hct.data.clean import MessageCleaner, clean
from hct.sources.base import BookEvent, Reject, Skip
from tests.v3_helpers import ROOT, RAW_ROWS, EXPECTED, DATA, context, message, changed, make_raw, snapshot

@pytest.fixture
def cleaned(tmp_path):
    raw, out = make_raw(tmp_path / "raw.db"), tmp_path / "hct.db"
    return raw, out, clean(raw, out)

def parse(raw=None, ctx=None):
    return MessageCleaner().to_book_event(raw or message(), ctx or context())

@pytest.mark.parametrize("expected", EXPECTED, ids=lambda row: row["label"])
def test_fixture_each_line(cleaned, expected):
    _, out, _ = cleaned
    with closing(sqlite3.connect(out)) as conn:
        conn.row_factory = sqlite3.Row
        event = conn.execute("SELECT * FROM book_events WHERE raw_id=?", (expected["line"],)).fetchone()
        rejected = conn.execute("SELECT * FROM rejected_messages WHERE raw_id=?", (expected["line"],)).fetchone()
        outcome = expected["expect"]
        if outcome == "accepted":
            assert event is not None and rejected is None
            if expected["label"] == "short_levels":
                assert event["bid2_p"] is None and event["ask3_v"] is None
        elif outcome.startswith("rejected:"):
            assert event is None and rejected["reason"] == outcome.split(":")[1]
        else:
            assert event is None and rejected is None

def test_canonical_fields_and_context_tables(cleaned):
    _, out, _ = cleaned
    with closing(sqlite3.connect(out)) as conn:
        conn.row_factory = sqlite3.Row
        event = dict(conn.execute("SELECT * FROM book_events WHERE raw_id=1").fetchone())
        assert event == dict(raw_id=1,symbol="ZAA",trading_date="2026-11-16",recv_ts="2026-11-16 10:00:01.250",
                             event_ts="2026-11-16 10:00:01",ceiling=107000,floor=93000,ref=100000,
                             bid1_p=107000,bid1_v=5000,bid2_p=106900,bid2_v=100,bid3_p=106800,bid3_v=50,
                             ask1_p=None,ask1_v=None,ask2_p=None,ask2_v=None,ask3_p=None,ask3_v=None)
        assert conn.execute("SELECT COUNT(*) FROM securities").fetchone()[0] == len(DATA["universe"])
        assert conn.execute("SELECT volume FROM daily_volume WHERE symbol='ZAA'").fetchone()[0] == 1000

def test_idempotence_raw_unchanged_and_quality_ownership(cleaned):
    raw, out, stats = cleaned
    raw_tables = ["raw_messages","collector_log","master_snapshot","daily_ohlc"]
    before_raw = snapshot(raw, raw_tables)
    with closing(sqlite3.connect(out)) as conn, conn:
        conn.execute("INSERT INTO data_quality VALUES ('2026-11-16','gap_slots',7)")
    tables = ["book_events","rejected_messages","data_quality","securities","daily_volume","reference_prices"]
    before = snapshot(out, tables)
    assert clean(raw, out) == stats
    assert snapshot(out, tables) == before
    assert snapshot(raw, raw_tables) == before_raw
    counts = {m:v for _,m,v in before["data_quality"]}
    assert counts["raw_total"] == 14 and counts["accepted"] == 4 and counts["symbols_seen"] == 3
    assert counts["raw_total"] == counts["accepted"] + counts["skipped:other_channel"] + sum(
        v for k,v in counts.items() if k.startswith("rejected:"))

@pytest.mark.parametrize("transform", [str.lower,str.upper,str.swapcase])
def test_case_insensitive_fields(transform):
    payload = {transform(k): v for k,v in json.loads(message().payload).items()}
    ctx = context()
    ctx.master = {key: {k.casefold():v for k,v in value.items()} for key,value in ctx.master.items()}
    event = parse(replace(message(), payload=json.dumps(payload)), ctx)
    assert isinstance(event,BookEvent) and event.bids[0] == (107000,5000)

@pytest.mark.parametrize("payload", ["{", '"unterminated'])
def test_bad_json(payload):
    assert parse(replace(message(),payload=payload)).reason == "bad_json"

@pytest.mark.parametrize("payload", ["[]","null",'{"_type":"TradeMessage"}','{"_type":"MarketFlagMessage"}','{"method":"subscribe"}','{"DataType":"X","Content":{}}'])
def test_non_quote_skipped(payload):
    assert isinstance(parse(replace(message(),payload=payload)),Skip)

@pytest.mark.parametrize("fields,reason", [
    ({"symbol":""},"missing_symbol"),({"symbol":"CZZ2601"},"not_in_scope"),
    ({"symbol":"ZAC"},"missing_reference_prices"),
    ({"symbol":"ZAD","bid_volumes":[-1]},"price_order"),
    ({"ask_volumes":[0,0,-.1],"trading_time":"bad"},"negative_volume"),
    ({"trading_time":"bad"},"stale_date"),({"trading_time":"2026/11/16 99:99:99"},"stale_date"),
    ({"trading_time":"2026/11/15 10:00:00"},"stale_date"),
])
def test_reasons_and_priority(fields, reason):
    assert parse(changed(**fields)).reason == reason

@pytest.mark.parametrize("value",[0,"",None,"ATO","ATC","nan","inf","oops"])
def test_null_levels(value):
    event = parse(changed(bid_prices=[value],bid_volumes=[5000],ask_volumes=[value]))
    assert isinstance(event,BookEvent)
    assert event.bids[0][0] is None and event.bids[1] == (None,None) and event.asks[0][1] is None

def test_only_first_three_levels_used():
    event = parse(changed(bid_volumes=[5000,100,50,-99]*3))
    assert isinstance(event,BookEvent) and len(event.bids)==3

def test_raw_day_is_date_authority_not_recv_date():
    assert parse(replace(message(),trading_day="2026-11-15")).reason == "missing_reference_prices"
    assert isinstance(parse(replace(message(),recv_ts="2026-11-17 00:00:01.000")),BookEvent)

def test_previous_accepted_only_and_config_switch(tmp_path):
    adapter, ctx = MessageCleaner(), context()
    assert isinstance(adapter.to_book_event(message(),ctx),BookEvent)
    assert adapter.to_book_event(message(1),ctx).reason == "duplicate"
    assert isinstance(adapter.to_book_event(message(2),ctx),BookEvent)
    assert adapter.to_book_event(message(3),ctx).reason == "out_of_order"
    assert adapter.to_book_event(message(2),ctx).reason == "duplicate"
    raw = make_raw(tmp_path/"raw.db", RAW_ROWS[:4])
    assert clean(raw,tmp_path/"out.db",{"cleaning":{"reject_out_of_order":False}}) == {"accepted":3,"rejected:duplicate":1}

def test_duplicate_ignores_levels_four_to_ten_and_extra_fields():
    adapter, ctx = MessageCleaner(),context()
    adapter.to_book_event(message(),ctx)
    raw = changed(bid_volumes=[5000,100,50,999,999],price=12345,quantity=999)
    assert adapter.to_book_event(raw,ctx).reason == "duplicate"

def test_empty_universe_never_regex_fallback():
    ctx = context()
    ctx.universe.clear()
    assert parse(ctx=ctx).reason == "not_in_scope"

def test_latest_hose_master_and_slash_history(tmp_path):
    raw,out = make_raw(tmp_path/"raw.db", RAW_ROWS[:1]),tmp_path/"out.db"
    with closing(sqlite3.connect(raw)) as conn, conn:
        newer = dict(DATA["master"][0],ceiling=108000)
        conn.execute("INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES (?,?,?,?)",
                     ("2026-11-16 09:30:00.000","2026-11-16","ZAA",json.dumps(newer)))
        older = dict(newer,ceiling=109000)
        conn.execute("INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES (?,?,?,?)",
                     ("2026-11-16 09:00:00.000","2026-11-16","ZAA",json.dumps(older)))
        wrong_board = dict(newer,board="HNX",ceiling=199000)
        conn.execute("INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES (?,?,?,?)",
                     ("2026-11-16 10:00:00.000","2026-11-16","ZAA",json.dumps(wrong_board)))
        conn.execute("UPDATE daily_ohlc SET trading_date='2026/11/13'")
    clean(raw,out)
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT ceiling FROM book_events").fetchone()[0] == 109000
        assert conn.execute("SELECT trading_date FROM daily_volume LIMIT 1").fetchone()[0] == "2026-11-13"

def test_clock_offset_is_diagnostic(tmp_path):
    from datetime import timedelta
    from hct.timeutil import parse_ts,format_ts
    rows = [dict(row,recv_ts=format_ts(parse_ts(row["recv_ts"])+timedelta(seconds=571))) for row in RAW_ROWS[:3]]
    raw,out=make_raw(tmp_path/"raw.db",rows),tmp_path/"out.db"
    clean(raw,out)
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT value FROM data_quality WHERE metric='clock_offset_median'").fetchone()[0] == pytest.approx(571.25)
        assert conn.execute("SELECT event_ts FROM book_events WHERE raw_id=1").fetchone()[0] == "2026-11-16 10:00:01"
    ctx=context()
    ctx.master[("2026-11-16","ZAA")]["ceiling"]=120000
    assert "band_unexpected" in parse(ctx=ctx).warnings


def test_transaction_rollback(cleaned):
    raw,out,_=cleaned
    tables=["book_events","rejected_messages","data_quality","reference_prices","daily_volume"]
    before=snapshot(out,tables)
    class FailingSource(MessageCleaner):
        def to_book_event(self, raw, ctx):
            if raw.id==3: raise RuntimeError("injected")
            return super().to_book_event(raw,ctx)
    with pytest.raises(RuntimeError): clean(raw,out,source=FailingSource())
    assert snapshot(out,tables)==before

def test_order_and_input_paths(tmp_path):
    raw=make_raw(tmp_path/"raw.db",list(reversed(RAW_ROWS[:3])))
    assert clean(raw,tmp_path/"out.db")=={"accepted":1,"rejected:out_of_order":2}
    with pytest.raises(ValueError): clean(raw,raw)
    with pytest.raises(sqlite3.OperationalError): clean(tmp_path/"missing.db",tmp_path/"new.db")
    assert not (tmp_path/"new.db").exists()

def test_removed_input_days_remove_quality(cleaned):
    raw,out,_=cleaned
    with closing(sqlite3.connect(raw)) as conn,conn: conn.execute("DELETE FROM raw_messages")
    assert clean(raw,out)=={}
    assert snapshot(out,["book_events","rejected_messages","data_quality"]) == {
        "book_events":[],"rejected_messages":[],"data_quality":[]}

def test_golden_mock_cleaning_counts(tmp_path):
    raw,out=tmp_path/"raw.db",tmp_path/"out.db"
    subprocess.run([sys.executable,str(ROOT/"tools/gen_mock.py"),"--db",str(raw)],check=True,capture_output=True,encoding="utf-8",env={**os.environ,"PYTHONUTF8":"1"})
    expected=json.loads((ROOT/"fixtures/golden_mock.json").read_text(encoding="utf-8"))["stats"]
    assert clean(raw,out)==expected
    with closing(sqlite3.connect(out)) as conn:
        assert conn.execute("SELECT DISTINCT source FROM daily_volume").fetchall()==[("mock",)]
        assert conn.execute("SELECT COUNT(*) FROM book_events").fetchone()[0]==69932
        assert conn.execute("SELECT COUNT(*) FROM rejected_messages WHERE reason='not_in_scope'").fetchone()[0]==152
