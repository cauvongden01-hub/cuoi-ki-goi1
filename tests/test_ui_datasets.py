"""Existing archived/live datasets can be selected without shell configuration."""
from contextlib import closing
import hashlib
import json
import shutil
import sqlite3

import streamlit as st
from streamlit.testing.v1 import AppTest

from hct.app.datasets import saved_verifications
from hct.app.strings_vi import TEXT
from tests.test_ui import APP


def test_discover_complete_archives_only(tmp_path):
    root=tmp_path/'data'
    for name,status in [('official_real_ok','complete'),('official_real_bad','failed')]:
        folder=root/name
        folder.mkdir(parents=True)
        (folder/'hct_official.db').touch()
        (folder/'manifest.json').write_text(json.dumps(dict(status=status,requested_days=['2026-11-17','2026-11-23'])),encoding='utf-8')
    assert list(saved_verifications(tmp_path))==['Kiểm chứng đã lưu · 2026-11-17 → 2026-11-23']


def test_default_archive_without_environment_and_existing_override(tmp_path,monkeypatch):
    from hct.app import datasets
    archived=(tmp_path/'archive.db').resolve()
    current=(tmp_path/'current.db').resolve()
    label='Kiểm chứng đã lưu'
    monkeypatch.setattr(datasets,'saved_verifications',lambda root:{label:archived})
    code=f'''from hct.app.datasets import dataset_picker
import streamlit as st
path, archived=dataset_picker({str(tmp_path)!r},{str(current)!r})
st.write(str(path))
'''
    app=AppTest.from_string(code).run()
    assert app.radio(key='dataset_source').value==label
    assert app.markdown[0].value==str(archived)
    code=f'''from hct.app.datasets import dataset_picker
import streamlit as st
path, archived=dataset_picker({str(tmp_path)!r},{str(archived)!r},explicit=True,live_path={str(current)!r})
st.write(str(path))
'''
    app=AppTest.from_string(code).run()
    assert app.radio(key='dataset_source').value==label
    app.radio(key='dataset_source').set_value('Dữ liệu đang theo dõi').run()
    assert app.markdown[0].value==str(current)


def test_ui_switches_saved_sessions_readonly(demo_run,tmp_path,monkeypatch):
    from hct.app import datasets
    archived=tmp_path/'archived.db'
    current=tmp_path/'current.db'
    shutil.copy2(demo_run['db'],archived)
    shutil.copy2(demo_run['db'],current)
    with closing(sqlite3.connect(current)) as conn,conn:
        conn.execute("DELETE FROM grid_states WHERE trading_date!='2026-11-03'")
        conn.execute("DELETE FROM scores WHERE trading_date!='2026-11-03'")
    label='Kiểm chứng đã lưu · năm phiên'
    monkeypatch.setattr(datasets,'saved_verifications',lambda root:{label:archived})
    monkeypatch.setenv('HCT_DB',str(current))
    st.cache_data.clear()
    before={path:hashlib.sha256(path.read_bytes()).digest() for path in (current,archived)}
    app=AppTest.from_file(str(APP),default_timeout=45).run()
    assert app.selectbox(key='session_day').options==['2026-11-03']
    app.radio(key='dataset_source').set_value(label).run()
    assert not app.exception and not app.error
    assert len(app.selectbox(key='session_day').options)==5
    app.selectbox(key='session_day').select('2026-11-04').run()
    assert not app.exception and not app.error
    assert app.radio(key='view_mode').options==[TEXT['replay_mode']]
    app.radio(key='dataset_source').set_value('Dữ liệu đang theo dõi').run()
    assert not app.exception and not app.error
    assert app.selectbox(key='session_day').options==['2026-11-03']
    assert TEXT['live_mode'] in app.radio(key='view_mode').options
    assert all(hashlib.sha256(path.read_bytes()).digest()==digest for path,digest in before.items())
