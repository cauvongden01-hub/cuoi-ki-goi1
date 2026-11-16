"""Pipeline THAM CHIEU doc lap (raw.db -> ket qua), dung de sinh so lieu vang 'golden' tren du lieu mock.
KHONG phai ma san pham: Codex phai xay hct/ theo docs/, roi doi chieu voi fixtures/golden_mock.json.
   python tools/reference_pipeline.py --db data/mock_raw.db --out fixtures/golden_mock.json
Yeu cau: numpy. Cac quy tac o day la ban thuc thi cua docs/02 va docs/03."""
import argparse, json, math, sqlite3, sys, os
from collections import defaultdict
from datetime import datetime, timedelta
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from oracle import book_state, features, ecdf_midrank, score, bands, auc, brier, imbalance3

W = 5; N_HIST = 20; MIN_HIST = 10; GAP_S = 90; OBS = ["10:00", "11:00", "13:30", "14:00"]
SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 15) for m in range(60)]
SLOTS = [t for t in SLOTS if ("09:15" <= t <= "11:30") or ("13:00" <= t <= "14:30")]
H = 15            # horizon canh bao (phut)

def num(x):
    try:
        return int(round(float(x)))
    except (TypeError, ValueError):
        return None

def parse(db):
    """raw -> book_events da lam sach + thong ke. Tra (events_by_key, stats, all_recv)."""
    con = sqlite3.connect(db)
    stats = defaultdict(int)
    ev = defaultdict(list)
    prev = {}
    recv_all = defaultdict(list)
    for rid, recv, day, ch, pl in con.execute("SELECT id,recv_ts,trading_day,channel,payload FROM raw_messages ORDER BY recv_ts,id"):
        recv_all[day].append(datetime.strptime(recv, "%Y-%m-%d %H:%M:%S.%f"))
        try:
            m = json.loads(pl)
        except Exception:
            stats["rejected:bad_json"] += 1; continue
        if not isinstance(m, dict) or m.get("DataType") != "X":
            stats["skipped:other_channel"] += 1; continue
        c = m.get("Content")
        if isinstance(c, str):
            try: c = json.loads(c)
            except Exception: stats["rejected:bad_json"] += 1; continue
        sym = c.get("Symbol")
        if not sym:
            stats["rejected:missing_symbol"] += 1; continue
        if c.get("Exchange") != "HOSE":
            stats["rejected:not_in_scope"] += 1; continue
        cl, fl, rf = num(c.get("Ceiling")), num(c.get("Floor")), num(c.get("RefPrice"))
        if not (cl and fl and rf):
            stats["rejected:missing_reference_prices"] += 1; continue
        if not (fl <= rf <= cl):
            stats["rejected:price_order"] += 1; continue
        vols = [num(c.get(f"{s}Vol{k}")) for s in ("Bid", "Ask") for k in (1, 2, 3)]
        raw_vols = [c.get(f"{s}Vol{k}") for s in ("Bid", "Ask") for k in (1, 2, 3)]
        if any(v not in (None, "") and float(v) < 0 for v in raw_vols):
            stats["rejected:negative_volume"] += 1; continue
        td = datetime.strptime(c["TradingDate"], "%d/%m/%Y").strftime("%Y-%m-%d") if c.get("TradingDate") else None
        if td != day:
            stats["rejected:stale_date"] += 1; continue
        et = c.get("Time")
        bids = [(num(c.get(f"BidPrice{k}")), num(c.get(f"BidVol{k}"))) for k in (1, 2, 3)]
        asks = [(num(c.get(f"AskPrice{k}")), num(c.get(f"AskVol{k}"))) for k in (1, 2, 3)]
        sig = (et, num(c.get("TotalVol")), num(c.get("LastPrice")), tuple(bids), tuple(asks))
        key = (day, sym)
        p = prev.get(key)
        if p is not None:
            if sig[1:] == p[1:] and et == p[0]:
                stats["rejected:duplicate"] += 1; continue
            if et and p[0] and et < p[0]:
                stats["rejected:out_of_order"] += 1; continue
        prev[key] = sig
        stats["accepted"] += 1
        ev[key].append({"recv": datetime.strptime(recv, "%Y-%m-%d %H:%M:%S.%f"), "ceil": cl, "floor": fl, "bids": bids, "asks": asks})
    return ev, stats, recv_all

def grid(events, day, recv_times):
    """Luoi 1 phut, giu gia tri cuoi (LOCF). Tra list {t,state,q,gap,bids,asks}."""
    d0 = datetime.strptime(day, "%Y-%m-%d")
    rt = sorted(recv_times); out = []; j = -1; k = 0
    import bisect
    for tt in SLOTS:
        ts = d0 + timedelta(hours=int(tt[:2]), minutes=int(tt[3:]))
        while k < len(events) and events[k]["recv"] <= ts:
            j = k; k += 1
        e = events[j] if j >= 0 else None
        a = bisect.bisect_right(rt, ts - timedelta(seconds=GAP_S)); b = bisect.bisect_right(rt, ts)
        gap = (b - a) == 0
        if e is None:
            out.append({"t": tt, "state": "NONE", "q": None, "gap": gap, "bids": [], "asks": []}); continue
        st, q = book_state(e["ceil"], e["floor"], e["bids"], e["asks"])
        out.append({"t": tt, "state": st, "q": q, "gap": gap, "bids": e["bids"], "asks": e["asks"]})
    return out

def fit_logistic(X, y, l2=1.0, it=50):
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1
    Z = np.c_[np.ones(len(X)), (X - mu) / sd]
    b = np.zeros(Z.shape[1]); P = np.eye(Z.shape[1]) * l2; P[0, 0] = 0
    for _ in range(it):
        p = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (p - y) + P @ b
        Hs = Z.T @ (Z * (p * (1 - p))[:, None]) + P
        step = np.linalg.solve(Hs, g); b -= step
        if np.abs(step).max() < 1e-9: break
    return {"mu": mu, "sd": sd, "b": b}

def predict(m, X):
    Z = np.c_[np.ones(len(X)), (np.asarray(X, float) - m["mu"]) / m["sd"]]
    return 1 / (1 + np.exp(-Z @ m["b"]))

def run(db, out):
    ev, stats, recv_all = parse(db)
    con = sqlite3.connect(db)
    hist = defaultdict(dict)
    for d, s, v in con.execute("SELECT trading_date,symbol,total_match_vol FROM daily_prices"):
        hist[s][d] = v
    days = sorted({k[0] for k in ev}); train_days, test_days = days[:3], days[3:]
    rows = []   # moi slot cham diem
    for (day, sym), evs in sorted(ev.items()):
        evs.sort(key=lambda e: e["recv"])
        prev_days = sorted(d for d in hist[sym] if d < day)[-N_HIST:]
        vbar = float(np.mean([hist[sym][d] for d in prev_days])) if len(prev_days) >= MIN_HIST else None
        g = grid(evs, day, recv_all[day])
        final = evs[-1]; fin_state = None
        if final["recv"] >= datetime.strptime(day, "%Y-%m-%d") + timedelta(hours=14, minutes=45):
            fin_state = book_state(final["ceil"], final["floor"], final["bids"], final["asks"])[0]
        for i, s in enumerate(g):
            f = features(g, i, W, vbar)
            if f.get("status") == "NOT_SCORED_NOT_AT_LIMIT": continue
            rows.append({"day": day, "sym": sym, "i": i, "t": s["t"], "side": s["state"] if s["state"] in ("CEIL", "FLOOR") else None,
                         "q": s["q"], "f": f, "fin": fin_state, "bids": s["bids"], "asks": s["asks"]})
    # ECDF theo phia, chi tren slot cham duoc cua ngay huan luyen
    tr = {sd: {"r": [], "t": [], "d": []} for sd in ("CEIL", "FLOOR")}
    for r in rows:
        if r["day"] in train_days and r["f"]["status"] == "OK":
            for k in ("r", "t", "d"): tr[r["f"]["side"]][k].append(r["f"][k])
    for r in rows:
        f = r["f"]
        if f["status"] == "OK" and len(tr[f["side"]]["r"]) >= 20:
            fr, ft, fd = (ecdf_midrank(tr[f["side"]][k], f[k]) for k in ("r", "t", "d"))
            r["S"] = score(fr, ft, fd)
    # S theo (ngay,ma) de tinh dS
    byk = defaultdict(dict)
    for r in rows:
        if "S" in r: byk[(r["day"], r["sym"])][r["i"]] = r["S"]
    for r in rows:
        r["dS"] = r["S"] - byk[(r["day"], r["sym"])][r["i"] - W] if "S" in r and (r["i"] - W) in byk[(r["day"], r["sym"])] else None
    tr_S = [r["S"] for r in rows if r["day"] in train_days and "S" in r]
    q33, q67 = bands(tr_S)
    tr_dS = [r["dS"] for r in rows if r["day"] in train_days and r.get("dS") is not None]
    p10 = float(np.percentile(tr_dS, 10))
    obs = []
    for r in rows:
        if r["t"] in OBS and r["f"]["status"] == "OK" and "S" in r and r["fin"] is not None:
            r["y"] = int(r["fin"] == r["side"])
            ob = r["bids"] if r["side"] == "CEIL" else r["asks"]
            r["imb"] = imbalance3([v for _, v in ob]); r["logq"] = math.log(r["q"])
            obs.append(r)
    trn = [r for r in obs if r["day"] in train_days]; tst = [r for r in obs if r["day"] in test_days]
    res = {"stats": dict(stats), "train_days": train_days, "test_days": test_days, "q33": q33, "q67": q67, "dS_p10": p10,
           "n_train_obs": len(trn), "n_test_obs": len(tst), "n_test_pos": sum(r["y"] for r in tst), "models": {}}
    ytr = [r["y"] for r in trn]; yte = [r["y"] for r in tst]
    def fit_eval(name, feat):
        Xtr = [feat(r) for r in trn]; Xte = [feat(r) for r in tst]
        m = fit_logistic(Xtr, ytr); p = predict(m, Xte)
        return {"auc": auc(p, yte), "brier": brier(p, yte)}
    if trn and tst and len(set(ytr)) > 1:
        res["models"]["S_platt"] = fit_eval("S", lambda r: [r["S"]])
        res["models"]["raw_Q_platt"] = fit_eval("Q", lambda r: [r["logq"]])
        res["models"]["logit_RTD"] = fit_eval("RTD", lambda r: [r["f"]["r"], r["f"]["t"], r["f"]["d"]])
        res["models"]["imbalance3_platt"] = fit_eval("I", lambda r: [r["imb"] if r["imb"] is not None else 0.0])
        res["models"]["S_raw_auc"] = {"auc": auc([r["S"] for r in tst], yte)}
        res["per_slot_auc_S"] = {t: auc([r["S"] for r in tst if r["t"] == t], [r["y"] for r in tst if r["t"] == t]) for t in OBS}
        # bootstrap theo cum (ma, ngay)
        rng = np.random.default_rng(42); cl = defaultdict(list)
        for r in tst: cl[(r["day"], r["sym"])].append(r)
        keys = list(cl); vals = []
        for _ in range(1000):
            samp = [x for k in rng.choice(len(keys), len(keys)) for x in cl[keys[k]]]
            a = auc([x["S"] for x in samp], [x["y"] for x in samp])
            if a is not None: vals.append(a)
        res["S_auc_ci95"] = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]; res["n_clusters"] = len(keys)
    # danh gia canh bao (tren slot kiem tra)
    al = []; 
    for r in rows:
        if r["day"] in test_days and r.get("dS") is not None and r["i"] + H < len(SLOTS):
            al.append(r)
    seq = {(r["day"], r["sym"], r["i"]): r for r in rows}
    def breaks(r):
        for k in range(1, H + 1):
            nx = seq.get((r["day"], r["sym"], r["i"] + k))
            if nx is None or nx["side"] != r["side"] or nx["f"]["status"] == "NOT_SCORED_CONTESTED":
                return k
        return None
    A = [(r, breaks(r)) for r in al if r["dS"] <= p10]; B = [(r, breaks(r)) for r in al if r["dS"] > p10]
    res["alert"] = {"n_alert": len(A), "precision_break_15m": (sum(1 for _, b in A if b) / len(A)) if A else None,
                    "base_rate_non_alert": (sum(1 for _, b in B if b) / len(B)) if B else None,
                    "mean_lead_min": float(np.mean([b for _, b in A if b])) if any(b for _, b in A) else None}
    json.dump(res, open(out, "w"), indent=1, default=lambda o: None if o is None else str(o))
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--db", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(); r = run(a.db, a.out)
    print(json.dumps({k: v for k, v in r.items() if k != "stats"}, indent=1, default=str)); print(r["stats"])
