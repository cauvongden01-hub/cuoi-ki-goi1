"""Plain-language, display-only summaries and initial symbol selection."""
import html
import pandas as pd
from .help_texts import CHART_NOTES,TABLE_NOTES


def note_html(kind,key):
    read,meaning=(CHART_NOTES if kind=='chart' else TABLE_NOTES)[key]
    return ('<div class="hct-'+kind+'-notes" data-note="'+key+'"><p><b>Cách đọc:</b> '
            +html.escape(read)+'</p><p><b>Cho thấy:</b> '+html.escape(meaning)+'</p></div>')


def summary_html(text):
    return '<div class="hct-summary" role="status">'+html.escape(text)+'</div>'


def market_sentence(frame,slot):
    ceil=int((frame['side']=='CEIL').sum());floor=int((frame['side']=='FLOOR').sum())
    thin=int((frame['band']=='MONG').sum());alerts=int(frame['alert'].fillna(0).astype(bool).sum())
    return (f'Lúc {slot}: {ceil} mã kẹt trần, {floor} mã kẹt sàn; {thin} mã có hàng chờ mỏng; '
            +(f'{alerts} mã có dấu hiệu yếu đi.' if alerts else 'chưa mã nào có dấu hiệu yếu đi.'))


def symbol_choices(daily,grid,moment):
    queued=grid[grid['state'].isin(['CEIL','FLOOR'])&grid['q'].notna()]
    symbols=set(queued['symbol'])
    valid=daily[daily['symbol'].isin(symbols)]
    current=valid[(valid['slot']==moment)&valid['side'].isin(['CEIL','FLOOR'])]
    order=list(current.dropna(subset=['s']).sort_values(['s','d','symbol'],ascending=[False,False,True])['symbol'])
    order+=list(valid.dropna(subset=['s']).sort_values(['s','d','symbol'],ascending=[False,False,True])['symbol'])
    order+=list(current.sort_values(['d','symbol'],ascending=[False,True])['symbol'])
    order+=sorted(symbols)
    order=list(dict.fromkeys(order))
    sides={r.symbol:r.side for r in current.itertuples()}
    return order,sides


def detail_sentence(frame,symbol):
    scored=frame[frame['s'].notna()&frame['state'].isin(['CEIL','FLOOR'])]
    if scored.empty: return f'{symbol} chưa có điểm sức mạnh hợp lệ trong ngày này. Hãy chọn một mã khác bên dưới.'
    row=scored.iloc[-1]
    side='trần' if row['state']=='CEIL' else 'sàn'
    alerts=int(frame['alert'].fillna(0).astype(bool).sum())
    duration='—' if pd.isna(row['d']) else f"{row['d']:.0f}"
    return f"{symbol}: điểm gần nhất {row['s']:.1f}/100 lúc {row['slot']}, kẹt {side} {duration} phút; {alerts} lần có dấu hiệu yếu đi."
