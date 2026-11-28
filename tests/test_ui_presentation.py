"""UI-only formatting: no fake metrics, no missing-value text, immutable CSV."""
import html
import re
import pandas as pd

from hct.app.tables import table_style, display_frame
from hct.app.charts import auc_chart, chart_series, distribution
from hct.app.views import metric_table


def test_every_visible_missing_cell_uses_dash_and_input_csv_is_unchanged():
    frame=pd.DataFrame({'Mã':['ZAA','ZAB','ZAC'],'R':[None,1.2345678901,float('nan')],
                        'T':[None,None,None],'S':[23.456789,None,99.1234567],
                        'ΔS':[None,-.123456789,1.23456789],'Ghi chú':['None','nan','']})
    before=frame.copy(deep=True)
    csv=frame.to_csv(index=False)
    styled=table_style(frame,low=40,high=70)
    cells=[html.unescape(re.sub('<[^>]+>','',v)).strip() for v in re.findall(r'<td[^>]*>(.*?)</td>',styled.to_html(),re.S)]
    assert cells and '—' in cells
    assert not any(value.lower() in ('none','nan','nat','') for value in cells)
    assert '1.235' in cells and '23.5' in cells
    pd.testing.assert_frame_equal(frame,before)
    assert csv==frame.to_csv(index=False)


def test_best_metrics_use_full_precision_and_ci_is_only_formatted():
    methods=[dict(name=name,auc=a,brier=b,ci_low=lo,ci_high=hi,n_events=25,n_clusters=8,note='khoang_tin_cay_thieu_tin_cay')
             for name,a,b,lo,hi in [('S',.900041,.123456,.86123,.98123),('raw_Q',.900044,.14,None,None)]]
    frame=metric_table(methods)
    assert frame['AUC'].tolist()==[.900041,.900044]
    assert '[0,861 – 0,981]' in frame.iloc[0].tolist()
    styled=table_style(frame,best=True)
    styled._compute()
    # AUC values round to the same displayed number; highlight the true winner.
    assert ('background-color','#DDEFE7') in styled.ctx[(1,list(frame.columns).index('AUC'))]


def test_auc_brier_chart_does_not_invent_intervals_or_small_group_values():
    methods=[dict(name='S',auc=.9,brier=.1,ci_low=.8,ci_high=.95,n_events=30,n_clusters=18),
             dict(name='raw_Q',auc=.85,brier=.12,ci_low=None,ci_high=None,n_events=30,n_clusters=18)]
    fig=auc_chart(methods)
    assert len(fig.data)==4
    assert fig.data[0].error_y.array is not None
    assert all(trace.error_y.array is None for trace in fig.data[1:])
    for row in methods:
        row.update(n_events=4,auc=None,brier=None,ci_low=None,ci_high=None)
    small=auc_chart(methods)
    assert not small.data
    assert any('chưa kết luận' in a.text for a in small.layout.annotations)
    assert small.layout.xaxis.type=='category'
    assert [a.x for a in small.layout.annotations if a.text=='chưa kết luận']==[0,1,0,1]


def test_story_regions_and_gap_use_stored_values_only():
    frame=pd.DataFrame({'trading_date':['2026-11-17']*3,'slot':['09:45','09:46','09:47'],
                        'state':['CEIL']*3,'gap':[0,1,0],'q':[100,200,300],
                        's':[20.,30.,40.],'r':[None,1.,2.],'t':[None,0.,1.],
                        'd':[5,6,7],'delta_s':[None,-1.,2.],'alert':[0,0,1]})
    fig=chart_series(frame,25,35)
    assert fig.data[0].y[0]==20 and pd.isna(fig.data[0].y[1]) and fig.data[0].y[2]==40
    assert len([s for s in fig.layout.shapes if s.type=='rect'])==3
    assert all(trace.connectgaps is False for trace in fig.data if trace.mode=='lines')
    assert fig.data[0].customdata[0][1]=='—'
    assert fig.layout.font.family.startswith('Be Vietnam Pro')
    assert list(fig.layout.yaxis.range)==[0,100] and fig.layout.yaxis.autorange is False
    assert fig.layout.yaxis2.rangemode==fig.layout.yaxis3.rangemode=='tozero'
    assert list(fig.layout.xaxis.range)==['2026-11-17 09:00','2026-11-17 14:45']


def test_distribution_rug_hover_and_selected_symbol_follow_filtered_rows():
    frame=pd.DataFrame({'symbol':['ZAA','ZAB'],'side':['CEIL','FLOOR'],'s':[20.,80.],'q':[1234,5678]})
    fig=distribution(frame,{'q33':40,'q67':70},['ZAB'])
    assert sum(len(t.x) for t in fig.data if t.type=='histogram')==2
    points=[t for t in fig.data if t.type=='scatter']
    assert points[0].customdata[0][0]=='ZAA' and points[1].customdata[0][0]=='ZAB'
    assert any(s.type=='line' and s.x0==80 for s in fig.layout.shapes)


def test_native_table_serializes_dash_instead_of_none_nan():
    from streamlit.testing.v1 import AppTest
    from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
    app=AppTest.from_string('''
import pandas as pd
from hct.app.tables import render_table
render_table(pd.DataFrame({'Mã':['ZAA','ZAB'],'R':[None,1.23456789],'ΔS':[None,-.123456789],'Ghi chú':['None','nan']}))
''').run()
    assert not app.exception
    proto=app.dataframe[0].proto
    assert proto.placeholder=='—'
    displayed=convert_arrow_bytes_to_pandas_df(proto.arrow_data.styler.display_values)
    assert not any(str(value).lower() in ('none','nan','') for value in displayed.to_numpy().flatten())
    assert app.dataframe[0].value['R'].iloc[1]==1.23456789
