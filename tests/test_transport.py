"""Shared replay timeline and actual live freeze, entirely offline."""
from contextlib import closing
import hashlib
import shutil
import sqlite3
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from hct.app.main import TABS
from hct.app.transport import replay_slots
from hct.config import load_config
from hct.timeutil import parse_ts
from tests.test_ui import run_app,metrics_cells
from tests.test_ui_live import open_app
from tests.test_unified import unified,DAYS


def test_transport_toggle_steps_timer_and_end_boundary():
    app=AppTest.from_string('''
import streamlit as st
from hct.app.transport import render_transport
from hct.config import load_config
st.session_state['session_day']='2026-11-03'
render_transport(load_config(),False,scored=['14:15'])
''').run()
    assert not app.exception
    assert len(app.select_slider)==1
    app.button(key='replay_next').click().run()
    assert app.select_slider(key='moment').value=='14:45'
    assert app.button(key='replay_next').disabled
    assert 'Phát lại từ đầu' in app.button(key='play').label
    app.button(key='play').click().run()
    assert app.session_state['playing'] and app.select_slider(key='moment').value=='09:45'
    assert app.button(key='replay_back').disabled
    app.session_state['next_tick']=0;app.run()
    assert app.select_slider(key='moment').value=='10:00'
    app.button(key='play').click().run()
    app.session_state['next_tick']=0;app.run()
    assert not app.session_state['playing'] and app.select_slider(key='moment').value=='10:00'
    app.select_slider(key='moment').set_value('14:15').run()
    app.button(key='play').click().run()
    app.session_state['next_tick']=0;app.run()
    assert not app.session_state['playing'] and app.select_slider(key='moment').value=='14:45'
    assert replay_slots(load_config())[:-1]==load_config()['model']['observation_slots']
    preference=AppTest.from_string('''
import streamlit as st
from hct.app.transport import render_transport
from hct.config import load_config
st.session_state['session_day']='2026-11-03'
render_transport(load_config(),st.toggle('Live QA',key='qa_live'),scored=['14:15'])
''').run()
    preference.selectbox(key='replay_speed').select(10).run()
    preference.toggle(key='qa_live').set_value(True).run()
    preference.toggle(key='qa_live').set_value(False).run()
    assert not preference.exception
    assert preference.selectbox(key='replay_speed').value==10


@pytest.mark.parametrize('day',DAYS)
def test_shared_bar_across_chapters_and_frozen_official_results(unified,monkeypatch,day):
    before=hashlib.sha256(unified.read_bytes()).digest()
    app=run_app(unified,monkeypatch)
    app.selectbox(key='session_day').select(day).run()
    official=metrics_cells(app)
    app.select_slider(key='moment').set_value('10:15').run()
    symbol=app.selectbox(key='detail_symbol').value
    app.button(key='nav_1').click().run()
    assert app.select_slider(key='moment').value=='10:15'
    assert app.selectbox(key='detail_symbol').value==symbol
    app.button(key='play').click().run()
    app.session_state['next_tick']=0;app.run()
    assert app.select_slider(key='moment').value=='10:30'
    app.button(key='nav_2').click().run()
    assert not app.exception and not app.error
    assert app.select_slider(key='moment').disabled and app.button(key='play').disabled
    assert not app.session_state['playing']
    assert any('Kiểm chứng dùng cả 5 phiên, không phụ thuộc mốc giờ' in m.value for m in app.markdown)
    assert metrics_cells(app)==official
    app.button(key='nav_0').click().run()
    app.select_slider(key='moment').set_value('14:45').run()
    assert not app.exception and not app.error
    with closing(sqlite3.connect(unified)) as conn:
        last=conn.execute('SELECT MAX(slot) FROM scores WHERE trading_date=? AND slot<=?',(day,'14:45')).fetchone()[0]
    assert any('điểm đã lưu gần nhất' in m.value and last in m.value for m in app.markdown)
    assert app.selectbox(key='session_day').value==day
    assert hashlib.sha256(unified.read_bytes()).digest()==before


def test_live_freezes_projection_until_resume(demo_run,tmp_path,monkeypatch):
    db=tmp_path/'freeze.db';shutil.copy2(demo_run['db'],db)
    app=open_app(db,monkeypatch,parse_ts('2026-11-03 14:45:30'))
    replay=db;replay_before=hashlib.sha256(replay.read_bytes()).digest()
    db=db.parent/'hct_live.db'
    assert not app.exception and not app.error
    baseline=app.dataframe[0].value.copy();official=metrics_cells(app)
    app.button(key='live_pause').click().run()
    assert app.session_state['live_paused']
    assert app.button(key='live_pause').label=='Tiếp tục'
    with closing(sqlite3.connect(db)) as conn,conn:
        conn.execute("UPDATE scores SET s=1 WHERE trading_date='2026-11-03'")
    changed=hashlib.sha256(db.read_bytes()).digest()
    st.cache_data.clear();app.session_state['live_refresh_at']=0;app.run()
    pd.testing.assert_frame_equal(app.dataframe[0].value,baseline)
    assert metrics_cells(app)==official
    app.button(key='live_pause').click().run()
    assert not app.exception and not app.error and not app.session_state['live_paused']
    assert (app.dataframe[0].value['S']==1).all()
    assert metrics_cells(app)==official
    assert hashlib.sha256(db.read_bytes()).digest()==changed
    assert hashlib.sha256(replay.read_bytes()).digest()==replay_before
