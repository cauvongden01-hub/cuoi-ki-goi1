"""Read-only live health and refresh scheduling."""
from pathlib import Path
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
    mode=st.segmented_control(T['view_mode'],choices,default=choices[0],required=True,key='view_mode',
                              on_change=mode_changed,help=HELP['mode'],label_visibility='collapsed',width='stretch')
    if mode!=T['live_mode']: st.session_state.pop('live_refresh_at',None)
    return mode==T['live_mode']
