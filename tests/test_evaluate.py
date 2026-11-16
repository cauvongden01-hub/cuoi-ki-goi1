from contextlib import closing
import json
import sqlite3
import pytest
from hct.analytics.evaluate import group_metrics, cluster_bootstrap
from hct.analytics.models import fit_calibrator, probabilities
from hct.analytics.alerts import evaluate_alerts
from hct.analytics.pipeline import make_observations

BOOTSTRAP = {"B": 100, "seed": 42, "ci": [2.5, 97.5], "min_clusters": 20}


def observation(i, y):
    return {"trading_date": "2026-11-05", "symbol": f"Z{i:02d}", "s": i, "q": i+1,
            "r": i/10, "t": i/100, "d": i, "imb3": .5, "y": y}


def test_small_and_single_class_groups():
    tiny = group_metrics([observation(1, 0)], {}, 20, BOOTSTRAP)
    assert all(row["auc"] is None and row["brier"] is None and row["note"] == "chua_ket_luan" for row in tiny)
    one_class = group_metrics([observation(i, 1) for i in range(20)], {}, 20, BOOTSTRAP)
    assert all(row["auc"] is None and row["note"] == "khong_tinh_duoc" for row in one_class)
    assert fit_calibrator([observation(1, 1)], "S") is None


def test_bootstrap_cluster_count_reproducibility():
    rows = [observation(i, i % 2) for i in range(24)]
    duplicated = [r for row in rows for r in (row, dict(row))]
    assert cluster_bootstrap(duplicated, BOOTSTRAP)[2] == 24
    assert cluster_bootstrap(duplicated, BOOTSTRAP) == cluster_bootstrap(duplicated, BOOTSTRAP)


def test_calibrator_frozen_for_test():
    train = [observation(i, int(i > 10)) for i in range(24)]
    model = fit_calibrator(train, "logit_RTD")
    frozen = json.dumps(model, sort_keys=True)
    probabilities(model, [observation(999, 0)], "logit_RTD")
    assert json.dumps(model, sort_keys=True) == frozen
    assert model["mean"][0] == pytest.approx(sum(r["r"] for r in train)/24)


def test_alerts_horizon_contested_and_gap():
    key = ("2026-11-05", "ZAA")
    sequence = [{"state": "CEIL", "gap": 0} for _ in range(20)]
    sequence[2] = {"state": "CONTESTED", "gap": 0}
    rows = [{"trading_date": key[0], "symbol": key[1], "index": 0, "side": "CEIL", "delta_s": -10}]
    result = evaluate_alerts(rows, {key: sequence}, [key[0]], -5, min_events=1)
    assert result["n_alert"] == 1 and result["mean_lead_min"] == 2
    assert evaluate_alerts(rows, {key: sequence[:10]}, [key[0]], -5)["n_alert"] == 0
    assert evaluate_alerts(rows, {key: sequence}, [key[0]], -5)["note"] == "chua_ket_luan"


def test_saved_model_groups_and_sensitivity(demo_run):
    result = demo_run["summary"]
    assert len(result["sensitivity"]) == 7
    assert result["sensitivity_range"][0] <= result["sensitivity_range"][1]
    with closing(sqlite3.connect(demo_run["db"])) as conn:
        config, params = conn.execute("SELECT config_json,params_json FROM models").fetchone()
        assert json.loads(config)["source"] == "mock"
        assert all(day <= "2026-11-04" for day in json.loads(params)["train_days"])
        assert conn.execute("SELECT COUNT(*) FROM eval_results WHERE n_events<20 AND scope NOT IN ('alerts','sensitivity') AND value IS NOT NULL").fetchone()[0] == 0
    assert "raw_Q" in result["conclusion"] and "imbalance3" in result["conclusion"]
