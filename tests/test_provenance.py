"""Source propagation and badges, using score-only fixtures (no evaluate/AUC)."""
from contextlib import closing
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from hct.config import load_config
from hct.sources.mock import generate_mock
from hct.data.clean import clean
from hct.data.provenance import raw_source
from hct.finance.grid import build_grid
from hct.analytics.pipeline import score_database
from hct.app.strings_vi import TEXT


@pytest.fixture(scope="module")
def scored_sources(tmp_path_factory):
    directory=tmp_path_factory.mktemp("source-score-only")
    # Synthetic replay tests both metadata paths; unmarked is a collector double.
    tagged=directory/'real_named_but_mock.db'
    generate_mock(tagged, days=['2026-11-02','2026-11-03'])
    unmarked=directory/'mock_named_but_real.db'
    shutil.copy2(tagged,unmarked)
    with closing(sqlite3.connect(unmarked)) as conn:
        conn.execute('PRAGMA application_id=0')
    results={}
    for source,raw in [('mock',tagged),('real',unmarked)]:
        cfg=deepcopy(load_config())
        cfg['source']='real' if source=='mock' else 'mock'  # Stale config must not win.
        db=directory/(source+'_hct.db')
        before=hashlib.sha256(raw.read_bytes()).digest()
        clean(raw,db,cfg)
        build_grid(db,raw,cfg)
        if source=='real':
            with closing(sqlite3.connect(db)) as conn,conn:
                conn.execute("UPDATE daily_volume SET source='mock'")  # Legacy metadata.
        result=score_database(db,raw,cfg)
        assert hashlib.sha256(raw.read_bytes()).digest()==before
        results[source]={'raw':raw,'db':db,'result':result}
    return results


@pytest.mark.parametrize('source',['mock','real'])
def test_source_propagates_from_raw_through_clean_and_score(scored_sources,source):
    item=scored_sources[source]
    assert raw_source(item['raw'])==source
    with closing(sqlite3.connect(item['db'])) as conn:
        identity,cfg=conn.execute('SELECT model_id,config_json FROM models').fetchone()
        assert identity.startswith(source+'-')
        assert json.loads(cfg)['source']==source
        assert conn.execute('SELECT DISTINCT source FROM daily_volume').fetchall()==[(source,)]
        assert conn.execute("SELECT DISTINCT value FROM data_quality WHERE metric='source_mock'").fetchall()==[(int(source=='mock'),)]
        assert conn.execute('SELECT COUNT(*) FROM observations').fetchone()[0]==0
        assert conn.execute('SELECT COUNT(*) FROM eval_results').fetchone()[0]==0


def test_source_metadata_does_not_change_scores_or_parameters(scored_sources):
    values=[]
    for source in ('mock','real'):
        with closing(sqlite3.connect(scored_sources[source]['db'])) as conn:
            columns=[row[1] for row in conn.execute('PRAGMA table_info(scores)') if row[1]!='model_id']
            values.append((conn.execute('SELECT '+','.join(columns)+' FROM scores ORDER BY trading_date,symbol,slot').fetchall(),
                           conn.execute('SELECT params_json FROM models').fetchone()[0]))
    assert values[0]==values[1]


@pytest.mark.parametrize('source',['mock','real'])
@pytest.mark.parametrize('with_models',[True,False])
def test_ui_badge_uses_actual_source(scored_sources,source,with_models,tmp_path,monkeypatch):
    db=tmp_path/'ui.db'
    shutil.copy2(scored_sources[source]['db'],db)
    if not with_models:
        with closing(sqlite3.connect(db)) as conn,conn:
            conn.execute('DELETE FROM models')
    elif source=='real':
        # Explicit model metadata overrides stale legacy quality flags.
        with closing(sqlite3.connect(db)) as conn,conn:
            conn.execute("UPDATE data_quality SET value=1 WHERE metric='source_mock'")
    monkeypatch.setenv('HCT_DB',str(db))
    st.cache_data.clear()
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'hct/app/main.py'),default_timeout=45).run()
    assert not app.exception and not app.error
    assert any('class="hct-source-pill mock"' in text.value and TEXT['source'] in text.value for text in app.markdown)==(source=='mock')
    assert any('class="hct-source-pill real"' in text.value and TEXT['source_real'] in text.value for text in app.markdown)==(source=='real')
    assert app.session_state['mock_source']==(source=='mock')
