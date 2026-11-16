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
        events = [dict(row) for row in conn.execute("SELECT * FROM book_events ORDER BY recv_ts,raw_id")]
        history = [dict(row) for row in conn.execute("SELECT * FROM daily_prices ORDER BY trading_date,symbol")]
    if raw is not None:
        with closing(sqlite3.connect(Path(raw).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='daily_prices'").fetchone():
                # Derived history takes precedence; both files are supported.
                combined = {(row["trading_date"], row["symbol"]): dict(row) for row in conn.execute("SELECT * FROM daily_prices")}
                combined.update({(row["trading_date"], row["symbol"]): row for row in history})
                history = list(combined.values())
    return grid, events, history


def compute_scores(grid, history, cfg):
    sequences, by_symbol = defaultdict(list), defaultdict(list)
    for row in grid:
        sequences[(row["trading_date"], row["symbol"])].append(row)
    for row in history:
        by_symbol[row["symbol"]].append(row)
    days = sorted({day for day, _ in sequences})
    validation = cfg["validation"]
    train, test = split_days(days, validation["n_train_days"], validation["n_test_days"])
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
    ecdfs = fit_ecdfs(rows, train)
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
    low, high = (map(float, np.percentile(train_scores, cfg["model"]["band_percentiles"])) if train_scores else (None, None))
    threshold = float(np.percentile(deltas, cfg["model"]["alert_percentile"])) if deltas else None
    for row in rows:
        if row["s"] is not None:
            row["band"] = band_of(row["s"], low, high)
        row["alert"] = int(threshold is not None and row["delta_s"] is not None and row["delta_s"] <= threshold)
    params = {"ecdfs": ecdfs, "q33": low, "q67": high, "dS_p10": threshold,
              "train_days": train, "test_days": test}
    return rows, params, sequences, no_history


def make_observations(rows, events, sequences, slots):
    final = {}
    for event in sorted(events, key=lambda e: (e["recv_ts"], e["raw_id"])):
        final[(event["trading_date"], event["symbol"])] = event
    observations = []
    for row in rows:
        if row["status"] != "OK" or row["s"] is None or row["slot"] not in slots:
            continue
        end = final.get((row["trading_date"], row["symbol"]))
        if not end or end["recv_ts"][11:] < "14:45:00.000":
            continue
        sides = [[(end[f"{side}{k}_p"], end[f"{side}{k}_v"]) for k in range(1, 4)] for side in ("bid", "ask")]
        final_state = book_state(end["ceiling"], end["floor"], *sides)[0]
        slot = sequences[(row["trading_date"], row["symbol"])][row["index"]]
        side = "bid" if row["side"] == "CEIL" else "ask"
        observations.append({**{k: row[k] for k in ("trading_date", "symbol", "slot", "side", "q", "r", "t", "d", "s")},
                             "imb3": imbalance3([slot[f"{side}{k}_v"] for k in range(1, 4)]),
                             "y": int(final_state == row["side"]), "final_state": final_state})
    return observations


def score_database(db, raw=None, config=None):
    cfg = deepcopy(load_config() if config is None else config)
    cfg["source"] = "mock"
    raw = raw if raw is not None else cfg["paths"]["raw_db"]
    grid, events, history = read_inputs(db, raw)
    rows, params, sequences, no_history = compute_scores(grid, history, cfg)
    observations = make_observations(rows, events, sequences, cfg["model"]["observation_slots"])
    training = [row for row in observations if row["trading_date"] in params["train_days"]]
    params["calibrators"] = {method: fit_calibrator(training, method) for method in METHODS}
    fingerprint = json.dumps({"config": cfg, "params": params}, sort_keys=True, ensure_ascii=False)
    model_id = "mock-" + hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:16]
    columns = ("trading_date", "symbol", "slot", "side", "status", "q", "r", "t", "d", "f_r", "f_t", "f_d", "s", "band", "delta_s", "alert")
    with closing(sqlite3.connect(Path(db))) as conn, conn:
        for table in ("scores", "observations", "eval_results", "models"):
            conn.execute(f"DELETE FROM {table}")
        conn.executemany("INSERT INTO scores VALUES (" + ",".join(["?"] * 17) + ")",
                         [tuple(row[k] for k in columns) + (model_id,) for row in rows])
        conn.execute("INSERT INTO models VALUES (?,?,?,?,?)", (model_id, max(e["recv_ts"] for e in events),
                     json.dumps(cfg, ensure_ascii=False, sort_keys=True), json.dumps(params["train_days"]),
                     json.dumps(params, ensure_ascii=False, sort_keys=True)))
        conn.execute("DELETE FROM data_quality WHERE metric IN ('symbols_no_history','source_mock')")
        for day in sorted({row["trading_date"] for row in grid}):
            conn.executemany("INSERT INTO data_quality VALUES (?,?,?)", [(day, "symbols_no_history", len(no_history[day])), (day, "source_mock", 1)])
            if no_history[day]:
                logging.getLogger(__name__).warning("%s: %d mã thiếu lịch sử khối lượng", day, len(no_history[day]))
    return {"model_id": model_id, **params, "n_scores": len(rows)}
