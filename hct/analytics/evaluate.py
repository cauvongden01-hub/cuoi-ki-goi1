"""Out-of-sample evaluation with clustered bootstrap and explicit limitations."""
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import numpy as np

from hct.finance.scoring import auc, brier
from .alerts import evaluate_alerts
from .models import METHODS, probabilities
from .pipeline import compute_scores, make_observations, read_inputs
from .sensitivity import sensitivity
from hct.data.events import read_event_times
from hct.data.provenance import raw_source, source_label

LIMITATION = "Chỉ 2 phiên kiểm tra; các mã cùng phiên chịu tác động chung của thị trường, khoảng tin cậy vẫn có thể quá hẹp. Quan hệ thống kê, không phải nhân quả."
DISCLAIMER = "Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh."


def cluster_bootstrap(observations, options):
    clusters = defaultdict(list)
    for row in observations:
        clusters[(row["trading_date"], row["symbol"])].append(row)
    groups = list(clusters.values())
    if not groups:
        return None, None, 0
    rng = np.random.default_rng(options["seed"])
    values = []
    for _ in range(options["B"]):
        sample = [row for index in rng.choice(len(groups), len(groups)) for row in groups[index]]
        value = auc([r["s"] for r in sample], [r["y"] for r in sample])
        if value is not None:
            values.append(value)
    lo, hi = map(float, np.percentile(values, options["ci"])) if values else (None, None)
    return lo, hi, len(groups)


def group_metrics(group, calibrators, minimum, bootstrap_options):
    n = len(group)
    n_clusters = len({(r["trading_date"], r["symbol"]) for r in group})
    labels = [r["y"] for r in group]
    enough = n >= minimum
    lo, hi, _ = cluster_bootstrap(group, bootstrap_options) if enough else (None, None, n_clusters)
    result = []
    for method in METHODS:
        ps = probabilities(calibrators.get(method), group, method)
        raw_scores = [r["s"] for r in group] if method == "S" else ps
        a = auc(raw_scores, labels) if enough and len(raw_scores) == n else None
        b = brier(ps, labels) if enough and ps else None
        note = "chua_ket_luan" if not enough else "khong_tinh_duoc" if a is None else ""
        if enough and n_clusters < bootstrap_options["min_clusters"] and not note:
            note = "khoang_tin_cay_thieu_tin_cay"
        result.append({"name": method, "auc": a, "brier": b,
                       "ci_low": lo if method == "S" and a is not None else None,
                       "ci_high": hi if method == "S" and a is not None else None,
                       "n_events": n, "n_clusters": n_clusters, "note": note})
    return result


def evaluate_database(db, raw=None, *, include_sensitivity=True):
    with closing(sqlite3.connect(Path(db))) as conn:
        stored = conn.execute("SELECT model_id,config_json,params_json FROM models ORDER BY model_id LIMIT 1").fetchone()
    if stored is None:
        raise ValueError("Chưa có mô hình. Hãy chạy score trước evaluate")
    model_id, cfg_json, params_json = stored
    cfg, params = json.loads(cfg_json), json.loads(params_json)
    raw = raw if raw is not None else cfg["paths"]["raw_db"]
    label = source_label(cfg.get('source'))
    if raw_source(raw)!=cfg['source']:
        raise ValueError('Nguồn raw khác model; hãy chạy lại score đúng nguồn trước evaluate')
    grid, events, history = read_inputs(db, raw)
    rows, recomputed, sequences, _ = compute_scores(grid, history, cfg)
    event_times = read_event_times(raw)
    observations = make_observations(rows, events, sequences, cfg["model"]["observation_slots"], cfg.get("label"), event_times)
    train = [r for r in observations if r["trading_date"] in params["train_days"]]
    test = [r for r in observations if r["trading_date"] in params["test_days"]]
    if any(recomputed[key] != params[key] for key in ("ecdfs", "q33", "q67", "dS_p10")):
        raise ValueError("Dữ liệu đã thay đổi. Hãy chạy lại score trước evaluate")
    scopes = {"all": test, "CEIL": [r for r in test if r["side"] == "CEIL"], "FLOOR": [r for r in test if r["side"] == "FLOOR"]}
    scopes.update({slot: [r for r in test if r["slot"] == slot] for slot in cfg["model"]["observation_slots"]})
    metrics = {name: group_metrics(group, params["calibrators"], cfg["validation"]["min_events_per_group"], cfg["validation"]["bootstrap"])
               for name, group in scopes.items()}
    alerts = evaluate_alerts(rows, sequences, params["test_days"], params["dS_p10"],
                             cfg["model"]["alert_horizon_minutes"], cfg["validation"]["min_events_per_group"])
    variants = sensitivity(grid, events, history, cfg, event_times) if include_sensitivity else []
    all_methods = {row["name"]: row for row in metrics["all"]}
    s_auc = all_methods["S"]["auc"]
    worse = [name for name in ("raw_Q", "imbalance3") if s_auc is not None and all_methods[name]["auc"] is not None and s_auc <= all_methods[name]["auc"]]
    description = 'dữ liệu mô phỏng' if cfg['source']=='mock' else 'dữ liệu thật'
    conclusion = ("S chưa tốt hơn " + ", ".join(worse) + " trên " + description + ". Khoảng tin cậy rộng; chưa kết luận."
                  if worse else description.capitalize() + "; chưa đủ căn cứ kết luận S tốt hơn các phương án so sánh.")
    valid_variants = [row for row in variants if row["auc"] is not None]
    differences = [r["auc"] - r["raw_Q_auc"] for r in valid_variants if r["raw_Q_auc"] is not None]
    summary = {"source": label, "model_id": model_id, "train_days": params["train_days"], "test_days": params["test_days"],
               "q33": params["q33"], "q67": params["q67"], "dS_p10": params["dS_p10"],
               "n_train_obs": len(train), "n_test_obs": len(test), "n_test_pos": sum(r["y"] for r in test),
               "models": all_methods, "groups": metrics, "alert": alerts, "sensitivity": variants,
               "sensitivity_range": [min(r["auc"] for r in valid_variants), max(r["auc"] for r in valid_variants)] if valid_variants else None,
               "sensitivity_order_stable": bool(differences) and (all(d <= 0 for d in differences) or all(d > 0 for d in differences)),
               "conclusion": conclusion, "limitation": LIMITATION, "disclaimer": DISCLAIMER}
    records = []
    for scope, methods in metrics.items():
        for method in methods:
            for metric in ("auc", "brier"):
                records.append((model_id, scope, method["name"], metric, method[metric],
                                method["ci_low"] if metric == "auc" else None,
                                method["ci_high"] if metric == "auc" else None,
                                method["n_events"], method["n_clusters"], method["note"]))
    for metric in ("n_alert", "precision_break_15m", "base_rate_non_alert", "mean_lead_min"):
        records.append((model_id, "alerts", "S", metric, alerts[metric], None, None, alerts["n_alert"], None, alerts["note"]))
    for variant in variants:
        records.append((model_id, "sensitivity", variant["name"], "auc", variant["auc"], None, None, variant["n_events"], None, variant["note"]))
    with closing(sqlite3.connect(Path(db))) as conn, conn:
        conn.execute("DELETE FROM observations")
        conn.execute("DELETE FROM eval_results")
        columns = ("trading_date", "symbol", "slot", "side", "q", "r", "t", "d", "s", "imb3", "y", "final_state", "label_source")
        conn.executemany("INSERT INTO observations VALUES (" + ",".join(["?"] * 13) + ")", [tuple(row[k] for k in columns) for row in observations])
        conn.executemany("INSERT INTO eval_results VALUES (?,?,?,?,?,?,?,?,?,?)", records)
        params["evaluation"] = summary
        conn.execute("UPDATE models SET params_json=? WHERE model_id=?", (json.dumps(params, ensure_ascii=False, sort_keys=True), model_id))
    return summary
