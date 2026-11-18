"""Offline v3 SQLite schemas, plus rebuild of legacy derived databases."""
from pathlib import Path
import sqlite3

RAW_SCHEMA = 'CREATE TABLE IF NOT EXISTS raw_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, channel TEXT, payload TEXT NOT NULL);\nCREATE INDEX IF NOT EXISTS ix_raw_day ON raw_messages(trading_day,recv_ts);\nCREATE TABLE IF NOT EXISTS collector_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, level TEXT, event TEXT, detail TEXT);\nCREATE TABLE IF NOT EXISTS master_snapshot(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, symbol TEXT, payload TEXT NOT NULL);\nCREATE TABLE IF NOT EXISTS daily_ohlc(trading_date TEXT, symbol TEXT, open INT, high INT, low INT, close INT, volume INT, value REAL, PRIMARY KEY(trading_date,symbol));\n'
HCT_SCHEMA = "CREATE TABLE IF NOT EXISTS securities(symbol TEXT PRIMARY KEY, board TEXT, loaded_at TEXT);\nCREATE TABLE IF NOT EXISTS daily_volume(trading_date TEXT, symbol TEXT, volume INTEGER, close INTEGER, source TEXT, PRIMARY KEY(trading_date, symbol));\nCREATE TABLE IF NOT EXISTS reference_prices(trading_date TEXT, symbol TEXT, ceiling INTEGER, floor INTEGER, ref INTEGER, PRIMARY KEY(trading_date, symbol));\nCREATE TABLE IF NOT EXISTS book_events(raw_id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, trading_date TEXT NOT NULL, event_ts TEXT NOT NULL, recv_ts TEXT,\n  ceiling INTEGER NOT NULL, floor INTEGER NOT NULL, ref INTEGER NOT NULL,\n  bid1_p INTEGER, bid1_v INTEGER, bid2_p INTEGER, bid2_v INTEGER, bid3_p INTEGER, bid3_v INTEGER,\n  ask1_p INTEGER, ask1_v INTEGER, ask2_p INTEGER, ask2_v INTEGER, ask3_p INTEGER, ask3_v INTEGER);\nCREATE INDEX IF NOT EXISTS ix_be ON book_events(symbol, trading_date, event_ts);\nCREATE TABLE IF NOT EXISTS rejected_messages(raw_id INTEGER PRIMARY KEY, reason TEXT NOT NULL, detail TEXT);\nCREATE TABLE IF NOT EXISTS grid_states(trading_date TEXT, symbol TEXT, slot TEXT, state TEXT, q INTEGER, gap INTEGER,\n  bid1_v INTEGER, bid2_v INTEGER, bid3_v INTEGER, ask1_v INTEGER, ask2_v INTEGER, ask3_v INTEGER,\n  PRIMARY KEY(trading_date, symbol, slot));                -- state ∈ CEIL|FLOOR|CONTESTED|NONE\nCREATE TABLE IF NOT EXISTS scores(trading_date TEXT, symbol TEXT, slot TEXT, side TEXT, status TEXT, q INTEGER, r REAL, t REAL, d INTEGER,\n  f_r REAL, f_t REAL, f_d REAL, s REAL, band TEXT, delta_s REAL, alert INTEGER, model_id TEXT,\n  PRIMARY KEY(trading_date, symbol, slot));                -- status = OK | NOT_SCORED_<GAP|CONTESTED|YOUNG|NO_HISTORY>\nCREATE TABLE IF NOT EXISTS models(model_id TEXT PRIMARY KEY, created_at TEXT, config_json TEXT, train_days TEXT, params_json TEXT);\nCREATE TABLE IF NOT EXISTS observations(trading_date TEXT, symbol TEXT, slot TEXT, side TEXT, q INTEGER, r REAL, t REAL, d INTEGER, s REAL,\n  imb3 REAL, y INTEGER, final_state TEXT, label_source TEXT, PRIMARY KEY(trading_date, symbol, slot));\nCREATE TABLE IF NOT EXISTS eval_results(model_id TEXT, scope TEXT, name TEXT, metric TEXT, value REAL, ci_low REAL, ci_high REAL,\n  n_events INTEGER, n_clusters INTEGER, note TEXT);        -- value NULL + note='chua_ket_luan'|'khong_tinh_duoc' khi cần\nCREATE TABLE IF NOT EXISTS data_quality(trading_date TEXT, metric TEXT, value REAL, PRIMARY KEY(trading_date, metric));\n"

def init_db(path, kind="hct"):
    if kind not in ("raw", "hct"):
        raise ValueError("Database kind must be raw or hct")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        if kind == "hct":
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if "raw_messages" in tables:
                raise ValueError("Refusing to initialize derived schema in a raw database")
            columns = {r[1] for r in conn.execute("PRAGMA table_info(book_events)")}
            if columns and "event_ts" not in columns:
                # All these tables are derived and rebuildable, never raw input.
                legacy = ("securities", "daily_prices", "reference_prices", "daily_volume", "book_events",
                          "rejected_messages", "grid_states", "scores", "models", "observations", "eval_results", "data_quality")
                drops = "".join(f"DROP TABLE IF EXISTS {table};" for table in legacy)
                conn.executescript("BEGIN IMMEDIATE;" + drops + HCT_SCHEMA + "COMMIT;")
            else:
                conn.executescript(HCT_SCHEMA)
        else:
            conn.executescript(RAW_SCHEMA)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return path
