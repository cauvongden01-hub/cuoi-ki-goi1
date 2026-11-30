"""Focused regressions: fake processes, stored/mock data, display only."""
import copy
import json
import pandas as pd
import pytest
from hct.app.collector_control import WEEKEND, OUTSIDE
from hct.app.collector_panel import empty_live_message,reason_text
from hct.timeutil import parse_ts
from tests.test_collector_control import setup
from hct.app.tab_views import comparison_defaults,hide_empty_columns
from hct.app.validation_view import paired_frame
from hct.app.charts import auc_chart,sensitivity_chart
from hct.app.tables import table_style


@pytest.mark.parametrize('stamp,allowed,reason',[
    ('2026-11-28 10:00:00',False,WEEKEND),
    ('2026-11-29 10:00:00',False,WEEKEND),
    ('2026-11-30 08:59:00',False,OUTSIDE),
    ('2026-11-30 09:00:00',True,None),
    ('2026-11-30 15:01:00',False,OUTSIDE),
    ('2026-11-30T01:59:00+00:00',False,OUTSIDE),
    ('2026-11-30T02:00:00+00:00',True,None),
])
def test_trading_day_start_and_empty_hint(setup,stamp,allowed,reason):
    controller,backend=setup
    controller.clock=lambda:parse_ts(stamp)
    status=controller.status()
    assert status['can_start']==allowed and status['reason']==reason
    assert ('Bấm Bật' in empty_live_message(status))==allowed
    if not allowed: assert 'Chọn Phát lại' in empty_live_message(status)
    if reason==WEEKEND: assert reason_text(status)==WEEKEND
    controller.start()
    assert len(backend.launches)==int(allowed)
    if reason==WEEKEND:
        controller.clock=lambda:parse_ts('2026-11-27 10:00:00')
        controller.start()
        controller.clock=lambda:parse_ts(stamp)
        assert controller.status()['can_stop']  # Closing the market must not prevent stopping an owned process.


def test_default_comparison_selects_three_locked_ranked_symbols(monkeypatch):
    grid=pd.DataFrame({'slot':['14:15']*5,'symbol':list('ABCDE'),
                       'state':['FLOOR','CEIL','FLOOR','NONE','CEIL']})
    scores=pd.DataFrame({'slot':['14:15']*5,'symbol':list('ABCDE'),
                         's':[80,90,None,99,90],'d':[20,30,100,50,40]})
    assert comparison_defaults(scores,grid,'14:15')==['E','B','A']
    alerts=pd.DataFrame({'S':[90,80],'Phút rời biên':[None,None],'Ghi chú':['—','—']})
    assert list(hide_empty_columns(alerts,('Phút rời biên','Ghi chú')))==['S']
    assert 'Phút rời biên' in alerts  # export/source unchanged
    alerts.loc[0,'Phút rời biên']=5
    assert 'Phút rời biên' in hide_empty_columns(alerts,('Phút rời biên','Ghi chú'))
    from hct.app import tables
    rendered=[]
    monkeypatch.setattr(tables.st,'dataframe',lambda *args,**kwargs:rendered.append(kwargs))
    monkeypatch.setattr(tables.st,'markdown',lambda *args,**kwargs:None)
    for count in (3,12):
        tables.render_table(pd.DataFrame({'Thời điểm':['09:15']*count}),height=100)
        assert rendered[-1]['height']>=36*(count+1)


def test_pair_table_and_sensitivity_labels_are_display_only():
    rows=[dict(baseline='raw_Q',delta_auc=.01,ci_low=-.01,ci_high=.03,n_clusters=18,B=1000,seed=42)]
    before=copy.deepcopy(rows)
    assert 'B' not in paired_frame(rows) and 'Seed' not in paired_frame(rows)
    assert rows==before
    variants=[dict(name='weights:0',weights=[1/3]*3,w_minutes=5,auc=.93,raw_Q_auc=.94,n_events=100),
              dict(name='weights:1',weights=[.5,.25,.25],w_minutes=5,auc=.92,raw_Q_auc=.94,n_events=100),
              dict(name='window:3',weights=[1/3]*3,w_minutes=3,auc=.91,raw_Q_auc=.94,n_events=100)]
    fig=sensitivity_chart(variants)
    assert list(fig.data[0].x)==['Cân bằng 1/3-1/3-1/3','Ưu tiên R','Cửa sổ 3 phút']
    assert list(fig.layout.yaxis.range)==[.8,1.0]
    assert list(fig.data[0].y)==[.93,.92,.91]


def test_metric_palette_and_limit_rounding():
    from tests.test_validation_presentation import methods
    fig=auc_chart(methods())
    colors={trace.name:trace.marker.color for trace in fig.data}
    assert colors=={'S':'#5B3294','raw_Q':'#78939B','imbalance3':'#95A6AE','logit_RTD':'#B1BEC4'}
    frame=pd.DataFrame([{'Báo trước trung bình (phút)':9.8123,
        'Tỷ lệ hàng chờ vỡ trong 15 phút sau cảnh báo':.06412,'Tỷ lệ nền':.14}])
    markup=table_style(frame).to_html()
    assert all(text in markup for text in ('9,8 phút','6,4%','14,0%'))


def test_apptest_default_comparison_and_full_alert_rows(demo_run,monkeypatch):
    from tests.test_ui import run_app
    from hct.app.strings_vi import TABS
    app=run_app(demo_run['db'],monkeypatch)
    assert len(app.multiselect(key='compare_symbols').value)==3
    app.session_state['chapter']=TABS[1]
    app.session_state['detail_view']='Các lần cảnh báo'
    app.run()
    assert not app.exception and not app.error
    for table in app.dataframe:
        if 'Sau 15 phút' in table.value:
            assert 'Ghi chú' not in table.value or not table.value['Ghi chú'].eq('—').all()
