"""Synthetic QuoteMessage/context helpers; never touch real data or secrets."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime
import copy
import json
from pathlib import Path
import sqlite3
from hct.db import init_db
from hct.sources.base import RawMessage, Context

ROOT = Path(__file__).resolve().parents[1]
RAW_ROWS = [json.loads(line) for line in (ROOT / "fixtures/raw_sample.jsonl").read_text(encoding="utf-8").splitlines()]
EXPECTED = json.loads((ROOT / "fixtures/expected_clean.json").read_text(encoding="utf-8"))
DATA = json.loads((ROOT / "fixtures/raw_sample_context.json").read_text(encoding="utf-8"))

def context():
    return Context({(row["trading_date"].replace("/", "-"), row["symbol"]):
                    {k.casefold(): v for k, v in row.items()} for row in copy.deepcopy(DATA["master"])},
                   set(DATA["universe"]))

def message(index=0, **changes):
    return RawMessage(index + 1, **(RAW_ROWS[index] | changes))

def changed(raw=None, **fields):
    raw = raw or message()
    content = json.loads(raw.payload)
    content.update(fields)
    return replace(raw, payload=json.dumps(content))

def make_raw(path, rows=RAW_ROWS, master=None, universe=None):
    init_db(path, "raw")
    master = DATA["master"] if master is None else master
    universe = DATA["universe"] if universe is None else universe
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executemany("INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES (?,?,?,?)",
                         [(r["recv_ts"], r["trading_day"], r["channel"], r["payload"]) for r in rows])
        for item in master:
            day = item["trading_date"].replace("/", "-")
            conn.execute("INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES (?,?,?,?)",
                         (day + " 08:30:00.000", day, item["symbol"], json.dumps(item)))
        for symbol in universe:
            conn.execute("INSERT INTO daily_ohlc VALUES (?,?,?,?,?,?,?,?)",
                         ("2026-11-13", symbol, 100000,100000,100000,100000,1000,0))
    return path

def snapshot(path, tables):
    with closing(sqlite3.connect(path)) as conn:
        return {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1,2").fetchall() for table in tables}
