"""Pipeline THAM CHIEU doc lap (raw.db -> ket qua), dung de sinh so lieu vang 'golden' tren du lieu mock.
KHONG phai ma san pham: Codex phai xay hct/ theo docs/, roi doi chieu voi fixtures/golden_mock.json.
   python tools/reference_pipeline.py --db data/mock_raw_v3.db --out fixtures/golden_mock.json
Yeu cau: numpy. Cac quy tac o day la ban thuc thi cua docs/02 va docs/03."""
import argparse, json, math, sqlite3, sys, os
from collections import defaultdict
from datetime import datetime, timedelta
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from oracle import book_state, features, ecdf_midrank, score, bands, auc, brier, imbalance3

W = 5; N_HIST = 20; MIN_HIST = 10; GAP_S = 90; OBS = ["09:45","10:00","10:15","10:30","10:45","11:00","11:15","13:15","13:30","13:45","14:00","14:15"]
SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 15) for m in range(60)]
SLOTS = [t for t in SLOTS if ("09:15" <= t <= "11:30") or ("13:00" <= t <= "14:30")]
H = 15            # horizon canh bao (phut)

def num(x):
    try:
        return int(round(float(x)))
    except (TypeError, ValueError):
        return None

def parse(db):
    """raw -> book_events da lam sach + thong ke. Dinh dang SSI v3 (QuoteMessage). Tra (events_by_key, stats, recv_all)."""
    con = sqlite3.connect(db)
    stats = defaultdict(int)
    # tran/san/tham chieu theo (ngay, ma) tu master_snapshot (ban ghi moi nhat); universe = ma co trong daily_ohlc
    master = {}
    for day, sym, pl in con.execute("SELECT trading_day,symbol,payload FROM master_snapshot ORDER BY id"):
        m = json.loads(pl)
        if m.get("board") == "HOSE":
            master[(day, sym)] = (num(m.get("ceiling")), num(m.get("floor")), num(m.get("ref_price")))
    universe = {r[0] for r in con.execute("SELECT DISTINCT symbol FROM daily_ohlc")}
    ev = defaultdict(list); prev = {}; recv_all = defaultdict(list)
    # TRUC THOI GIAN = trading_time (gio san giao dich). recv_ts phu thuoc dong ho may thu (da lech ~571 s) nen KHONG dung lam truc.
    for rid, recv, day, ch, pl in con.execute("SELECT id,recv_ts,trading_day,channel,payload FROM raw_messages ORDER BY id"):
        try:
            m = json.loads(pl)
        except Exception:
            stats["rejected:bad_json"] += 1; continue
        if isinstance(m, dict) and isinstance(m.get("trading_time"), str):     # moi tin co gio san deu tinh vao 'con song'
            try: recv_all[m["trading_time"][:10].replace("/", "-")].append(datetime.strptime(m["trading_time"], "%Y/%m/%d %H:%M:%S"))
            except ValueError: pass
        if not isinstance(m, dict) or m.get("_type") != "QuoteMessage":
            stats["skipped:other_channel"] += 1; continue
        sym = m.get("symbol")
        if not sym:
            stats["rejected:missing_symbol"] += 1; continue
        if sym not in universe:
            stats["rejected:not_in_scope"] += 1; continue
        ms = master.get((day, sym))
        if not ms or not all(ms):
            stats["rejected:missing_reference_prices"] += 1; continue
        cl, fl, rf = ms
        if not (fl <= rf <= cl):
            stats["rejected:price_order"] += 1; continue
        bp, bv, ap, av = (m.get(k) or [] for k in ("bid_prices", "bid_volumes", "ask_prices", "ask_volumes"))
        if any((v is not None and v != "" and float(v) < 0) for v in list(bv) + list(av)):
            stats["rejected:negative_volume"] += 1; continue
        tt = m.get("trading_time") or ""
        try:
            td, et = tt.split(" ")
            td = td.replace("/", "-")
        except ValueError:
            td, et = None, None
        if td != day:
            stats["rejected:stale_date"] += 1; continue
        lv = lambda P, V: tuple((num(P[k]) if k < len(P) else None, num(V[k]) if k < len(V) else None) for k in range(3))
        bids, asks = lv(bp, bv), lv(ap, av)
        key = (day, sym); p = prev.get(key)       # p = (gio, 3 muc mua, 3 muc ban) cua tin hop le truoc do
        if p is not None:
            if (bids, asks) == (p[1], p[2]):      # cung so lenh 3 muc dau (bat ke gio) => khong thay doi gi voi LOCF
                stats["rejected:duplicate"] += 1; continue
            if et < p[0]:
                stats["rejected:out_of_order"] += 1; continue
        prev[key] = (et, bids, asks)
        stats["accepted"] += 1
        ev[key].append({"recv": datetime.strptime(tt, "%Y/%m/%d %H:%M:%S"), "ceil": cl, "floor": fl, "bids": list(bids), "asks": list(asks)})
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
        sess0 = d0 + timedelta(hours=9, minutes=15) if tt < "12:00" else d0 + timedelta(hours=13)
        gap = (b - a) == 0 and (ts - sess0) >= timedelta(seconds=GAP_S)    # 90 giay dau moi phien khong xet (nghi trua/ATO la im lang binh thuong)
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
    for d, s, v in con.execute("SELECT trading_date,symbol,volume FROM daily_ohlc"):
        hist[s][d.replace("/", "-")] = v
    days = sorted({k[0] for k in ev}); train_days, test_days = days[:3], days[3:]
    rows = []   # moi slot cham diem
    for (day, sym), evs in sorted(ev.items()):
        evs.sort(key=lambda e: e["recv"])
        prev_days = sorted(d for d in hist[sym] if d < day)[-N_HIST:]
        vbar = float(np.mean([hist[sym][d] for d in prev_days])) if len(prev_days) >= MIN_HIST else None
        g = grid(evs, day, recv_all[day])
        fin_state = None                           # nhan: trang thai LOCF tai 14:45:30 neu luong con song quanh gio dong cua
        d0 = datetime.strptime(day, "%Y-%m-%d"); t_end = d0 + timedelta(hours=14, minutes=45, seconds=30)
        if any(t_end - timedelta(minutes=1, seconds=30) < x <= t_end for x in recv_all[day]):
            last = [e for e in evs if e["recv"] <= t_end]
            if last: fin_state = book_state(last[-1]["ceil"], last[-1]["floor"], last[-1]["bids"], last[-1]["asks"])[0]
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
