"""Read-only cached queries. File versions invalidate cache after a rebuild."""
from contextlib import closing
from pathlib import Path
import sqlite3
import json
import pandas as pd
import streamlit as st


def version(path):
    path = Path(path)
    return tuple((p.stat().st_mtime_ns, p.stat().st_size) if p.exists() else None
                 for p in (path, Path(str(path) + "-wal")))


@st.cache_data(ttl=10, show_spinner=False)
def read(path, sql, params=(), stamp=None):
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        conn.execute("PRAGMA query_only=ON")
        return pd.read_sql_query(sql, conn, params=params)


def table(path, name, *, where="", params=()):
    allowed = {"scores", "grid_states", "models", "eval_results", "data_quality", "book_events"}
    if name not in allowed:
        raise ValueError("Unsupported table")
    stamp = version(path)
    exists = read(str(path), "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,), stamp)
    if exists.empty:
        return pd.DataFrame()
    return read(str(path), f"SELECT * FROM {name}" + (" WHERE " + where if where else ""), params, stamp)


def session_dates(path):
    stamp = version(path)
    names = set(read(str(path), "SELECT name FROM sqlite_master WHERE type='table'", stamp=stamp)["name"])
    if "grid_states" not in names:
        return []
    return read(str(path), "SELECT DISTINCT trading_date FROM grid_states ORDER BY trading_date", stamp=stamp)["trading_date"].tolist()


def latest_event(path, day, cutoff=None):
    # ix_be(symbol,trading_date,event_ts) supports one index seek per symbol.
    # A day-only MAX otherwise scans millions of rows and blocks every chapter.
    bound=' AND b.event_ts<=?' if cutoff else ''
    frame = read(str(path), 'SELECT MAX((SELECT MAX(b.event_ts) FROM book_events b '
                 'WHERE b.symbol=s.symbol AND b.trading_date=?'+bound+')) AS event_ts FROM securities s',
                 (day,cutoff) if cutoff else (day,), version(path))
    return frame.iloc[0]["event_ts"] if not frame.empty else None


@st.cache_data(show_spinner=False)
def read_paired_csv(path, stamp):
    return pd.read_csv(path,encoding='utf-8-sig',float_precision='round_trip')


def saved_paired(path, evaluation, *, root=None):
    """Read an existing supplement, only when it matches this saved model/split.

    No bootstrap, training or DB writes. Never substitute another run's results.
    """
    models=table(path,'models')
    matching=[]
    for model in models.to_dict('records'):
        params=json.loads(model['params_json'])
        if params.get('evaluation')==evaluation:
            source=json.loads(model['config_json']).get('source')
            matching.append((model['model_id'],source))
    root=Path(root) if root is not None else Path(__file__).resolve().parents[2]/'out'
    found=[]
    for file in sorted(root.glob('official_real_*/supplement_paired_auc.csv')):
        try:
            frame=read_paired_csv(str(file),version(file))
            rows=frame.to_dict('records')
            if len(rows)!=3 or {r['baseline'] for r in rows}!={'raw_Q','imbalance3','logit_RTD'}:
                continue
            if not all((r['model_id'],r['source']) in matching
                    and r['train_days']==';'.join(evaluation['train_days'])
                    and r['test_days']==';'.join(evaluation['test_days'])
                    and r['n_events']==evaluation['n_test_obs']
                    and r['auc_s']==evaluation['models']['S']['auc']
                    and r['auc_baseline']==evaluation['models'][r['baseline']]['auc'] for r in rows):
                continue
            found.append(rows)
        except (OSError,ValueError,KeyError,pd.errors.ParserError):
            continue
    # Ambiguous saved supplements must not be silently selected by run/date.
    return found[0] if found and all(rows==found[0] for rows in found) else []
