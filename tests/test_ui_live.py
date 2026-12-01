"""FR-60 AppTest: empty/fresh/stale, source badges and replay speed."""
from contextlib import closing
from datetime import timedelta
import json
from pathlib import Path
import shutil
import sqlite3
import time

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from hct.db import init_db
from hct.live import LIVE_SCHEMA
from hct.timeutil import parse_ts, format_ts
from hct.app.strings_vi import TEXT
from tests.test_provenance import scored_sources

APP=Path(__file__).resolve().parents[1]/'hct/app/main.py'


def open_app(db,monkeypatch,now):
    # Populate the dedicated live fixture, keeping the replay fixture unchanged.
    live_db=Path(db).parent/'hct_live.db'
    if Path(db).resolve()!=live_db.resolve(): shutil.copy2(db,live_db)
    from hct import timeutil
    from hct.app import modes
    monkeypatch.setattr(timeutil,'now_vietnam',lambda:now)
    monkeypatch.setattr(modes,'now_vietnam',lambda:now)
    monkeypatch.setenv('HCT_DB',str(db))
    st.cache_data.clear()
    app=AppTest.from_file(str(APP),default_timeout=45).run()
    app.button_group(key='view_mode').set_value(TEXT['live_mode']).run()
    return app


def test_direct_empty_state(tmp_path,monkeypatch):
    db=init_db(tmp_path/'empty.db')
    app=open_app(db,monkeypatch,parse_ts('2026-11-03 10:00:00'))
    assert not app.exception and not app.error
    assert any(TEXT['live_empty'] in m.value for m in app.info)
    assert sum('hct-transport-live' in m.value and '● Trực tiếp, cập nhật lúc —' in m.value for m in app.markdown)==1
    assert app.selectbox(key='session_day').value=='2026-11-03'
    assert app.button(key='collector_start').disabled and app.button(key='collector_stop').disabled
    assert any('Chế độ Trực tiếp cần khóa API riêng' in item.value for item in app.caption)
    app.button(key='live_pause').click().run()
    assert app.session_state['live_paused'] and not app.exception
    assert any(TEXT['live_empty'] in m.value for m in app.info)
    app.button(key='live_pause').click().run()
    assert not app.session_state['live_paused'] and not app.exception
    app.button_group(key='view_mode').set_value(TEXT['replay_mode']).run()
    assert not any(button.key=='collector_start' for button in app.button)


@pytest.mark.parametrize('source',['mock','real'])
@pytest.mark.parametrize('old',[False,True])
def test_direct_fresh_or_stale_raw_liveness_and_badge(scored_sources,tmp_path,monkeypatch,source,old):
    db=tmp_path/'live.db'
    shutil.copy2(scored_sources[source]['db'],db)
    now=parse_ts('2026-11-03 14:59:00')
    event=now-timedelta(seconds=181 if old else 60)
    with closing(sqlite3.connect(db)) as conn,conn:
        row=conn.execute('SELECT model_id,config_json,params_json FROM models').fetchone()
        model={'model_id':row[0],'config':json.loads(row[1]),'params':json.loads(row[2])}
        conn.executescript(LIVE_SCHEMA)
        conn.execute('INSERT INTO live_checkpoint VALUES (1,?,?,?,?,?,?,?,?)',
                     ('not-opened','identity',123,'2026-11-03',json.dumps(model),'digest',format_ts(now),format_ts(event)))
    app=open_app(db,monkeypatch,now)
    assert not app.exception and not app.error
    assert any(TEXT['live_stale'] in m.value and 'role="alert"' in m.value for m in app.markdown)==old
    assert not any(TEXT['live_empty'] in m.value for m in app.markdown)
    assert sum('hct-transport-live' in m.value and '● Trực tiếp, cập nhật lúc 14:59:00' in m.value for m in app.markdown)==1
    assert any('class="hct-source-pill mock"' in text.value and TEXT['source'] in text.value for text in app.markdown)==(source=='mock')
    assert app.selectbox(key='session_day').disabled
    assert not app.select_slider
    assert app.button(key='live_pause') and not any(b.key=='play' for b in app.button)
    # Exercise the same scheduled full-read refresh path without sleeping.
    app.session_state['live_refresh_at']=time.monotonic()-31
    app.run()
    assert not app.exception and not app.error


def test_replay_speed_and_navigation_preserved(scored_sources,monkeypatch):
    from hct import timeutil
    monkeypatch.setattr(timeutil,'now_vietnam',lambda:parse_ts('2026-11-03 14:59:00'))
    monkeypatch.setenv('HCT_DB',str(scored_sources['mock']['db']))
    st.cache_data.clear()
    app=AppTest.from_file(str(APP),default_timeout=45).run()
    assert app.selectbox(key='replay_speed').options==['1x','10x','60x']
    for speed,interval in [(1,900),(10,90),(60,15)]:
        app.selectbox(key='replay_speed').select(speed).run()
        app.button(key='play').click().run()
        assert interval-3 <= app.session_state['next_tick']-time.monotonic() <= interval
        app.button(key='play').click().run()
    app.session_state['chapter']='Một mã'
    app.run()
    assert not app.exception and not app.error


def test_live_day_switch_back_to_saved_session(scored_sources,monkeypatch):
    # Today has no stored grid; replay must restore a saved date, not keep an invalid option.
    app=open_app(scored_sources['mock']['db'],monkeypatch,parse_ts('2026-11-04 10:00:00'))
    assert any(TEXT['live_empty'] in m.value for m in app.info)
    app.button_group(key='view_mode').set_value(TEXT['replay_mode']).run()
    assert not app.exception and not app.error
    assert app.selectbox(key='session_day').value=='2026-11-03'


def test_live_view_has_no_future_minute(scored_sources,monkeypatch):
    app=open_app(scored_sources['mock']['db'],monkeypatch,parse_ts('2026-11-03 10:00:00'))
    assert not app.exception and not app.error
    assert app.session_state['moment']=='10:00'
    assert not app.select_slider
