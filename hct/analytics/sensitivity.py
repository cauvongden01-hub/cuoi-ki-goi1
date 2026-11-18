"""Predeclared sensitivity variants; never tune against test outcomes."""
from copy import deepcopy
from hct.finance.scoring import auc
from .models import fit_calibrator, probabilities
from .pipeline import compute_scores, make_observations


def sensitivity(grid, events, history, cfg, event_times=None):
    variants = [(f"weights:{index}", weights, cfg["features"]["w_minutes"])
                for index, weights in enumerate(cfg["sensitivity"]["weights"])]
    variants += [(f"window:{window}", cfg["model"]["weights"], window) for window in cfg["sensitivity"]["w_minutes"]]
    result = []
    for name, weights, window in variants:
        variant = deepcopy(cfg)
        variant["features"]["w_minutes"] = window
        variant["model"]["weights"] = weights
        rows, params, sequences, _ = compute_scores(grid, history, variant)
        observations = make_observations(rows, events, sequences, cfg["model"]["observation_slots"], cfg.get("label"), event_times)
        train = [r for r in observations if r["trading_date"] in params["train_days"]]
        test = [r for r in observations if r["trading_date"] in params["test_days"]]
        model = fit_calibrator(train, "raw_Q")
        labels = [r["y"] for r in test]
        enough = len(test) >= cfg["validation"]["min_events_per_group"]
        s_auc = auc([r["s"] for r in test], labels) if enough else None
        raw_auc = auc(probabilities(model, test, "raw_Q"), labels) if enough and model else None
        result.append({"name": name, "weights": list(weights), "w_minutes": window, "auc": s_auc,
                       "raw_Q_auc": raw_auc, "n_events": len(test),
                       "note": "" if enough and s_auc is not None else "chua_ket_luan"})
    return result
