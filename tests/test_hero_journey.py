"""Native chapter navigation and hero values; no financial transformations."""
import re
import pytest
from streamlit.testing.v1 import AppTest
from tests.test_ui import run_app
from hct.app.strings_vi import TABS


def test_journey_after_native_table_selection_keeps_symbol_and_day(demo_run,monkeypatch):
    import json
    app=run_app(demo_run['db'],monkeypatch)
    day=app.selectbox(key='session_day').value
    frame=app.tabs[0].dataframe[0]
    target=frame.value.iloc[-1]['Mã']
    states=app._tree.get_widget_states()
    widget=next((w for w in states.widgets if w.id==frame.proto.id),None)
    if widget is None:
        widget=states.widgets.add(id=frame.proto.id)
    widget.string_value=json.dumps({'selection':{'rows':[len(frame.value)-1],'columns':[],'cells':[]}})
    app._run(states)
    app.button(key='nav_0').click().run()
    app.button(key='continue_1').click().run()
    assert not app.exception and not app.error
    assert app.session_state['chapter']==TABS[1]
    assert app.selectbox(key='detail_symbol').value==target
    assert app.selectbox(key='session_day').value==day
    app.button(key='continue_2').click().run()
    assert app.session_state['chapter']==TABS[2]
    assert app.selectbox(key='detail_symbol').value==target
    assert app.selectbox(key='session_day').value==day


def test_hero_updates_to_same_counts_as_filtered_market(demo_run,monkeypatch):
    app=run_app(demo_run['db'],monkeypatch)
    def check():
        markup=next(item.value for item in app.markdown if 'data-hero-count=' in item.value)
        actual=[int(n) for n in re.findall(r'data-hero-count="(?:ceil|floor|alerts)">(\d+)',markup)]
        assert actual==[int(app.tabs[0].metric[i].value) for i in (0,1,3)]
        assert app.select_slider(key='moment').value in markup
    check()
    app.select_slider(key='moment').set_value(app.select_slider(key='moment').options[1]).run()
    app.selectbox(key='side_filter').select('FLOOR').run()
    check()
    app.text_input(key='symbol_search').set_value('NO-SUCH-SYMBOL').run()
    check()
    assert not app.exception and not app.error


@pytest.mark.parametrize('selection',[{'rows':[0],'cells':[]},{'rows':[],'cells':[[0,'Mã']]}])
def test_continue_prefers_current_table_selection_over_changed_detail(selection):
    # AppTest drops unknown dataframe state on a later run; keep the persisted
    # frontend selection explicitly, as observed in the real headless browser.
    app=AppTest.from_string('''
import streamlit as st
from hct.app.main import journey
from hct.app.interaction import apply_pending
from hct.app.strings_vi import TABS
st.session_state.setdefault('chapter',TABS[0])
st.session_state.setdefault('detail_symbol','VRC')
st.session_state.setdefault('session_day','2026-11-23')
st.session_state.setdefault('book_selection',{'selection':SELECTION})
apply_pending()
st.tabs(TABS,key='chapter',on_change='rerun')
journey(1,'book_selection',['DCL','VRC'])
'''.replace('SELECTION',repr(selection))).run()
    app.button(key='continue_1').click().run()
    assert not app.exception
    assert app.session_state['chapter']==TABS[1]
    assert app.session_state['detail_symbol']=='DCL'
    assert app.session_state['session_day']=='2026-11-23'


@pytest.mark.parametrize('mock',[False,True])
def test_source_pill_has_one_surface_and_jump_requests_outer_rerun(mock):
    app=AppTest.from_string('''
import streamlit as st
from hct.app.main import hero
from hct.app.interaction import jump
hero(['2026-11-23'],source='real',mock=MOCK)
st.button('Next',on_click=jump,args=('target',))
'''.replace('MOCK',str(mock))).run()
    markup=next(item.value for item in app.markdown if 'hct-source-pill' in item.value)
    assert 'hct-source-dot' in markup and 'role="status"' in markup
    assert ('DỮ LIỆU MÔ PHỎNG' in markup)==mock
    assert ('DỮ LIỆU THẬT' in markup)==(not mock)
    assert not app.info and not app.warning
    app.button[1].click().run()
    assert app.session_state['pending_chapter']=='target'
