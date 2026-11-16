"""Sinh fixtures/finance_cases.json va fixtures/raw_sample.jsonl + expected_clean.json (tat ca la DU LIEU GIA, ma ZAA..)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from oracle import features, book_state, ecdf_midrank, score, bands, auc, brier, imbalance3
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "fixtures")
W = 5

def slots_from(states, qs=None, gaps=()):
    qs = qs or [1000] * len(states)
    return [{"state": s, "q": q, "gap": (k in gaps)} for k, (s, q) in enumerate(zip(states, qs))]

cases = []
def add(cid, desc, slots, i, vbar, **extra):
    r = features(slots, i, W, vbar)
    cases.append({"id": cid, "desc": desc, "w": W, "vbar": vbar, "index": i,
                  "slots": slots, "expect": {k: (round(v, 10) if isinstance(v, float) else v) for k, v in r.items()}, **extra})

add("C1_steady", "tran 11 slot lien tuc, Q khong doi: D=10, T=0, R=Q/vbar",
    slots_from(["CEIL"] * 11), 10, 2000)
add("C2_growing", "Q tang gap doi sau moi 5 slot: T=ln2",
    slots_from(["CEIL"] * 11, [int(round(1000 * 2 ** (k / 5))) for k in range(11)]), 10, 2000)
add("C3_young", "chuoi bat dau o slot 3, tai slot 6 moi D=3 < w=5: khong cham diem",
    slots_from(["NONE"] * 3 + ["CEIL"] * 4), 6, 2000)
add("C4_reenter", "roi tran 1 slot roi quay lai: chuoi reset, D=3 < w",
    slots_from(["CEIL"] * 6 + ["NONE"] + ["CEIL"] * 4), 10, 2000)
add("C5_contested", "con lenh ban o gia tran: CONTESTED, khong cham diem",
    slots_from(["CEIL"] * 6 + ["CONTESTED"]), 6, 2000)
add("C6_gap_in_streak", "chuoi di qua 1 slot mat du lieu (collector dut): loai khoi huan luyen/kiem chung",
    slots_from(["CEIL"] * 11, gaps=(4,)), 10, 2000)
add("C7_floor", "san: Q la khoi luong cho ban muc 1; Q giam nua: T=ln(0.5)",
    slots_from(["FLOOR"] * 11, [2000] * 5 + [2000, 1800, 1500, 1200, 1100, 1000]), 10, 1000)
add("C8_no_history", "vbar thieu: khong cham diem",
    slots_from(["CEIL"] * 11), 10, None)
add("C9_boundary", "D == w dung bien: duoc cham diem (D=5)",
    slots_from(["NONE", "CEIL", "CEIL", "CEIL", "CEIL", "CEIL", "CEIL"]), 6, 500)

# trang thai so lenh (F1)
book_cases = []
def bk(cid, desc, ceil, floor, bids, asks):
    st, q = book_state(ceil, floor, bids, asks)
    book_cases.append({"id": cid, "desc": desc, "ceiling": ceil, "floor": floor, "bids": bids, "asks": asks, "expect": {"state": st, "q": q}})
bk("B1", "tran, ben ban = 0", 107000, 93000, [[107000, 5000], [106900, 100], [106800, 50]], [[0, 0], [0, 0], [0, 0]])
bk("B2", "tran, ben ban rong (None)", 107000, 93000, [[107000, 5000]], [[None, None]])
bk("B3", "tran, ben ban chuoi rong", "107000", "93000", [["107000", "5000"]], [["", ""]])
bk("B4", "con ban o gia tran => tranh chap", 107000, 93000, [[107000, 5000]], [[107000, 100]])
bk("B5", "san, ben mua = 0", 107000, 93000, [[0, 0]], [[93000, 7000], [93100, 10], [93200, 5]])
bk("B6", "so thuc bi sai so: 107000.0 van bang tran", 107000, 93000, [[107000.0, 5000.0]], [[0.0, 0.0]])
bk("B7", "khong o tran/san", 107000, 93000, [[100000, 5000]], [[100100, 4000]])
bk("B8", "gia tran nhung khoi luong 0: khong tinh la o tran", 107000, 93000, [[107000, 0]], [[0, 0]])

# ECDF / diem / ngưỡng / AUC / Brier / imbalance
tr = [1, 2, 2, 3]
ecdf = [{"train": tr, "x": x, "expect": ecdf_midrank(tr, x)} for x in (2, 0, 5, 2.5, 3, 1)]
sc = {"fr": 0.5, "ft": 0.125, "fd": 0.875, "weights": [1/3, 1/3, 1/3], "expect_S": round(score(.5, .125, .875), 10)}
train_s = list(range(10, 101, 10))
q33, q67 = bands(train_s)
band = {"train_s": train_s, "q33": q33, "q67": q67, "percentile_method": "numpy linear",
        "examples": [{"s": 70.3, "band": "MANH"}, {"s": 70.29, "band": "TRUNG_BINH"}, {"s": 39.7, "band": "TRUNG_BINH"}, {"s": 39.69, "band": "MONG"}]}
metrics = {
    "auc": [{"scores": [.1, .4, .35, .8], "labels": [0, 0, 1, 1], "expect": auc([.1, .4, .35, .8], [0, 0, 1, 1])},
            {"scores": [1, 1], "labels": [0, 1], "expect": 0.5},
            {"scores": [1, 2], "labels": [1, 1], "expect": None, "note": "mot lop => khong tinh duoc"}],
    "brier": [{"p": [.9, .2], "y": [1, 0], "expect": brier([.9, .2], [1, 0])}],
    "imbalance3": [{"vols": [5000, 100, 50], "expect": 5000 / 5150}, {"vols": [100, 0, 0], "expect": 1.0}, {"vols": [0, 0, 0], "expect": None}],
}

# ---- raw messages mau (dinh dang SSI X; GIA) ----
def msg(sym, t, recv, bid1=(107000, 5000), ask1=(0, 0), tv=100000, last=107000, extra=None, td="16/11/2026"):
    c = {"RType": "X", "TradingDate": td, "Time": t, "Symbol": sym, "Exchange": "HOSE", "MarketId": "HOSE",
         "Ceiling": 107000, "Floor": 93000, "RefPrice": 100000, "LastPrice": last, "TotalVol": tv,
         "BidPrice1": bid1[0], "BidVol1": bid1[1], "BidPrice2": 106900, "BidVol2": 100, "BidPrice3": 106800, "BidVol3": 50,
         "AskPrice1": ask1[0], "AskVol1": ask1[1], "AskPrice2": 0, "AskVol2": 0, "AskPrice3": 0, "AskVol3": 0,
         "TradingSession": "LO", "TradingStatus": "N"}
    if extra:
        c.update(extra)
    return {"recv_ts": recv, "trading_day": "2026-11-16", "channel": "X", "payload": json.dumps({"DataType": "X", "Content": json.dumps(c)})}

R = []
def add_raw(label, m, expect):
    R.append({"label": label, "raw": m, "expect": expect})
add_raw("ok_1", msg("ZAA", "10:00:01", "2026-11-16 10:00:01.250"), "accepted")
add_raw("dup_of_ok_1", msg("ZAA", "10:00:01", "2026-11-16 10:00:01.900"), "rejected:duplicate")
add_raw("ok_changed_q", msg("ZAA", "10:00:20", "2026-11-16 10:00:20.100", bid1=(107000, 4000)), "accepted")
add_raw("out_of_order", msg("ZAA", "10:00:05", "2026-11-16 10:00:21.000", bid1=(107000, 3500)), "rejected:out_of_order")
add_raw("object_content", {"recv_ts": "2026-11-16 10:01:00.000", "trading_day": "2026-11-16", "channel": "X",
        "payload": json.dumps({"DataType": "X", "Content": {"Symbol": "ZAB", "Exchange": "HOSE", "Time": "10:01:00", "TradingDate": "16/11/2026", "Ceiling": 107000, "Floor": 93000, "RefPrice": 100000, "LastPrice": 100000, "TotalVol": 10, "BidPrice1": 99900, "BidVol1": 10, "AskPrice1": 100000, "AskVol1": 10}})}, "accepted")
add_raw("bad_json", {"recv_ts": "2026-11-16 10:02:00.000", "trading_day": "2026-11-16", "channel": None, "payload": "{not json"}, "rejected:bad_json")
add_raw("missing_ceiling", msg("ZAC", "10:03:00", "2026-11-16 10:03:00.000", extra={"Ceiling": None}), "rejected:missing_reference_prices")
add_raw("price_order", msg("ZAD", "10:04:00", "2026-11-16 10:04:00.000", extra={"Floor": 120000}), "rejected:price_order")
add_raw("non_hose", msg("ZAE", "10:05:00", "2026-11-16 10:05:00.000", extra={"Exchange": "HNX", "MarketId": "HNX"}), "rejected:not_in_scope")
add_raw("negative_vol", msg("ZAF", "10:06:00", "2026-11-16 10:06:00.000", bid1=(107000, -5)), "rejected:negative_volume")
add_raw("stale_date", msg("ZAG", "10:07:00", "2026-11-16 10:07:00.000", td="13/11/2026"), "rejected:stale_date")
add_raw("other_channel", {"recv_ts": "2026-11-16 10:08:00.000", "trading_day": "2026-11-16", "channel": "MI", "payload": json.dumps({"DataType": "MI", "Content": "{}"})}, "skipped:other_channel")
add_raw("non_numeric_level", msg("ZAH", "10:09:00", "2026-11-16 10:09:00.000", bid1=("ATO", 5000), extra={"BidPrice1": "ATO"}), "accepted_with_null_level")

os.makedirs(OUT, exist_ok=True)
json.dump({"w": W, "cases": cases, "book_cases": book_cases, "ecdf": ecdf, "score": sc, "bands": band, "metrics": metrics},
          open(os.path.join(OUT, "finance_cases.json"), "w"), indent=1)
with open(os.path.join(OUT, "raw_sample.jsonl"), "w") as f:
    for r in R:
        f.write(json.dumps(r["raw"], ensure_ascii=False) + "\n")
json.dump([{"line": k + 1, "label": r["label"], "expect": r["expect"]} for k, r in enumerate(R)],
          open(os.path.join(OUT, "expected_clean.json"), "w"), indent=1)
print(len(cases), "finance cases;", len(R), "raw lines")
for c in cases:
    print(c["id"], c["expect"])
