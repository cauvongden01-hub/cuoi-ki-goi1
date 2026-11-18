from contextlib import closing
import json
import shutil
import sqlite3
import pytest
from hct.analytics.pipeline import score_database, read_inputs, compute_scores
from hct.data.clean import clean
from hct.finance.grid import build_grid


@pytest.mark.parametrize("operation", ["change", "delete"])
def test_future_raw_does_not_change_observation_score(demo_run, tmp_path, operation):
    raw, db = tmp_path / "raw.db", tmp_path / "hct.db"
    shutil.copy2(demo_run["raw"], raw)
    shutil.copy2(demo_run["db"], db)
    with closing(sqlite3.connect(db)) as conn:
        cfg = json.loads(conn.execute("SELECT config_json FROM models").fetchone()[0])
        query = "SELECT symbol,status,r,t,d,s,delta_s FROM scores WHERE trading_date='2026-11-05' AND slot='10:00' ORDER BY symbol"
        before = conn.execute(query).fetchall()
    with closing(sqlite3.connect(raw)) as conn, conn:
        from hct.data.events import event_timestamp
        future = [(rid,) for rid,payload in conn.execute("SELECT id,payload FROM raw_messages")
                  if (stamp := event_timestamp(payload)) is not None and stamp > "2026-11-05 10:00:00"]
        if operation == "delete":
            conn.executemany("DELETE FROM raw_messages WHERE id=?", future)
        else:
            conn.executemany("UPDATE raw_messages SET payload='{invalid' WHERE id=?", future)
    clean(raw, db, cfg)
    build_grid(db, raw, cfg)
    score_database(db, raw, cfg)
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute(query).fetchall() == before


def test_history_and_model_fit_exclude_future(demo_run):
    with closing(sqlite3.connect(demo_run["db"])) as conn:
        cfg = json.loads(conn.execute("SELECT config_json FROM models").fetchone()[0])
    grid, _, history = read_inputs(demo_run["db"], demo_run["raw"])
    rows, params, _, _ = compute_scores(grid, history, cfg)
    changed = [dict(r, volume=999999999) if r["trading_date"] >= "2026-11-05" else r for r in history]
    altered, new_params, _, _ = compute_scores(grid, changed, cfg)
    assert params == new_params
    assert [r for r in rows if r["trading_date"] == "2026-11-05"] == [r for r in altered if r["trading_date"] == "2026-11-05"]
