import json
from pathlib import Path
import pytest
import sqlite3
from contextlib import closing
from hct.config import load_config
from hct.finance.scoring import auc


def test_golden_full_mock_pipeline(demo_run):
    golden = json.loads((Path(__file__).resolve().parents[1] / "fixtures/golden_mock.json").read_text(encoding="utf-8"))
    result = demo_run["summary"]
    for key in ("train_days", "test_days", "n_train_obs", "n_test_obs", "n_test_pos"):
        assert result[key] == golden[key]
    for key in ("q33", "q67", "dS_p10"):
        assert result[key] == pytest.approx(golden[key], abs=1e-4)
    for name, reference in [("S", "S_platt"), ("raw_Q", "raw_Q_platt"), ("imbalance3", "imbalance3_platt"), ("logit_RTD", "logit_RTD")]:
        assert result["models"][name]["auc"] == pytest.approx(golden["models"][reference]["auc"], abs=1e-4 if name == "S" else .02)
        assert result["models"][name]["brier"] == pytest.approx(golden["models"][reference]["brier"], abs=.01)
    assert result["models"]["S"]["n_clusters"] == golden["n_clusters"]
    assert [result["models"]["S"]["ci_low"], result["models"]["S"]["ci_high"]] == pytest.approx(golden["S_auc_ci95"])
    assert result["alert"]["n_alert"] == golden["alert"]["n_alert"]
    for key in ("precision_break_15m", "base_rate_non_alert", "mean_lead_min"):
        assert result["alert"][key] == pytest.approx(golden["alert"][key], abs=.3 if key == "mean_lead_min" else .01)
    assert result["models"]["S"]["auc"] < result["models"]["raw_Q"]["auc"]


def test_export_labels_and_figures(demo_run):
    from PIL import Image
    for table in ("scores", "observations", "eval_results", "data_quality"):
        text = (demo_run["out"] / f"{table}.csv").read_text(encoding="utf-8-sig")
        assert "DỮ LIỆU MÔ PHỎNG" in text
    for metric in ("auc", "brier"):
        with Image.open(demo_run["out"] / f"{metric}.png") as image:
            assert image.width >= 1000 and image.height >= 600
    assert "không phải khuyến nghị đầu tư" in (demo_run["out"] / "README.txt").read_text(encoding="utf-8")


def test_all_twelve_slots_and_per_slot_golden(demo_run):
    golden = json.loads((Path(__file__).resolve().parents[1] / "fixtures/golden_mock.json").read_text(encoding="utf-8"))
    slots = load_config()["model"]["observation_slots"]
    assert set(golden["per_slot_auc_S"]) == set(slots)
    assert set(demo_run["summary"]["groups"]) == {"all", "CEIL", "FLOOR", *slots}
    with closing(sqlite3.connect(demo_run["db"])) as conn:
        assert {row[0] for row in conn.execute("SELECT DISTINCT slot FROM observations")} == set(slots)
        test_days = demo_run["summary"]["test_days"]
        placeholders = ",".join("?" for _ in test_days)
        for slot, expected in golden["per_slot_auc_S"].items():
            rows = conn.execute(f"SELECT s,y FROM observations WHERE slot=? AND trading_date IN ({placeholders})",
                                [slot, *test_days]).fetchall()
            actual = auc([s for s, _ in rows], [y for _, y in rows])
            if expected is None:
                assert actual is None
            else:
                assert actual == pytest.approx(expected, abs=1e-4)
