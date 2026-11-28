"""One database, frozen official metrics, and all chapters on every date."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from hct.analytics.pipeline import score_database
from hct.app.strings_vi import TABS, TEXT
from hct.batch import build_batch
from hct.config import load_config
from tests.test_ui import APP,tab,metrics_cells
from hct.app.main import SUBTABS
from tests.test_compact_ui import assert_presentation

DAYS=['2026-11-17','2026-11-18','2026-11-19','2026-11-20','2026-11-23']


@pytest.fixture(scope='module')
def unified(demo_run,tmp_path_factory):
    path=tmp_path_factory.mktemp('unified')/'hct.db'
    shutil.copy2(demo_run['db'],path)
    with closing(sqlite3.connect(path)) as conn,conn:
        dates=[row[0] for row in conn.execute('SELECT DISTINCT trading_date FROM grid_states ORDER BY trading_date')]
        mapping=dict(zip(dates,DAYS))
        tables=[row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        for table in tables:
            columns={row[1] for row in conn.execute(f'PRAGMA table_info({table})')}
            if 'trading_date' in columns:
                for old,new in mapping.items():
                    conn.execute(f'UPDATE {table} SET trading_date=? WHERE trading_date=?',(new,old))
            for key in columns.intersection({'event_ts','recv_ts'}):
                for old,new in mapping.items():
                    conn.execute(f'UPDATE {table} SET {key}=replace({key},?,?) WHERE {key} LIKE ?',(old,new,old+'%'))
        for column in ('params_json','train_days','config_json'):
            value=conn.execute(f'SELECT {column} FROM models').fetchone()[0]
            for old,new in mapping.items():
                value=value.replace(old,new)
            conn.execute(f'UPDATE models SET {column}=?',(value,))
    return path


@pytest.mark.parametrize('day',DAYS)
def test_every_day_has_interactive_detail_and_constant_validation(unified,monkeypatch,day):
    monkeypatch.setenv('HCT_DB',str(unified))
    st.cache_data.clear()
    before=hashlib.sha256(unified.read_bytes()).digest()
    app=AppTest.from_file(str(APP),default_timeout=60).run()
    assert app.selectbox(key='session_day').value==DAYS[-1]
    assert len(app.selectbox(key='session_day').options)==5
    assert all(('train' if i<3 else 'test') in label for i,label in enumerate(app.selectbox(key='session_day').options))
    assert not any(radio.key=='dataset_source' for radio in app.radio)
    official=metrics_cells(app)
    app.selectbox(key='session_day').select(day).run()
    app.session_state['chapter']=TABS[1]
    app.run()
    assert not app.exception and not app.error
    assert app.session_state['chapter']==TABS[1]
    assert any(chart.proto.id.endswith('symbol_story') for chart in tab(app,TABS[1]).get('plotly_chart'))
    story=next(chart for chart in app.get('plotly_chart') if chart.proto.id.endswith('symbol_story'))
    spec=json.loads(story.proto.spec)
    assert any(value is not None for value in spec['data'][0]['y'])
    assert spec['layout']['yaxis']['range']==[0,100]
    symbols=app.selectbox(key='detail_symbol').options
    app.selectbox(key='detail_symbol').select(symbols[-1].split(' · ')[0]).run()
    app.session_state['chapter']=TABS[2]
    app.run()
    assert not app.exception and not app.error
    assert app.session_state['chapter']==TABS[2]
    assert len(metrics_cells(app))==24
    assert metrics_cells(app)==official
    assert any('Train:' in caption.value and 'Test:' in caption.value for caption in tab(app,TABS[2]).caption)
    for main,subs in SUBTABS.items():
        app.session_state['chapter']=main
        key={TABS[0]:'market_view',TABS[1]:'detail_view',TABS[2]:'validation_view'}[main]
        for sub in subs:
            app.session_state[key]=sub
            app.run()
            assert not app.exception and not app.error,(day,main,sub)
            assert_presentation(app)
    assert hashlib.sha256(unified.read_bytes()).digest()==before


def test_frozen_batch_preserves_model_metrics_and_never_fits(demo_run,tmp_path,monkeypatch):
    import hct.analytics.pipeline as pipeline
    def forbidden(*args,**kwargs):
        raise AssertionError('Frozen batch must not fit')
    monkeypatch.setattr(pipeline,'fit_ecdfs',forbidden)
    monkeypatch.setattr(pipeline,'fit_calibrator',forbidden)
    before=hashlib.sha256(demo_run['raw'].read_bytes()).digest()
    target=tmp_path/'unified.db'
    shutil.copy2(demo_run['db'],target)
    with closing(sqlite3.connect(target)) as old,old:
        old.execute('DELETE FROM scores')
    result=build_batch(demo_run['raw'],target,demo_run['db'],load_config())
    assert result['status']=='complete' and result['evaluation_unchanged']
    with closing(sqlite3.connect(target)) as actual,closing(sqlite3.connect(demo_run['db'])) as original:
        for table in ('models','scores','observations','eval_results','grid_states'):
            assert actual.execute(f'SELECT * FROM {table} ORDER BY rowid').fetchall()==original.execute(f'SELECT * FROM {table} ORDER BY rowid').fetchall()
    assert before==hashlib.sha256(demo_run['raw'].read_bytes()).digest()
    backup=Path(result['manifest']).parent/'previous_hct.db'
    with closing(sqlite3.connect(backup)) as previous:
        assert previous.execute('SELECT COUNT(*) FROM scores').fetchone()[0]==0


def test_frozen_observation_mismatch_refuses_publish(demo_run,tmp_path):
    prepared=tmp_path/'mismatch.db'
    shutil.copy2(demo_run['db'],prepared)
    with closing(sqlite3.connect(prepared)) as conn,conn:
        conn.execute('UPDATE grid_states SET q=q+1 WHERE state IN (\'CEIL\',\'FLOOR\')')
    with pytest.raises(ValueError,match='khác kiểm chứng'):
        score_database(prepared,demo_run['raw'],load_config(),frozen_model=demo_run['db'])


def test_indexed_latest_event_matches_reference_and_cutoff(demo_run):
    from hct.app.queries import latest_event
    with closing(sqlite3.connect(demo_run['db'])) as conn:
        days=[row[0] for row in conn.execute('SELECT DISTINCT trading_date FROM book_events')]
        for day in days:
            for cutoff in (None,day+' 10:00:00'):
                sql='SELECT MAX(event_ts) FROM book_events WHERE trading_date=?'+(' AND event_ts<=?' if cutoff else '')
                expected=conn.execute(sql,(day,cutoff) if cutoff else (day,)).fetchone()[0]
                assert latest_event(demo_run['db'],day,cutoff)==expected
