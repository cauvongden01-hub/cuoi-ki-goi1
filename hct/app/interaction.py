"""UI state transitions and view filters; never persist to SQLite."""
import time
import pandas as pd
import streamlit as st
from .strings_vi import TABS


def queue_symbol(symbol):
    st.session_state["pending_symbol"] = symbol
    st.session_state["pending_chapter"] = TABS[1]
    st.session_state["playing"] = False
    st.session_state['pending_detail_view']='Diễn biến'


def select_row(table_key, symbols):
    value = st.session_state.get(table_key, {})
    selection=value.get('selection',{})
    cells=selection.get('cells',[])
    rows = [cells[0][0]] if cells else selection.get('rows',[])
    if rows and 0 <= rows[0] < len(symbols):
        queue_symbol(symbols[rows[0]])


def jump(chapter):
    st.session_state["chapter"] = chapter
    # Row selection and buttons share the same pending chapter transition.
    st.session_state["pending_chapter"] = chapter
    if chapter not in TABS[:2]: st.session_state["playing"] = False


def continue_to(chapter, table_key=None, symbols=()):
    """Prefer the current native table selection over a later detail dropdown."""
    jump(chapter)
    if chapter==TABS[1] and table_key:
        select_row(table_key,symbols)


def apply_pending():
    if 'pending_detail_view' in st.session_state:
        st.session_state['detail_view']=st.session_state.pop('pending_detail_view')
    if "pending_chapter" in st.session_state:
        st.session_state["chapter"] = st.session_state.pop("pending_chapter")
    if "pending_symbol" in st.session_state:
        symbol = st.session_state.pop("pending_symbol")
        st.session_state["detail_symbol"] = symbol
        st.session_state["compare_symbols"] = [symbol]


def playback_start(slots):
    if st.session_state.get("moment") == slots[-1]:
        st.session_state["moment"] = slots[0]
    st.session_state["playing"] = True
    st.session_state["next_tick"] = time.monotonic() + replay_interval()


def playback_stop():
    st.session_state["playing"] = False


def replay_interval():
    return 15 * 60 / st.session_state.get('replay_speed',60)


def playback_step(slots, now=None):
    """Called on fragment ticks, not by sleeping or a blocking loop."""
    now = time.monotonic() if now is None else now
    if not st.session_state.get("playing") or now < st.session_state.get("next_tick", 0):
        return False
    current = st.session_state.get("moment", slots[0])
    index = slots.index(current) if current in slots else 0
    st.session_state["moment"] = slots[min(index + 1, len(slots) - 1)]
    st.session_state["next_tick"] = now + replay_interval()
    if index + 1 >= len(slots) - 1:
        st.session_state["playing"] = False
        return True
    return False


def filter_scores(frame, side="all", band="all", alerts_only=False, search=""):
    result = frame.copy()
    if side != "all":
        result = result[result["side"] == side]
    if band != "all":
        result = result[result["band"] == band]
    if alerts_only:
        result = result[result["alert"].fillna(0).astype(bool)]
    if search.strip():
        result = result[result["symbol"].str.contains(search.strip().upper(), regex=False, na=False)]
    return result.sort_values(["s", "symbol"], ascending=[False, True], na_position="last").reset_index(drop=True)


def preview_weights(frame, weights):
    """The explicitly requested UI sandbox over stored F_R/F_T/F_D only."""
    total = sum(weights)
    if total <= 0 or not {"f_r", "f_t", "f_d"}.issubset(frame.columns):
        return pd.DataFrame()
    eligible = frame.dropna(subset=["f_r", "f_t", "f_d"]).copy()
    eligible["s_preview"] = 100 * sum(weight / total * eligible[key]
                                      for weight, key in zip(weights, ("f_r", "f_t", "f_d")))
    return eligible[["symbol", "s", "s_preview"]]
