"""Read-only display helpers; official calculations remain in their existing modules."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from hct.finance.features import features
from .strings_vi import TEXT as T, SIDES, BANDS, FLOOR_BANDS, STATUS, COLUMNS, QUALITY, REASONS

def band_text(band, side):
    return (FLOOR_BANDS if side == "FLOOR" else BANDS).get(band, "")

def quality_frame(frame):
    frame = frame.copy()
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

def chart_series(frame, low=None, high=None):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=.08,
                        subplot_titles=(T["queue"], T["score"]))
    x = [f"{row.trading_date} {row.slot}" for row in frame.itertuples()]
    hover = frame[["q", "r", "t", "d", "delta_s"]].to_numpy()
    for side, color in (("CEIL", "#7352ba"), ("FLOOR", "#bc6435")):
        mask = (frame["state"] == side) & (frame["gap"] == 0)
        fig.add_trace(go.Scatter(x=x, y=frame["q"].where(mask), name=SIDES[side], mode="lines", connectgaps=False, line={"color": color}, customdata=hover, hovertemplate=T["hover_queue"]), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=frame["s"].where(frame["gap"] == 0), name="S", connectgaps=False,
                             line={"color": "#8656cf"}, customdata=hover, hovertemplate=T["hover_score"]), row=2, col=1)
    for value in (low, high):
        if value is not None:
            fig.add_hline(y=value, line_dash="dot", line_color="#8b99a4", row=2, col=1)
    alerts = frame["alert"].fillna(0).astype(bool)
    fig.add_trace(go.Scatter(x=[v for v, a in zip(x, alerts) if a], y=frame.loc[alerts, "s"],
                             mode="markers", marker={"symbol": "triangle-down", "color": "#b24039", "size": 9}, name=T["alert"], customdata=hover[alerts.to_numpy()], hovertemplate=T["hover_score"]), row=2, col=1)
    gaps = frame["gap"].astype(bool)
    fig.add_trace(go.Scatter(x=[v for v, gap in zip(x, gaps) if gap], y=[0] * int(gaps.sum()), mode="markers",
                             marker={"symbol": "x", "color": "#c47d20", "size": 9}, name=T["gap"]), row=2, col=1)
    day = frame.iloc[0]["trading_date"]
    for start, end, side in state_runs(frame):
        fig.add_vrect(x0=f"{day} {start}", x1=f"{day} {end}", fillcolor="#7352ba" if side == "CEIL" else "#bc6435",
                      opacity=.05, line_width=0, row="all", col=1)
    fig.update_layout(height=520, margin={"l": 30, "r": 20, "t": 40, "b": 20}, legend={"orientation": "h"},
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_yaxes(range=[0, 100], row=2, col=1)
    fig.update_xaxes(title_text=T["time_axis"], row=2, col=1)
    return fig


def distribution(frame, params):
    fig = go.Figure()
    labels = ["<40", "40–50", "50–60", "60–70", "70–80", "≥80"]
    for side, color in (("CEIL", "#a56bea"), ("FLOOR", "#f4b16d")):
        values = frame.loc[frame["side"] == side, "s"].dropna()
        ranges = pd.cut(values, [-float("inf"),40,50,60,70,80,float("inf")], labels=labels, right=False)
        fig.add_trace(go.Histogram(x=ranges.astype(str).tolist(), name=SIDES[side] + f" (n={len(values)})",
                                  marker_color=color,
                                  hovertemplate=T["hover_distribution"]))
    fig.update_layout(barmode="stack", height=320, bargap=.22,
                      xaxis_title=T["score_axis"], yaxis_title=T["count_axis"],
                      margin={"l": 12, "r": 12, "t": 55, "b": 35},
                      legend={"orientation":"h", "x":1, "xanchor":"right", "y":1.15, "yanchor":"bottom", "font":{"size":12}},
                      font={"family":"Segoe UI, Arial, sans-serif", "color":"#49365F", "size":13},
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(type="category",categoryorder="array",categoryarray=labels,gridcolor="#ecdef5",tickfont={"size":12})
    fig.update_yaxes(dtick=1, gridcolor="#ecdef5")
    return fig


def comparison_chart(frame, symbols):
    fig = go.Figure()
    for symbol, color in zip(symbols, ("#8752be", "#e8a15c", "#558e9e")):
        selected = frame[frame["symbol"] == symbol].sort_values("slot")
        hover = selected[["q", "r", "t", "d", "delta_s"]].to_numpy()
        fig.add_trace(go.Scatter(x=selected["slot"], y=selected["s"].where(selected["gap"] == 0),
                                 mode="lines", name=symbol, connectgaps=False, line={"color": color},
                                 customdata=hover, hovertemplate=T["hover_score"]))
    fig.update_layout(height=340, xaxis_title=T["time_axis"], yaxis_title="S", yaxis_range=[0,100],
                      legend={"orientation":"h"}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin={"l":20,"r":20,"t":15,"b":20})
    return fig


def auc_chart(methods):
    fig = go.Figure()
    for method, color in zip(methods, ("#9561cc", "#75a2aa", "#e3a66f", "#9d9dcb")):
        if method["auc"] is None:
            continue
        error = None
        if method["ci_low"] is not None:
            error = {"type":"data", "symmetric":False,
                     "array":[max(0,method["ci_high"]-method["auc"])],
                     "arrayminus":[max(0,method["auc"]-method["ci_low"])]}
        fig.add_trace(go.Bar(x=[method["name"]], y=[method["auc"]], name=method["name"],
                             marker_color=color, error_y=error, text=[f"{method['auc']:.4f}"], textposition="outside"))
    fig.update_layout(height=320, showlegend=False, yaxis_range=[0,1], yaxis_title=T["auc"],
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin={"l":15,"r":15,"t":15,"b":20})
    return fig

def metric_table(methods):
    rows = []
    for method in methods:
        note = method["note"]
        small = note == "chua_ket_luan"
        a = method["auc"]
        rows.append({T["method"]: method["name"], T["auc"]: T["small"] if small else f"{a:.4f}" if a is not None else T["one_class"],
                     T["brier"]: T["small"] if small else f"{method['brier']:.4f}" if method["brier"] is not None else "—",
                     T["ci"]: f"[{method['ci_low']:.2f}; {method['ci_high']:.2f}]" if method["ci_low"] is not None else "—",
                     T["events"]: method["n_events"], T["clusters"]: method["n_clusters"],
                     T["note"]: T["weak_ci"] if note == "khoang_tin_cay_thieu_tin_cay" else ""})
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
