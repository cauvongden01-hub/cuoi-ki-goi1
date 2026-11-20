"""Sinh du lieu GIA (ma ZAA..ZDV, khong phai ma that) theo DINH DANG THAT cua SSI v3 (QuoteMessage 10 muc) vao raw.db.
   python tools/gen_mock.py --db data/mock_raw_v3.db --days 2026-11-02,2026-11-03,2026-11-04,2026-11-05,2026-11-06 --seed 20261116
Ghi: raw_messages, collector_log, master_snapshot (tran/san/tham chieu theo ngay), daily_ohlc (lich su khoi luong de tinh R), mock_ground_truth.csv.
Thiet ke: moi dot ket tran/san co 'suc manh an' theta~N(0,1); theta cao => hang cho day (R cao), tang Q, it vo. => R, D mang tin hieu co chu y.
Dinh dang QuoteMessage khop tin that da thu ngay 2026-11-17. GIA DINH [M] duy nhat: ben doi dien rong khi ket tran/san = toan so 0 (can kiem tra bang du lieu that, muc U1)."""
import argparse, csv, json, math, os, random, sqlite3
from datetime import datetime, timedelta

SYMS = ["Z%s%s" % (a, b) for a in "ABCD" for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"][:100]   # 100 ma gia (ZAA..ZDV)
SESSION = [(9, 15, 11, 30), (13, 0, 14, 30)]  # lien tuc khop lenh

def tick(p):
    return 10 if p < 10000 else (50 if p < 50000 else 100)

def rnd(p):
    t = tick(p)
    return int(round(p / t) * t)

def floor_t(p):
    t = tick(p)
    return int(p // t * t)

def ceil_t(p):
    t = tick(p)
    return int(-(-p // t) * t)

def minutes():
    out = []
    for h1, m1, h2, m2 in SESSION:
        t = h1 * 60 + m1
        while t < h2 * 60 + m2:
            out.append(t); t += 1
    return out

def fmt(day, minute, sec, ms=0):
    d = datetime.strptime(day, "%Y-%m-%d") + timedelta(minutes=minute, seconds=sec, milliseconds=ms)
    return d.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

def x_msg(day, sym, p, tstr, last, tv, bids, asks):
    """QuoteMessage SSI v3: 10 muc, rong = 0. (p, last, tv khong dung: tran/san nam o master_snapshot.)"""
    def pad(lv, k):
        v = [x[k] for x in lv][:10]
        return v + [0] * (10 - len(v))
    return json.dumps({"_type": "QuoteMessage", "type": "quote", "trading_time": day.replace("-", "/") + " " + tstr,
                       "symbol": sym, "bid_prices": pad(bids, 0), "bid_volumes": pad(bids, 1),
                       "ask_prices": pad(asks, 0), "ask_volumes": pad(asks, 1)})

def run(db, days, seed, faults=True):
    rng = random.Random(seed)
    os.makedirs(os.path.dirname(os.path.abspath(db)), exist_ok=True)
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    con.execute("PRAGMA application_id=1212372045")  # Mock provenance; no generated rows change.
    con.execute("CREATE TABLE raw_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, channel TEXT, payload TEXT NOT NULL)")
    con.execute("CREATE TABLE collector_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, level TEXT, event TEXT, detail TEXT)")
    con.execute("CREATE TABLE master_snapshot(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, symbol TEXT, payload TEXT NOT NULL)")
    con.execute("CREATE TABLE daily_ohlc(trading_date TEXT, symbol TEXT, open INT, high INT, low INT, close INT, volume INT, value REAL, PRIMARY KEY(trading_date, symbol))")
    base = {s: (rng.lognormvariate(math.log(30000), 0.6), rng.lognormvariate(math.log(1.2e6), 0.7)) for s in SYMS}
    gt = []
    mins = minutes()
    # lich su 25 phien truoc (chi khoi luong) de co vbar
    d0 = datetime.strptime(days[0], "%Y-%m-%d")
    hist = []
    k = 0
    while len(hist) < 25:
        k += 1
        d = d0 - timedelta(days=k)
        if d.weekday() < 5:
            hist.append(d.strftime("%Y-%m-%d"))
    for hd in hist:
        for s in SYMS:
            ref = rnd(base[s][0])
            con.execute("INSERT INTO daily_ohlc VALUES(?,?,?,?,?,?,?,?)", (hd, s, ref, ref, ref, ref, int(base[s][1]*rng.lognormvariate(0, .25)), 0.0))
    for di, day in enumerate(days):
        out = []
        for s in SYMS:
            ref = rnd(base[s][0] * math.exp(rng.gauss(0, .02)))
            ceil_p, floor_p = floor_t(ref * 1.07), ceil_t(ref * 0.93)
            p = {"ref": ref, "ceil": ceil_p, "floor": floor_p}
            vbar = base[s][1]
            ep_side = None
            u = rng.random()
            if u < 0.28:
                ep_side = "CEIL"
            elif u < 0.36:
                ep_side = "FLOOR"
            start = rng.choice(mins[15:200]) if ep_side else None
            theta = rng.gauss(0, 1)
            q = vbar * 0.15 * math.exp(0.8 * theta + 0.3 * rng.gauss(0, 1)) if ep_side else 0
            broke = False
            tv = 0
            last = ref
            lastq = None
            held_till_end = False
            for m in mins:
                tv += int(vbar / 330 * rng.random() * 2)
                at_limit = ep_side and m >= start and not broke
                if at_limit:
                    q *= math.exp(0.012 * theta + rng.gauss(0, 0.10))
                    haz = 0.003 * math.exp(-0.9 * theta)
                    if rng.random() < haz or q < 0.03 * vbar:
                        broke = True
                if ep_side and m >= start and not broke:
                    qi = max(int(q), 100)
                    if lastq is None or abs(qi - lastq) / lastq > 0.03:   # chi gui khi doi (>3%)
                        lastq = qi
                        sec = rng.randint(0, 59)
                        if ep_side == "CEIL":
                            bids = [(ceil_p, qi), (ceil_p - tick(ceil_p), int(qi * .05) + 10), (ceil_p - 2 * tick(ceil_p), int(qi * .03) + 5)]
                            asks = []
                            last = ceil_p
                        else:
                            asks = [(floor_p, qi), (floor_p + tick(floor_p), int(qi * .05) + 10), (floor_p + 2 * tick(floor_p), int(qi * .03) + 5)]
                            bids = []
                            last = floor_p
                        out.append((fmt(day, m, sec, rng.randint(0, 900)), x_msg(day, s, p, f"{m//60:02d}:{m%60:02d}:{sec:02d}", last, tv, bids, asks)))
                elif rng.random() < 0.6:      # ma binh thuong / da vo: sach lenh hai phia
                    mid = int(last if (ep_side and broke) else ref * (1 + rng.gauss(0, .01)))
                    mid = min(max(rnd(mid), floor_p + tick(floor_p)), ceil_p - tick(ceil_p))
                    t_ = tick(mid)
                    sec = rng.randint(0, 59)
                    bids = [(mid - t_ * (k + 1) + t_, rng.randint(1, 50) * 100) for k in range(3)]
                    bids = [(mid - t_ * k, rng.randint(1, 50) * 100) for k in range(3)]
                    asks = [(mid + t_ * (k + 1), rng.randint(1, 50) * 100) for k in range(3)]
                    out.append((fmt(day, m, sec, rng.randint(0, 900)), x_msg(day, s, p, f"{m//60:02d}:{m%60:02d}:{sec:02d}", mid, tv, bids, asks)))
            if ep_side:
                held = not broke
                gt.append((day, s, ep_side, f"{start//60:02d}:{start%60:02d}", round(theta, 4), int(held)))
            # tin cuoi phien (sau ATC) the hien trang thai cuoi
            tail = fmt(day, 14 * 60 + 45, rng.randint(5, 25))
            if ep_side and not broke:
                bids = [(ceil_p, max(int(lastq or 100), 100))] if ep_side == "CEIL" else []
                asks = [(floor_p, max(int(lastq or 100), 100))] if ep_side == "FLOOR" else []
                lastp = ceil_p if ep_side == "CEIL" else floor_p
            else:
                lastp = int(last); lastp = min(max(rnd(lastp), floor_p + tick(floor_p)), ceil_p - tick(ceil_p))
                bids = [(lastp, 1000)]; asks = [(lastp + tick(lastp), 1000)]
            tstr = tail[11:19]
            out.append((tail, x_msg(day, s, p, tstr, lastp, tv, bids, asks)))
            con.execute("INSERT INTO daily_ohlc VALUES(?,?,?,?,?,?,?,?)", (day, s, ref, ref, ref, lastp, tv, 0.0))
            con.execute("INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES(?,?,?,?)", (fmt(day, 8 * 60 + 30, 0), day, s,
                        json.dumps({"board": "HOSE", "symbol": s, "trading_date": day.replace("-", "/"), "ceiling": ceil_p, "floor": floor_p, "ref_price": ref})))
        out.sort(key=lambda r: r[0])
        nz = random.Random(seed + 1)
        for _ in range(30):     # tin chung quyen (CW) khong thuoc pham vi: phai bi loai not_in_scope
            m_ = nz.choice(mins); sc = nz.randint(0, 59)
            out.append((fmt(day, m_, sc, nz.randint(0, 900)), x_msg(day, "CZZ2601", None, f"{m_//60:02d}:{m_%60:02d}:{sc:02d}", 0, 0, [(3450, 150000)], [(3500, 180000)])))
        out.sort(key=lambda r: r[0])
        rows = [(r, day, "QuoteMessage", pl) for r, pl in out]
        if faults:
            extra = []
            for (r, d_, c, pl) in rows[:: 97]:
                extra.append((r[:-1] + ("9" if r[-1] != "9" else "8"), d_, c, pl))   # trung lap
            extra += [(rows[40][0], day, None, "{not json"), (rows[80][0], day, "TradeMessage", json.dumps({"_type": "TradeMessage", "type": "trade", "symbol": "ZAA", "price": 1000, "quantity": 100}))]
            rows += extra
            rows.sort(key=lambda r: r[0])
            if di == 1:   # mat ket noi 3 phut (10:20-10:23) o phien 2
                lo, hi = fmt(day, 10 * 60 + 20, 0), fmt(day, 10 * 60 + 23, 0)
                rows = [r for r in rows if not (lo <= r[0] < hi)]
                con.execute("INSERT INTO collector_log(ts,level,event,detail) VALUES(?,?,?,?)", (lo, "WARN", "stream_closed", "mock outage"))
                con.execute("INSERT INTO collector_log(ts,level,event,detail) VALUES(?,?,?,?)", (hi, "INFO", "connected", "mock"))
        con.executemany("INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES(?,?,?,?)", rows)
    con.commit(); con.close()
    with open(os.path.splitext(db)[0] + "_ground_truth.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["trading_day", "symbol", "side", "start_slot", "theta", "held_at_close"]); w.writerows(gt)
    return len(gt)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/mock_raw_v3.db")
    ap.add_argument("--days", default="2026-11-02,2026-11-03,2026-11-04,2026-11-05,2026-11-06")
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--no-faults", action="store_true")
    a = ap.parse_args()
    n = run(a.db, a.days.split(","), a.seed, not a.no_faults)
    print("episodes:", n)
