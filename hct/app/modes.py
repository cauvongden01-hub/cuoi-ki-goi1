"""Read-only live health and refresh scheduling."""
from pathlib import Path
import html
import time
import streamlit as st
from hct.timeutil import now_vietnam, parse_ts
from .queries import read, version, latest_event
from .strings_vi import TEXT as T
from .help_texts import HELP


def live_state(path):
    if not Path(path).exists():
        return None
    stamp=version(path)
    exists=read(str(path),"SELECT name FROM sqlite_master WHERE type='table' AND name='live_checkpoint'",stamp=stamp)
    if exists.empty:
        return None
    frame=read(str(path),'SELECT * FROM live_checkpoint WHERE id=1',stamp=stamp)
    return frame.iloc[0].to_dict() if not frame.empty else None


def health(path, now=None):
    now=now or now_vietnam()
    day=now.date().isoformat()
    state=live_state(path)
    stamp=state['latest_event_ts'] if state and state['trading_date']==day else None
    updated=state['updated_at'] if state and state['trading_date']==day else None
    if stamp and parse_ts(stamp)>now:
        stamp=None
    if updated and parse_ts(updated)>now:
        updated=None
    if stamp is None and Path(path).exists():
        names=read(str(path),"SELECT name FROM sqlite_master WHERE type='table' AND name='book_events'",stamp=version(path))
        if not names.empty:
            stamp=latest_event(path,day,now.strftime('%Y-%m-%d %H:%M:%S'))
        updated=updated or stamp
    return {'stamp':stamp, 'updated':parse_ts(updated).strftime('%H:%M:%S') if updated else '—',
            'stale':stamp is not None and (now-parse_ts(stamp)).total_seconds()>180}


def mode_controls(path, status_area=None):
    from .transport import mode_changed
    choices=[T['replay_mode'],T['live_mode']]
    mode=st.radio(T['view_mode'],choices,horizontal=True,key='view_mode',on_change=mode_changed,help=HELP['mode'],label_visibility='collapsed')
    active=mode==T['live_mode']
    collector_area=None
    if active:
        with st.sidebar:
            collector_area=st.empty()
    paused=active and st.session_state.get('live_paused',False)
    @st.fragment(run_every=30 if active and not paused else None,key='live_health')
    def heartbeat():
        if collector_area is not None:
            from .collector_panel import render_collector
            with collector_area.container():
                render_collector()
        if status_area is not None:
            with status_area.container():
                display_health()
        else:
            display_health()

    def display_health():
        if not active:
            st.session_state.pop('live_refresh_at',None)
            return
        state=st.session_state.get('_frozen_live_view',{}).get('health') if paused else None
        state=state or health(path)
        st.caption(T['live_status'].format(stamp=state['updated']))
        if state['stamp'] is None:
            if status_area is None:
                st.info(T['live_empty'])
            else:
                st.markdown('<div class="hct-health-message" role="status" title="'+html.escape(T['live_empty'],quote=True)+'">Chưa có dữ liệu · xem Phát lại</div>',unsafe_allow_html=True)
        elif state['stale']:
            if status_area is None:
                st.warning(T['live_stale'])
            else:
                st.markdown('<div class="hct-health-message warning" role="alert">'+html.escape(T['live_stale'])+'</div>',unsafe_allow_html=True)
        now=time.monotonic()
        previous=st.session_state.setdefault('live_refresh_at',now)
        if not paused and now-previous>=30:
            st.session_state['live_refresh_at']=now
            st.rerun()
    heartbeat()
    return active
