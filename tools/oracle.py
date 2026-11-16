"""Oracle: ham thuan tuy, doc lap, dung de sinh gia tri ky vong cho fixtures.
Khong phai ma san pham. Codex phai tu cai dat trong hct/finance va hct/analytics roi doi chieu voi fixtures.
Chi dung thu vien chuan + numpy.
"""
import math
import numpy as np

# ---------- trang thai so lenh (F1) ----------
def _num(x):
    """Chuyen gia/khoi luong thanh int; None neu rong/0/khong phai so."""
    if x is None or x == "":
        return None
    try:
        v = int(round(float(x)))
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None

def book_state(ceiling, floor, bids, asks):
    """bids/asks: list [(price, vol), ...] muc 1 truoc. Tra (state, q).
    state in CEIL, FLOOR, CONTESTED, NONE. So sanh so nguyen (F1)."""
    c, f = _num(ceiling), _num(floor)
    b1p, b1v = (_num(bids[0][0]), _num(bids[0][1])) if bids else (None, None)
    a1p, a1v = (_num(asks[0][0]), _num(asks[0][1])) if asks else (None, None)
    ask_empty = a1p is None or a1v is None
    bid_empty = b1p is None or b1v is None
    if c and b1p == c and b1v:
        if ask_empty:
            return "CEIL", b1v
        if a1p == c:
            return "CONTESTED", None
    if f and a1p == f and a1v:
        if bid_empty:
            return "FLOOR", a1v
        if b1p == f:
            return "CONTESTED", None
    return "NONE", None

# ---------- thanh phan R, T, D (F2-F5) ----------
def features(slots, i, w, vbar):
    """slots: list dict {state, q, gap(bool)} theo day slot HOP LE (da bo nghi trua, 1 phan tu = 1 phut).
    Tra dict: status, side, d, t, r. status OK hoac NOT_SCORED_<ly do>."""
    s = slots[i]
    if s.get("gap"):
        return {"status": "NOT_SCORED_GAP"}
    if s["state"] == "CONTESTED":
        return {"status": "NOT_SCORED_CONTESTED"}
    if s["state"] not in ("CEIL", "FLOOR"):
        return {"status": "NOT_SCORED_NOT_AT_LIMIT"}
    side = s["state"]
    j = i
    has_gap = False
    while j - 1 >= 0 and (slots[j - 1]["state"] == side or slots[j - 1].get("gap")):
        j -= 1
        if slots[j].get("gap"):
            has_gap = True
    while slots[j].get("gap"):
        j += 1
    d = i - j                      # so phut tu slot dau chuoi den t (slot dau: d=0)
    out = {"side": side, "d": d}
    if has_gap:
        return {**out, "status": "NOT_SCORED_GAP"}
    if d < w:
        return {**out, "status": "NOT_SCORED_YOUNG"}
    if vbar is None or vbar <= 0:
        return {**out, "status": "NOT_SCORED_NO_HISTORY"}
    q, q0 = s["q"], slots[i - w]["q"]
    return {**out, "status": "OK", "t": math.log(q / q0), "r": q / vbar}

# ---------- ECDF trung binh hang, chan bien (F6) ----------
def ecdf_midrank(train, x):
    tr = np.sort(np.asarray(train, float))
    x = min(max(x, tr[0]), tr[-1])
    lt = np.searchsorted(tr, x, "left")
    le = np.searchsorted(tr, x, "right")
    return (lt + 0.5 * (le - lt)) / len(tr)

def score(fr, ft, fd, weights=(1/3, 1/3, 1/3)):
    return 100.0 * (weights[0] * fr + weights[1] * ft + weights[2] * fd)

def bands(train_s):
    return float(np.percentile(train_s, 33)), float(np.percentile(train_s, 67))

def band_of(s, q33, q67):
    return "MANH" if s >= q67 else ("TRUNG_BINH" if s >= q33 else "MONG")

# ---------- thang do danh gia (F7, F10) ----------
def auc(scores, labels):
    sc, y = np.asarray(scores, float), np.asarray(labels, int)
    pos, neg = sc[y == 1], sc[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return None                # khong tinh duoc (mot lop)
    gt = sum((p > neg).sum() + 0.5 * (p == neg).sum() for p in pos)
    return float(gt / (len(pos) * len(neg)))

def brier(p, y):
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))

def imbalance3(side_vols):
    """F11: vol muc 1 / tong vol 3 muc cua phia dang xep hang (mua o tran, ban o san)."""
    tot = sum(v or 0 for v in side_vols[:3])
    return None if tot <= 0 else (side_vols[0] or 0) / tot
