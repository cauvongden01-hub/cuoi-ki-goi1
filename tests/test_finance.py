import json
from pathlib import Path
import pytest
from hct.finance.book import book_state
from hct.finance.features import features, imbalance3, average_volume
from hct.finance.scoring import ecdf_midrank, score, bands, band_of, auc, brier

CASES = json.loads((Path(__file__).resolve().parents[1] / "fixtures/finance_cases.json").read_text(encoding="utf-8"))

@pytest.mark.parametrize("case", CASES["cases"], ids=lambda c: c["id"])
def test_features(case):
    assert features(case["slots"], case["index"], case["w"], case["vbar"]) == pytest.approx(case["expect"], abs=1e-9)

@pytest.mark.parametrize("case", CASES["book_cases"], ids=lambda c: c["id"])
def test_book(case):
    assert book_state(case["ceiling"], case["floor"], case["bids"], case["asks"]) == (case["expect"]["state"], case["expect"]["q"])

@pytest.mark.parametrize("case", CASES["ecdf"])
def test_ecdf(case):
    assert ecdf_midrank(case["train"], case["x"]) == pytest.approx(case["expect"])

def test_score():
    c = CASES["score"]
    assert score(c["fr"], c["ft"], c["fd"], c["weights"]) == pytest.approx(c["expect_S"])

def test_bands():
    c = CASES["bands"]
    assert bands(c["train_s"]) == pytest.approx((c["q33"], c["q67"]))
    for example in c["examples"]:
        assert band_of(example["s"], c["q33"], c["q67"]) == example["band"]

@pytest.mark.parametrize("case", CASES["metrics"]["auc"])
def test_auc(case):
    assert auc(case["scores"], case["labels"]) == pytest.approx(case["expect"])

@pytest.mark.parametrize("case", CASES["metrics"]["brier"])
def test_brier(case):
    assert brier(case["p"], case["y"]) == pytest.approx(case["expect"])

@pytest.mark.parametrize("case", CASES["metrics"]["imbalance3"])
def test_imbalance(case):
    assert imbalance3(case["vols"]) == pytest.approx(case["expect"])

@pytest.mark.parametrize("empty", [[], [(None,None)], [("","")], [(0,0)]])
def test_missing_side(empty):
    assert book_state(107, 93, [(107, 10)], empty) == ("CEIL", 10)
    assert book_state(107, 93, empty, [(93, 10)]) == ("FLOOR", 10)

def test_floor_contested():
    assert book_state(107, 93, [(93, 10)], [(93, 20)]) == ("CONTESTED", None)

def test_status_priority_and_gap_reset():
    assert features([{"state":"CONTESTED", "gap":True}], 0)["status"] == "NOT_SCORED_GAP"
    slots = [{"state":"CEIL", "q":100, "gap":True}, {"state":"NONE"}] + [{"state":"CEIL", "q":100}]*6
    assert features(slots, 7, vbar=100)["status"] == "OK"
    assert features(slots[:3], 2)["status"] == "NOT_SCORED_YOUNG"

def test_history_excludes_current_and_future():
    rows = [{"trading_date":f"2026-10-{d:02}", "total_match_vol":d*100, "total_deal_vol":999999} for d in range(1, 26)]
    assert average_volume(rows, "2026-10-25") == 1450
    assert average_volume(rows, "2026-10-10") is None
    assert average_volume(rows[:24], "2026-10-25") == average_volume(rows, "2026-10-25")

def test_future_slots_do_not_change_features():
    slots = [{"state":"CEIL", "q":100 + i} for i in range(7)]
    assert features(slots, 5, vbar=100) == features(slots[:6] + [{"state":"NONE"}], 5, vbar=100)
