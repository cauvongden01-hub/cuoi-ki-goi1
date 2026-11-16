"""Pure features over the minute grid (lunch already excluded)."""
from math import log


def features(slots, i, w=5, vbar=None):
    if w < 1:
        raise ValueError("C?a s? ph?i l?n h?n 0")
    if not 0 <= i < len(slots):
        raise IndexError(i)
    current = slots[i]
    if current.get("gap"):
        return {"status": "NOT_SCORED_GAP"}
    side = current["state"]
    if side not in ("CEIL", "FLOOR"):
        reason = "CONTESTED" if side == "CONTESTED" else "NOT_AT_LIMIT"
        return {"status": "NOT_SCORED_" + reason}
    # Walk backwards without inspecting future slots. Gaps keep a streak alive,
    # but make that entire streak ineligible for training and scoring.
    start = i
    has_gap = False
    for index in range(i - 1, -1, -1):
        previous = slots[index]
        if previous.get("gap"):
            has_gap = True
        elif previous["state"] != side:
            break
        start = index
    while start < i and slots[start].get("gap"):
        start += 1
    result = {"side": side, "d": i - start}
    if has_gap:
        reason = "GAP"
    elif result["d"] < w:
        reason = "YOUNG"
    elif vbar is None or vbar <= 0:
        reason = "NO_HISTORY"
    else:
        return {**result, "status": "OK", "r": current["q"] / vbar,
                "t": log(current["q"] / slots[i-w]["q"])}
    return {**result, "status": "NOT_SCORED_" + reason}


def average_volume(daily_prices, trading_date, days=20, min_days=10):
    """Use only prior sessions, with regular matched volume (no deals)."""
    history = sorted((row for row in daily_prices if row["trading_date"] < trading_date),
                     key=lambda row: row["trading_date"])[-days:]
    volumes = [row["total_match_vol"] for row in history if row["total_match_vol"] is not None]
    if len(volumes) < min_days or not volumes:
        return None
    return sum(volumes) / len(volumes)


def imbalance3(side_vols):
    values = [(volume or 0) for volume in side_vols[:3]]
    total = sum(values)
    # TODO(decision): spec 03 section 5 says zero; AC-1 fixture and oracle
    # require None for an empty book. Follow the acceptance fixture pending clarification.
    return values[0] / total if total > 0 else None
