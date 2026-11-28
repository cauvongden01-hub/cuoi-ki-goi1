"""Bounded tab presentation, shared explanations, observed alert rows."""
import html,re
import pandas as pd
import pytest
from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
from hct.app.help_texts import HELP
from hct.app.tab_views import alert_history,paired_chart
from hct.app.glossary import terms_html
from tests.test_ui import run_app


def assert_presentation(app):
    assert not app.exception and not app.error
    charts=list(app.get('plotly_chart'))
    notes=[m.value for m in app.markdown if 'class="hct-chart-notes"' in m.value]
    assert len(charts)==len(notes)
    assert all('Cách đọc:' in n and 'Cho thấy:' in n and n.count('<p>')==2 for n in notes)
    table_notes=[m.value for m in app.markdown if 'class="hct-table-notes"' in m.value]
    assert len(table_notes)>=len(app.dataframe)
    assert sum('class="hct-footer"' in m.value for m in app.markdown)==1
    for frame in app.dataframe:
        cells=convert_arrow_bytes_to_pandas_df(frame.proto.arrow_data.styler.display_values)
        assert not any(str(c).strip().lower() in ('none','nan','') for c in cells.to_numpy().flatten())
    for element in app.get('html'):
        cells=re.findall('<td[^>]*>(.*?)</td>',element.proto.body,re.S)
        assert not any(html.unescape(re.sub('<[^>]+>','',c)).strip().lower() in ('none','nan','') for c in cells)


def test_shared_tooltips_and_single_footer_with_sidebar(demo_run,monkeypatch):
    app=run_app(demo_run['db'],monkeypatch)
    assert_presentation(app)
    assert len(app.sidebar.button)==4 and app.selectbox(key='replay_speed')
    assert app.button(key='continue_chapter')
    for kind in ('metric','selectbox','multiselect','select_slider','slider','checkbox','text_input','button_group','button','toggle'):
        assert all(e.proto.help for e in app.get(kind)),kind
    assert all(e.proto.help for e in app.get('download_button'))
    keys=('q','r','t','d','s','delta_s','band','alert','ceil','floor')
    markup=terms_html(keys,'indicators')
    assert all(html.escape(HELP[k]) in markup for k in keys)


def test_alert_projection_matches_existing_future_window_semantics():
    rows=pd.DataFrame([dict(slot=f'09:{i:02d}',state='CEIL',gap=0,alert=int(i==15),s=70.,delta_s=-5.) for i in range(15,34)])
    rows.loc[3,'state']='NONE'; rows.loc[3,'gap']=1
    rows.loc[5,'state']='NONE'
    result=alert_history(rows,15)
    assert result.iloc[0]['Phút rời biên']==5
    assert result.iloc[0]['Sau 15 phút']=='Có rời biên'
    assert result.iloc[0]['Ghi chú']=='Có mốc mất dữ liệu'
    result=alert_history(rows.iloc[:10],15)
    assert result.iloc[0]['Sau 15 phút']=='Chưa đủ mốc tiếp theo'
    assert result.iloc[0]['Phút rời biên'] is None


def test_pair_chart_is_saved_values_and_intervals_only():
    rows=[dict(baseline='raw_Q',delta_auc=.02,ci_low=-.04,ci_high=.12)]
    fig=paired_chart(rows)
    assert fig.data[0].x[0]==.02
    assert fig.data[0].error_x.array[0]==pytest.approx(.1)
    assert fig.data[0].error_x.arrayminus[0]==pytest.approx(.06)
    assert any(s.x0==0 and s.x1==0 for s in fig.layout.shapes)
