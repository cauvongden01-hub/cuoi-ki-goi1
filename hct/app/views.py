"""Read-only display helpers; official calculations remain in their existing modules."""
import pandas as pd
from hct.finance.features import features
from .strings_vi import TEXT as T, SIDES, BANDS, FLOOR_BANDS, STATUS, COLUMNS, QUALITY, REASONS

def band_text(band, side):
    return (FLOOR_BANDS if side == "FLOOR" else BANDS).get(band, "")

def quality_frame(frame):
    frame = frame.copy()
    if frame.empty:
        return pd.DataFrame(columns=[COLUMNS.get('metric','metric'),COLUMNS.get('value','value')])
    frame["metric"] = frame["metric"].map(lambda m: QUALITY.get(m, REASONS.get(m.split(":")[-1], m)))
    return frame.rename(columns=COLUMNS)

def present_scores(frame):
    keys = [key for key in ("symbol", "side", "q", "r", "t", "d", "s", "band", "delta_s", "alert") if key in frame]
    display = frame[keys].copy()
    display["band"] = [band_text(band, side) for band, side in zip(frame["band"], frame["side"])]
    display["side"] = frame["side"].map(SIDES)
    display["alert"] = frame["alert"].map(lambda flag: T["alert"] if flag else "")
    return display.rename(columns=COLUMNS)

def state_runs(frame):
    start, previous = None, None
    for _, row in frame.iterrows():
        state = row["state"] if not row["gap"] else "NONE"
        if state != previous:
            if previous in ("CEIL", "FLOOR"):
                yield start, row["slot"], previous
            start, previous = row["slot"], state
    if previous in ("CEIL", "FLOOR"):
        yield start, frame.iloc[-1]["slot"], previous

from .charts import chart_series, distribution, comparison_chart, auc_chart, sensitivity_chart


def metric_table(methods):
    rows = []
    for method in methods:
        note = method["note"]
        small = note == "chua_ket_luan"
        a = method["auc"]
        rows.append({T["method"]: method["name"], T["auc"]: T["small"] if small else a if a is not None else T["one_class"],
                     T["brier"]: T["small"] if small else method['brier'] if method["brier"] is not None else "—",
                     T["ci"]: f"[{method['ci_low']:.3f} – {method['ci_high']:.3f}]".replace('.',',') if method["ci_low"] is not None else "—",
                     T["events"]: method["n_events"], T["clusters"]: method["n_clusters"]})
    return pd.DataFrame(rows)

def fallback_scores(grid, window):
    records = []
    for _, group in grid.groupby(["trading_date", "symbol"], sort=True):
        sequence = group.sort_values("slot").to_dict("records")
        for index, slot in enumerate(sequence):
            values = features(sequence, index, window)
            records.append({**slot, "side": slot["state"], "d": values.get("d"), "r": None, "t": None,
                            "s": None, "band": None, "delta_s": None, "alert": 0, "status": values["status"]})
    return pd.DataFrame(records)
