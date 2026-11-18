"""Three-tab, read-only simulation dashboard. Run with streamlit run."""
from datetime import datetime
import json
import logging
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from hct.app.queries import table
from hct.app.strings_vi import TEXT as T, TABS, SIDES, BANDS, FLOOR_BANDS, STATUS, COLUMNS, QUALITY, REASONS, ALERT_COLUMNS
from hct.config import load_config
from hct.finance.features import features
from hct.timeutil import now_vietnam, parse_ts


def band_text(band, side):
    return (FLOOR_BANDS if side == "FLOOR" else BANDS).get(band, "")


def download(frame, name, key):
    labelled = frame.copy()
    labelled.insert(0, "nguon", T["source"])
    st.download_button(T["csv"].format(name=name), labelled.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"{key}.csv", mime="text/csv", key=key)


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
    for side, color in (("CEIL", "#7352ba"), ("FLOOR", "#bc6435")):
        mask = (frame["state"] == side) & (frame["gap"] == 0)
        fig.add_trace(go.Scatter(x=x, y=frame["q"].where(mask), name=SIDES[side], mode="lines", connectgaps=False, line={"color": color}), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=frame["s"].where(frame["gap"] == 0), name="S", connectgaps=False,
                             line={"color": "#365f8d"}), row=2, col=1)
    for value in (low, high):
        if value is not None:
            fig.add_hline(y=value, line_dash="dot", line_color="#8b99a4", row=2, col=1)
    alerts = frame["alert"].fillna(0).astype(bool)
    fig.add_trace(go.Scatter(x=[v for v, a in zip(x, alerts) if a], y=frame.loc[alerts, "s"],
                             mode="markers", marker={"symbol": "triangle-down", "color": "#b24039", "size": 9}, name=T["alert"]), row=2, col=1)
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


def render(path, cfg):
    st.title(T["title"])
    st.caption(T["subtitle"])
    st.warning(T["source"])
    st.caption(T["disclaimer"])
    if not path.exists():
        st.info(T["missing"])
        return
    models = table(path, "models")
    scores = table(path, "scores")
    grid = table(path, "grid_states")
    if st.button(T["refresh"]):
        st.cache_data.clear()
        st.rerun()
    params, model_cfg = {}, {}
    if not models.empty:
        params = json.loads(models.iloc[0]["params_json"])
        model_cfg = json.loads(models.iloc[0]["config_json"])
    if model_cfg and model_cfg.get("source") != "mock":
        st.error(T["unknown_source"])
        return
    if models.empty:
        st.info(T["no_model"])
        if not grid.empty:
            scores = fallback_scores(grid, cfg["features"]["w_minutes"])
    if scores.empty:
        st.info(T["empty"])
        return
    dates = sorted(scores["trading_date"].unique())
    day = st.selectbox(T["date"], dates, index=len(dates)-1)
    daily = scores[scores["trading_date"] == day]
    daily_grid = grid[grid["trading_date"] == day]
    quality = table(path, "data_quality", where="trading_date=?", params=(day,))
    tabs = st.tabs(TABS)
    with tabs[0]:
        slots = sorted(daily["slot"].unique())
        slot = st.select_slider(T["time"], options=slots, value=slots[-1])
        current = daily[daily["slot"] == slot]
        metrics = st.columns(4)
        for column, label, value in zip(metrics, ("ceil_count", "floor_count", "thin_count", "alert_count"),
                                        ((current["side"] == "CEIL").sum(), (current["side"] == "FLOOR").sum(),
                                         (current["band"] == "MONG").sum(), current["alert"].fillna(0).sum())):
            column.metric(T[label], int(value))
        left, right = st.columns(2)
        side_filter = left.selectbox(T["side"], [T["all"], SIDES["CEIL"], SIDES["FLOOR"]])
        filter_bands = FLOOR_BANDS if side_filter == SIDES["FLOOR"] else BANDS
        band_filter = right.selectbox(T["band"], [T["all"], *filter_bands.values()])
        eligible = current[current["status"] == "OK"] if not models.empty else current[current["side"].isin(["CEIL", "FLOOR"])]
        if side_filter != T["all"]:
            eligible = eligible[eligible["side"] == next(k for k, v in SIDES.items() if v == side_filter)]
        if band_filter != T["all"]:
            eligible = eligible[eligible["band"] == next(k for k, v in filter_bands.items() if v == band_filter)]
        display = present_scores(eligible.sort_values("s", ascending=False))
        st.dataframe(display, hide_index=True, use_container_width=True)
        download(display, TABS[0], "current")
        with st.expander(T["not_scored"]):
            rejected = current[current["status"] != "OK"][["symbol", "status"]].copy()
            rejected["status"] = rejected["status"].map(STATUS).fillna(T["no_limit"])
            st.dataframe(rejected.rename(columns=COLUMNS), hide_index=True, use_container_width=True)
        with st.expander(T["quality"]):
            if not quality.empty:
                st.dataframe(quality_frame(quality), hide_index=True, use_container_width=True)
            latest = table(path, "book_events", where="trading_date=?", params=(day,))
            if not latest.empty:
                stamp = latest["event_ts"].max()
                st.caption(T["latest"].format(stamp=stamp))
                now = now_vietnam()
                if now.date().isoformat() == day and any(start <= now.strftime("%H:%M") <= end for start, end in cfg["grid"]["sessions"]) and (now - parse_ts(stamp)).total_seconds() > 300:
                    st.warning(T["stale"])
        with st.expander(T["guide"]):
            st.write(T["guide_body"])
    with tabs[1]:
        symbols = sorted(daily_grid["symbol"].unique())
        ranked = daily.dropna(subset=["s"]).sort_values("s", ascending=False)
        default = ranked.iloc[0]["symbol"] if not ranked.empty else symbols[0]
        symbol = st.selectbox(T["symbol"], symbols, index=symbols.index(default))
        sequence = daily_grid[daily_grid["symbol"] == symbol].sort_values("slot")
        detail = daily[daily["symbol"] == symbol]
        if not sequence["state"].isin(["CEIL", "FLOOR"]).any():
            st.info(T["no_limit"])
        merged = sequence.merge(detail[["slot", "r", "t", "d", "s", "band", "delta_s", "alert"]], on="slot", how="left")
        st.plotly_chart(chart_series(merged, params.get("q33"), params.get("q67")), use_container_width=True)
        st.caption(T["gap"])
        st.dataframe(merged[["slot", "q", "r", "t", "d", "s", "gap"]].rename(columns=COLUMNS), hide_index=True, use_container_width=True)
        scored = detail.dropna(subset=["s"])
        if not scored.empty:
            row = scored.sort_values("slot").iloc[-1]
            st.write(T["explain"].format(symbol=symbol, side=SIDES[row["side"]], d=row["d"], r=row["r"],
                                        trend=T["growing"] if row["t"] >= 0 else T["shrinking"], change=abs(math.expm1(row["t"])) * 100,
                                        window=model_cfg.get("features", cfg["features"])["w_minutes"], s=row["s"], band=band_text(row["band"], row["side"])))
        else:
            st.info(T["no_score_detail"])
    with tabs[2]:
        evaluation = params.get("evaluation") if not models.empty else None
        if not evaluation:
            st.info(T["no_evaluate"])
        else:
            st.info(evaluation["conclusion"])
            st.subheader(T["metrics"])
            comparison = metric_table(evaluation["groups"]["all"])
            st.dataframe(comparison, hide_index=True, use_container_width=True)
            download(comparison, T["metrics"], "comparison")
            st.subheader(T["by_scope"])
            grouped = []
            for scope, methods in evaluation["groups"].items():
                if scope != "all":
                    row = next(row for row in methods if row["name"] == "S")
                    grouped.append({T["scope"]: SIDES.get(scope, scope), T["auc"]: row["auc"], T["events"]: row["n_events"],
                                    T["note"]: T["small"] if row["note"] == "chua_ket_luan" else T["one_class"] if row["auc"] is None else ""})
            groups = pd.DataFrame(grouped)
            st.dataframe(groups, hide_index=True, use_container_width=True)
            st.bar_chart(groups.dropna(subset=[T["auc"]]).set_index(T["scope"])[T["auc"]])
            download(groups, T["by_scope"], "groups")
            st.subheader(T["alerts"])
            alerts = evaluation["alert"]
            if alerts["note"]:
                st.info(T["small"])
            alert_frame = pd.DataFrame([{label: alerts[key] for key, label in ALERT_COLUMNS.items()}])
            st.dataframe(alert_frame, hide_index=True, use_container_width=True)
            download(alert_frame, T["alerts"], "alerts")
            st.subheader(T["sensitivity"])
            variants = pd.DataFrame(evaluation["sensitivity"]).rename(columns=COLUMNS)
            st.dataframe(variants, hide_index=True, use_container_width=True)
            download(variants, T["sensitivity"], "sensitivity")
            if evaluation["sensitivity_range"]:
                low, high = evaluation["sensitivity_range"]
                st.write(T["sensitivity_range"].format(low=low, high=high))
            st.caption(T["stable"] if evaluation["sensitivity_order_stable"] else T["unstable"])
            st.subheader(T["quality"])
            all_quality = table(path, "data_quality")
            if not all_quality.empty:
                display_quality = quality_frame(all_quality)
                st.dataframe(display_quality, hide_index=True, use_container_width=True)
                download(display_quality, T["quality"], "quality")
            st.caption(T["rest_unavailable"])
        st.subheader(T["limits"])
        st.write(T["limits_body"].format(n_test_days=len(params.get("test_days", [])) or cfg["validation"]["n_test_days"]))


def main():
    st.set_page_config(page_title=T["title"], page_icon="◈", layout="wide")
    try:
        cfg = load_config()
        path = Path(os.environ.get("HCT_DB", ROOT / cfg["paths"]["hct_db"]))
        render(path, cfg)
    except Exception:
        logging.getLogger(__name__).exception("Dashboard query/render failure")
        st.error(T["error"])


if __name__ == "__main__":
    main()
