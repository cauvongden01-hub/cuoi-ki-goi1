"""Glossary navigation, shared copy and complete short tables; mock DB only."""
import html
import re
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from hct.app.main import GLOSSARY,SUBTABS,TABS
from hct.app.help_texts import HELP
from hct.app.glossary import GLOSSARY_TABS
from tests.test_ui import APP,run_app
from tests.test_unified import unified,DAYS


@pytest.mark.parametrize('day',DAYS)
def test_glossary_is_its_own_page_and_preserves_context(unified,monkeypatch,day):
    import streamlit as st
    original=st.dataframe;quality_heights=[]
    def capture(frame,*args,**kwargs):
        if 'Chỉ số' in getattr(frame,'data',frame).columns: quality_heights.append(kwargs['height'])
        return original(frame,*args,**kwargs)
    monkeypatch.setattr(st,'dataframe',capture)
    app=run_app(unified,monkeypatch)
    app.selectbox(key='session_day').select(day).run()
    app.button(key='nav_1').click().run()
    symbol=app.selectbox(key='detail_symbol').value
    app.button(key='open_glossary').click().run()
    assert not app.exception and not app.error
    assert tuple(tab.label for tab in app.tabs)==GLOSSARY_TABS
    for sub in GLOSSARY_TABS:
        app.session_state['glossary_view']=sub
        app.run()
        assert not app.exception and not app.error
    assert app.session_state['chapter']==GLOSSARY
    assert app.selectbox(key='session_day').value==day
    tables=[e.proto.body for e in app.get('html') if 'data-glossary=' in e.proto.body]
    assert len(tables)==2
    assert len(re.findall('<tbody>(.*?)</tbody>',tables[0],re.S)[0].split('<tr>'))-1==10
    assert len(re.findall('<tbody>(.*?)</tbody>',tables[1],re.S)[0].split('<tr>'))-1==5
    cells=[html.unescape(re.sub('<[^>]+>','',c)).strip().lower() for t in tables for c in re.findall('<td[^>]*>(.*?)</td>',t,re.S)]
    assert not any(c in ('none','nan','') for c in cells)
    assert html.escape(HELP['q']) in tables[0]
    threshold=next(info.value for info in app.info if 'Ngưỡng đã lưu:' in info.value)
    assert '—' not in threshold
    app.button(key='continue_chapter').click().run()
    assert not app.exception and not app.error
    assert app.session_state['chapter']==TABS[1]
    assert app.selectbox(key='detail_symbol').value==symbol
    assert app.selectbox(key='session_day').value==day
    app.button(key='open_glossary').click().run()
    app.button(key='nav_0').click().run()
    app.session_state['market_view']='Chất lượng dữ liệu'
    app.run()
    assert not app.exception and not app.error
    assert tuple(tab.label for tab in app.tabs[:3])==SUBTABS[TABS[0]]
    quality=next(frame for frame in app.dataframe if 'Chỉ số' in frame.value)
    assert 'Mã đã thấy' in quality.value['Chỉ số'].tolist()
    assert quality_heights[-1]>=36*(len(quality.value)+1)


@pytest.mark.parametrize('rows',[3,12,13])
def test_short_table_fits_all_rows_and_long_table_announces_scroll(rows,monkeypatch):
    import streamlit as st
    original=st.dataframe;heights=[]
    def capture(frame,*args,**kwargs):
        heights.append(kwargs['height']);return original(frame,*args,**kwargs)
    monkeypatch.setattr(st,'dataframe',capture)
    app=AppTest.from_string(f'''
import pandas as pd
from hct.app.tables import render_table
render_table(pd.DataFrame({{'Mã':[str(i) for i in range({rows})]}}),height=90)
''').run()
    assert not app.exception
    assert (heights[-1]>=36*(rows+1))==(rows<=12)
    assert any('Cuộn để xem thêm' in caption.value for caption in app.caption)==(rows>12)


def test_unscored_disclosure_only_when_needed(monkeypatch):
    for status,expected in [('OK',False),('NOT_SCORED_YOUNG',True)]:
        frame=pd.DataFrame([dict(symbol='ZAA',trading_date='2026-11-06',slot='14:15',status=status,
            side='CEIL',q=100,r=1.,t=0.,d=5,s=50.,band='MONG',delta_s=0.,alert=0)])
        # Render the genuine market UI with a small in-memory projection.
        import hct.app.main as main
        monkeypatch.setattr(main,'_disclosure_fixture',frame,raising=False)
        app=AppTest.from_string('''
import streamlit as st
from hct.app.main import market,_disclosure_fixture
from hct.config import load_config
st.session_state['session_day']='2026-11-06'
market(_disclosure_fixture,{},load_config(),False,False)
''').run(timeout=30)
        assert not app.exception
        assert any('mã chưa đủ dữ liệu' in expander.label for expander in app.expander)==expected
        assert not any(tab.label=='Chưa chấm điểm' for tab in app.tabs)
