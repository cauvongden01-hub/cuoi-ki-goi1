"""v3 schema rebuild and explicit label rules, without real data or SDK."""
from contextlib import closing
import sqlite3
import pytest
from hct.analytics.pipeline import make_observations
from hct.config import load_config
from hct.db import init_db


@pytest.mark.parametrize("legacy_column", ["last_price", "exch_time"])
def test_legacy_derived_schema_rebuilt_and_raw_protected(tmp_path, legacy_column):
    path = tmp_path / "old.db"
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute(f"CREATE TABLE book_events(raw_id INTEGER, {legacy_column} INTEGER)")
        conn.execute("INSERT INTO book_events VALUES (1,100)")
        conn.execute("CREATE TABLE daily_prices(symbol TEXT)")
    init_db(path)
    init_db(path)
    with closing(sqlite3.connect(path)) as conn:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(book_events)")}
        assert len(columns) == 20
        assert "event_ts" in columns and "exch_time" not in columns
        assert not columns.intersection({"last_price", "total_vol", "trading_session", "trading_status"})
        assert conn.execute("SELECT COUNT(*) FROM book_events").fetchone()[0] == 0
        assert conn.execute("SELECT name FROM sqlite_master WHERE name='daily_prices'").fetchone() is None
        assert "label_source" in {r[1] for r in conn.execute("PRAGMA table_info(observations)")}
    raw = init_db(tmp_path / "raw.db", "raw")
    with pytest.raises(ValueError, match="raw"):
        init_db(raw)


def inputs(stamp):
    day = "2026-11-16"
    row = dict(trading_date=day, symbol="ZAA", slot="10:00", index=0, status="OK", side="CEIL",
               q=5000, r=2.5, t=0.0, d=10, s=50)
    event = dict(trading_date=day, symbol="ZAA", raw_id=1, event_ts=f"{day} {stamp}", recv_ts=f"{day} 23:59:59.000", ceiling=107000, floor=93000)
    for side in ("bid", "ask"):
        for level in range(1, 4):
            event[f"{side}{level}_p"] = 107000 if side == "bid" else None
            event[f"{side}{level}_v"] = 5000 if side == "bid" else None
    sequence = {"bid1_v":5000,"bid2_v":100,"bid3_v":50}
    return [row], [event], {(day,"ZAA"):[sequence]}, ["10:00"]


def test_label_locf_at_cutoff_and_market_liveness():
    assert make_observations(*inputs("10:00:00")) == []
    times={"2026-11-16":["2026-11-16 14:45:22"]}
    obs=make_observations(*inputs("10:00:00"),event_times=times)
    assert len(obs)==1 and obs[0]["label_source"]=="stream" and obs[0]["y"]==1
    assert make_observations(*inputs("14:45:31"),event_times=times)==[]
    assert make_observations(*inputs("14:44:00"))==[]
    assert len(make_observations(*inputs("14:44:01")))==1
    assert len(make_observations(*inputs("14:45:30")))==1
    assert make_observations(*inputs("14:44:01"),label={"state_at":"14:44:00"})==[]


def test_rest_fallback_remains_disabled_without_decision():
    assert load_config()["label"]["fallback_rest"] is False
    with pytest.raises(ValueError, match="DEC-1"):
        make_observations(*inputs("14:44:59"), label={"fallback_rest":True})
