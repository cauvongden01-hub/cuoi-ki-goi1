"""Derived scoring and observations, independent of the simulated wire format."""
from collections import defaultdict
from contextlib import closing
from copy import deepcopy
import hashlib
import json
import logging
from pathlib import Path
import sqlite3
import numpy as np
from datetime import datetime, timedelta
from hct.timeutil import parse_ts
from hct.data.events import read_event_times
from hct.data.provenance import raw_source

from hct.config import load_config
from hct.finance.book import book_state
from hct.finance.features import features, average_volume, imbalance3
from hct.finance.scoring import score, band_of
from .models import fit_ecdfs, transform_ecdf, fit_calibrator, METHODS
from .split import split_days


def read_inputs(db, raw):
    with closing(sqlite3.connect(Path(db))) as conn:
        conn.row_factory = sqlite3.Row
        grid = [dict(row) for row in conn.execute("SELECT * FROM grid_states ORDER BY trading_date,symbol,slot")]
        events = [dict(row) for row in conn.execute("SELECT * FROM book_events ORDER BY event_ts,raw_id")]
        history = [dict(row) for row in conn.execute("SELECT * FROM daily_volume ORDER BY trading_date,symbol")]
    if raw is not None:
        provenance = raw_source(raw)
        history = [{**row, "source": provenance} for row in history]
        with closing(sqlite3.connect(Path(raw).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='daily_ohlc'").fetchone():
                # Derived history takes precedence; both files are supported.
                combined = {(row["trading_date"].replace("/", "-"), row["symbol"]):
                            {"trading_date": row["trading_date"].replace("/", "-"), "symbol": row["symbol"],
                             "volume": row["volume"], "close": row["close"], "source": provenance}
                            for row in conn.execute("SELECT * FROM daily_ohlc")}
                combined.update({(row["trading_date"], row["symbol"]): row for row in history})
                history = list(combined.values())
    return grid, events, history


def compute_scores(grid, history, cfg, *, frozen=None):
    sequences, by_symbol = defaultdict(list), defaultdict(list)
    for row in grid:
        sequences[(row["trading_date"], row["symbol"])].append(row)
    for row in history:
        by_symbol[row["symbol"]].append(row)
    days = sorted({day for day, _ in sequences})
    validation = cfg["validation"]
    train, test = (split_days(days, validation["n_train_days"], validation["n_test_days"])
                   if frozen is None else (frozen["train_days"], frozen["test_days"]))
    options = cfg["features"]
    window = options["w_minutes"]
    rows, no_history = [], defaultdict(set)
    for (day, symbol), sequence in sorted(sequences.items()):
        sequence.sort(key=lambda row: row["slot"])
        vbar = average_volume(by_symbol[symbol], day, options["vbar_days"], options["vbar_min_days"])
        for index, slot in enumerate(sequence):
            values = features(sequence, index, window, vbar)
            if values["status"] == "NOT_SCORED_NOT_AT_LIMIT":
                continue
            row = {"trading_date": day, "symbol": symbol, "slot": slot["slot"], "index": index,
                   "side": slot["state"] if slot["state"] in ("CEIL", "FLOOR") else None,
                   "q": slot["q"], "r": None, "t": None, "d": None, "s": None,
                   "f_r": None, "f_t": None, "f_d": None, "band": None,
                   "delta_s": None, "alert": 0, **values}
            if row["status"] == "NOT_SCORED_NO_HISTORY":
                no_history[day].add(symbol)
            rows.append(row)
    ecdfs = fit_ecdfs(rows, train) if frozen is None else frozen["ecdfs"]
    for row in rows:
        if row["status"] == "OK":
            if row["side"] not in ecdfs:
                row["status"] = "NOT_SCORED_NO_MODEL"
                continue
            fs = [transform_ecdf(ecdfs[row["side"]][key], row[key]) for key in ("r", "t", "d")]
            row.update(zip(("f_r", "f_t", "f_d"), fs))
            row["s"] = score(*fs, weights=cfg["model"]["weights"])
    indexed = {(r["trading_date"], r["symbol"], r["index"]): r for r in rows}
    for row in rows:
        previous = indexed.get((row["trading_date"], row["symbol"], row["index"] - window))
        if (row["s"] is not None and previous and previous["s"] is not None
                and row["side"] == previous["side"] and row["d"] >= window):
            row["delta_s"] = row["s"] - previous["s"]
    train_scores = [r["s"] for r in rows if r["trading_date"] in train and r["s"] is not None]
    deltas = [r["delta_s"] for r in rows if r["trading_date"] in train and r["delta_s"] is not None]
    if frozen is None:
        low, high = (map(float, np.percentile(train_scores, cfg["model"]["band_percentiles"])) if train_scores else (None, None))
        threshold = float(np.percentile(deltas, cfg["model"]["alert_percentile"])) if deltas else None
    else:
        low, high, threshold = frozen["q33"], frozen["q67"], frozen["dS_p10"]
    for row in rows:
        if row["s"] is not None:
            row["band"] = band_of(row["s"], low, high)
        row["alert"] = int(threshold is not None and row["delta_s"] is not None and row["delta_s"] <= threshold)
    params = {"ecdfs": ecdfs, "q33": low, "q67": high, "dS_p10": threshold,
              "train_days": train, "test_days": test}
    return rows, params, sequences, no_history


def label_cutoff(options):
    if options.get("fallback_rest", False):
        raise ValueError("DEC-1 chưa được duyệt; không bật nhãn dự phòng REST")
    value = options.get("state_at", "14:45:30")
    return datetime.strptime(value, "%H:%M:%S").strftime("%H:%M:%S")


def final_label_events(events, options=None, event_times=None):
    """LOCF at cutoff, requiring market-wide exchange-time liveness."""
    cutoff = label_cutoff(options or {})
    if event_times is None:
        event_times = defaultdict(list)
        for event in events:
            event_times[event["trading_date"]].append(event["event_ts"])
    alive = set()
    for day, times in event_times.items():
        end = parse_ts(f"{day} {cutoff}")
        start = end - timedelta(seconds=90)
        if any(start < parse_ts(stamp) <= end for stamp in times):
            alive.add(day)
    final = {}
    for event in sorted(events, key=lambda e: (e["event_ts"], e["raw_id"])):
        if event["trading_date"] in alive and event["event_ts"][11:] <= cutoff:
            final[(event["trading_date"], event["symbol"])] = event
    return final


def event_state(event):
    sides = [[(event[f"{side}{k}_p"], event[f"{side}{k}_v"]) for k in range(1, 4)] for side in ("bid", "ask")]
    return book_state(event["ceiling"], event["floor"], *sides)[0]


def make_observations(rows, events, sequences, slots, label=None, event_times=None):
    final = final_label_events(events, label, event_times)
    observations = []
    for row in rows:
        if row["status"] != "OK" or row["s"] is None or row["slot"] not in slots:
            continue
        end = final.get((row["trading_date"], row["symbol"]))
        if not end:
            continue
        final_state = event_state(end)
        slot = sequences[(row["trading_date"], row["symbol"])][row["index"]]
        side = "bid" if row["side"] == "CEIL" else "ask"
        observations.append({**{k: row[k] for k in ("trading_date", "symbol", "slot", "side", "q", "r", "t", "d", "s")},
                             "imb3": imbalance3([slot[f"{side}{k}_v"] for k in range(1, 4)]),
                             "y": int(final_state == row["side"]), "final_state": final_state, "label_source": "stream"})
    return observations


def score_database(db, raw=None, config=None, *, frozen_model=None):
    cfg = deepcopy(load_config() if config is None else config)
    raw = raw if raw is not None else cfg["paths"]["raw_db"]
    cfg["source"] = raw_source(raw)
    saved = None
    saved_results = []
    if frozen_model is not None:
        with closing(sqlite3.connect(Path(frozen_model).resolve().as_uri()+'?mode=ro',uri=True)) as reference:
            reference.row_factory=sqlite3.Row
            saved=reference.execute('SELECT * FROM models ORDER BY model_id LIMIT 1').fetchone()
            if saved is None:
                raise ValueError('Thiếu mô hình đã fit')
            original_cfg=json.loads(saved['config_json'])
            frozen=json.loads(saved['params_json'])
            if original_cfg.get('source')!=cfg['source'] or any(original_cfg[k]!=cfg[k] for k in ('grid','features','model','label','cleaning','validation')):
                raise ValueError('Nguồn/cấu hình khác mô hình đã fit; không tự thay tham số')
            expected=[dict(row) for row in reference.execute('SELECT * FROM observations ORDER BY trading_date,symbol,slot')]
            saved_results=reference.execute('SELECT * FROM eval_results ORDER BY rowid').fetchall()
            expected_scores=[tuple(row) for row in reference.execute('SELECT * FROM scores ORDER BY trading_date,symbol,slot')]
    grid, events, history = read_inputs(db, raw)
    rows, params, sequences, no_history = compute_scores(grid, history, cfg, frozen=frozen if saved is not None else None)
    event_times = read_event_times(raw)
    observations = make_observations(rows, events, sequences, cfg["model"]["observation_slots"], cfg.get("label"), event_times)
    if saved is not None:
        ordered=sorted(observations,key=lambda row:(row['trading_date'],row['symbol'],row['slot']))
        if ordered!=expected:
            raise ValueError('Quan sát khác kiểm chứng đã chốt; dừng, không thay kết quả chính')
        params=frozen
        model_id=saved['model_id']
    else:
        training = [row for row in observations if row["trading_date"] in params["train_days"]]
        params["calibrators"] = {method: fit_calibrator(training, method) for method in METHODS}
        fingerprint = json.dumps({"config": cfg, "params": params}, sort_keys=True, ensure_ascii=False)
        model_id = cfg["source"] + "-" + hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:16]
    columns = ("trading_date", "symbol", "slot", "side", "status", "q", "r", "t", "d", "f_r", "f_t", "f_d", "s", "band", "delta_s", "alert")
    scored=[tuple(row[k] for k in columns)+(model_id,) for row in rows]
    if saved is not None and sorted(scored,key=lambda row:row[:3])!=expected_scores:
        raise ValueError('Điểm từng phút khác kiểm chứng đã chốt; dừng, không thay kết quả chính')
    with closing(sqlite3.connect(Path(db))) as conn, conn:
        conn.execute("UPDATE daily_volume SET source=?", (cfg["source"],))
        for table in ("scores", "observations", "eval_results", "models"):
            conn.execute(f"DELETE FROM {table}")
        conn.executemany("INSERT INTO scores VALUES (" + ",".join(["?"] * 17) + ")",
                         scored)
        if saved is not None:
            conn.execute('INSERT INTO models VALUES (?,?,?,?,?)',tuple(saved))
            conn.executemany('INSERT INTO eval_results VALUES (?,?,?,?,?,?,?,?,?,?)',saved_results)
            keys=('trading_date','symbol','slot','side','q','r','t','d','s','imb3','y','final_state','label_source')
            conn.executemany('INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                             [tuple(row[k] for k in keys) for row in observations])
        else:
            conn.execute("INSERT INTO models VALUES (?,?,?,?,?)", (model_id, max(e["event_ts"] for e in events),
                     json.dumps(cfg, ensure_ascii=False, sort_keys=True), json.dumps(params["train_days"]),
                     json.dumps(params, ensure_ascii=False, sort_keys=True)))
        conn.execute("DELETE FROM data_quality WHERE metric IN ('symbols_no_history','source_mock','rest_close_agreement')")
        closes = {(r["trading_date"], r["symbol"]): r["close"] for r in history}
        final = final_label_events(events, cfg.get("label"), event_times)
        agreement = defaultdict(list)
        for key, end in final.items():
            close = closes.get(key)
            if close is not None:
                rest_state = "CEIL" if close == end["ceiling"] else "FLOOR" if close == end["floor"] else "NONE"
                agreement[key[0]].append(event_state(end) == rest_state)
        for day in sorted({row["trading_date"] for row in grid}):
            conn.executemany("INSERT INTO data_quality VALUES (?,?,?)", [(day, "symbols_no_history", len(no_history[day])), (day, "source_mock", int(cfg["source"] == "mock")),
                             (day, "rest_close_agreement", sum(agreement[day])/len(agreement[day]) if agreement[day] else None)])
            if no_history[day]:
                logging.getLogger(__name__).warning("%s: %d mã thiếu lịch sử khối lượng", day, len(no_history[day]))
    return {"model_id": model_id, **params, "n_scores": len(rows)}
