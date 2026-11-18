import json
from pathlib import Path
import pytest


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
