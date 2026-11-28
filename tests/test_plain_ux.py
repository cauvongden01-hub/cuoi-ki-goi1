"""Plain-language defaults and chart bounds without touching financial rules."""
import pandas as pd
from hct.app.ux import symbol_choices,market_sentence
from hct.app.charts import comparison_chart


def test_default_prefers_current_queued_symbol_with_a_score():
    grid=pd.DataFrame({'symbol':['AAA','BBB','CCC'],'state':['NONE','FLOOR','CEIL'],'q':[None,100,10]})
    daily=pd.DataFrame({'symbol':['AAA','BBB','CCC'],'slot':['14:15','14:15','10:00'],
        'side':['NONE','FLOOR','CEIL'],'s':[99.,80.,90.],'d':[0,30,50]})
    before=daily.copy(deep=True)
    symbols,sides=symbol_choices(daily,grid,'14:15')
    assert symbols==['BBB','CCC'] and sides=={'BBB':'FLOOR'}
    pd.testing.assert_frame_equal(daily,before)


def test_summary_counts_saved_rows_and_comparison_stays_on_score_scale():
    frame=pd.DataFrame({'trading_date':['2026-11-23']*2,'symbol':['AAA','AAA'],
        'slot':['09:45','14:15'],'side':['FLOOR','FLOOR'],'band':['MONG','MANH'],
        's':[20.,80.],'q':[10,100],'r':[1.,2.],'t':[0.,1.],'d':[5,20],
        'alert':[0,1],'delta_s':[None,-5.],'gap':[0,0]})
    text=market_sentence(frame.iloc[-1:],'14:15')
    assert '1 mã kẹt sàn' in text and '1 mã có dấu hiệu yếu đi' in text
    figure=comparison_chart(frame,['AAA'])
    assert list(figure.layout.yaxis.range)==[0,100]
    assert figure.layout.xaxis.range==('2026-11-23 09:00','2026-11-23 14:45')
    assert list(figure.data[0].y)==[20.,80.]
