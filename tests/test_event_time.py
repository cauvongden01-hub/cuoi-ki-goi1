"""Regression tests for clock drift, session openings and close liveness."""
from contextlib import closing
from dataclasses import replace
import json
import shutil
import sqlite3
from hct.data.events import read_event_times
from hct.data.clean import clean
from hct.finance.grid import minute_slots, grid_for_symbol, gap_flags, build_grid
from hct.finance.features import features
from hct.analytics.pipeline import score_database, make_observations
from hct.analytics.evaluate import evaluate_database
from tests.v3_helpers import message, changed, make_raw
from tests.test_grid import event, DAY
from tests.test_v3_migration import inputs


def test_lunch_opening_no_gap_and_streak_survives():
    slots = minute_slots((("11:25", "11:30"), ("13:00", "13:05")))
    times = [f"{DAY} {slot}:00" for slot in slots if slot not in ("13:00", "13:01")]
    rows = grid_for_symbol([event("11:25:00")], DAY, times, slots=slots)
    assert [row["gap"] for row in rows] == [0] * len(slots)
    assert features(rows, 7, vbar=2000)["d"] == 7
    assert features(rows, 7, vbar=2000)["status"] == "OK"
    assert gap_flags(DAY, [], ["09:15", "09:16", "09:17", "13:00", "13:01", "13:02"]) == [0,0,1,0,0,1]


def test_event_time_and_receive_id_tie_break():
    first = event("10:00:00", rid=1)
    second = event("10:00:01", rid=2, bid_volumes=[9000,100,50])
    first["recv_ts"] = f"{DAY} 10:09:31.000"
    second["recv_ts"] = f"{DAY} 09:00:00.000"
    rows=grid_for_symbol([second,first],DAY,[],slots=["10:00","10:01"],gaps=[0,0])
    assert [r["q"] for r in rows] == [5000,9000]
    second["event_ts"]=first["event_ts"]
    assert grid_for_symbol([second,first],DAY,[],slots=["10:00"],gaps=[0])[0]["q"]==9000


def test_duplicate_quote_new_time_still_proves_close_liveness(tmp_path):
    first=message()
    last=replace(changed(trading_time="2026/11/16 14:45:22"),recv_ts=f"{DAY} 14:54:53.000")
    rows=[dict(recv_ts=r.recv_ts,trading_day=r.trading_day,channel=r.channel,payload=r.payload) for r in (first,last)]
    raw,out=make_raw(tmp_path/"raw.db",rows),tmp_path/"out.db"
    assert clean(raw,out)=={"accepted":1,"rejected:duplicate":1}
    times=read_event_times(raw)
    assert f"{DAY} 14:45:22" in times[DAY]
    with closing(sqlite3.connect(out)) as conn:
        conn.row_factory=sqlite3.Row
        events=[dict(row) for row in conn.execute("SELECT * FROM book_events")]
    sample,_,sequences,slots=inputs("10:00:01")
    assert make_observations(sample,events,sequences,slots,event_times=times)[0]["y"]==1


def test_only_valid_trading_time_counts_for_liveness(tmp_path):
    payloads=["{bad", json.dumps({"_type":"dict"}),
              json.dumps({"_type":"MarketFlagMessage","trading_time":"2026/11/16 14:45:10","flag":"C"})]
    rows=[dict(recv_ts=f"{DAY} 23:59:59.000",trading_day=DAY,channel=None,payload=p) for p in payloads]
    raw=make_raw(tmp_path/"raw.db",rows)
    assert read_event_times(raw)=={DAY:[f"{DAY} 14:45:10"]}


def test_clock_offset_does_not_change_scores_or_labels(demo_run,tmp_path):
    raw,db=tmp_path/"raw.db",tmp_path/"hct.db"
    shutil.copy2(demo_run["raw"],raw)
    shutil.copy2(demo_run["db"],db)
    query="SELECT * FROM scores ORDER BY trading_date,symbol,slot"
    with closing(sqlite3.connect(db)) as conn:
        cfg=json.loads(conn.execute("SELECT config_json FROM models").fetchone()[0])
        before=conn.execute(query).fetchall()
        labels=conn.execute("SELECT * FROM observations ORDER BY trading_date,symbol,slot").fetchall()
    with closing(sqlite3.connect(raw)) as conn,conn:
        conn.execute("UPDATE raw_messages SET recv_ts=strftime('%Y-%m-%d %H:%M:%f',recv_ts,'+571 seconds')")
    clean(raw,db,cfg)
    build_grid(db,raw,cfg)
    score_database(db,raw,cfg)
    evaluate_database(db,raw,include_sensitivity=False)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute(query).fetchall()==before
        assert conn.execute("SELECT * FROM observations ORDER BY trading_date,symbol,slot").fetchall()==labels
        offset=conn.execute("SELECT value FROM data_quality WHERE metric='clock_offset_median' LIMIT 1").fetchone()[0]
        assert 571 <= offset < 572
