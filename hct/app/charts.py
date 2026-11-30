"""Plotly presentation of stored values only; no fitting or metric estimation."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from .palette import COLORS, chart_theme
from .strings_vi import SIDES


def value_text(value, digits=3):
    return '—' if pd.isna(value) else f'{value:,.{digits}f}'


def hover_values(frame):
    return [[value_text(row.q,0),value_text(row.r),value_text(row.t),value_text(row.d,0),value_text(row.delta_s,2)]
            for row in frame.itertuples()]


HOVER='Giờ: %{x|%H:%M}<br>Điểm sức mạnh S: %{y:.1f}/100<br>Cổ phiếu xếp hàng Q: %{customdata[0]}<br>So với bình thường R: %{customdata[1]}<br>Xu hướng T: %{customdata[2]}<br>Đã kẹt D: %{customdata[3]} phút<br>Điểm thay đổi ΔS: %{customdata[4]}<extra>%{fullData.name}</extra>'


def score_regions(fig, low, high, *, row=None, col=None):
    if low is None or high is None:
        return
    options={'row':row,'col':col} if row else {}
    for start,end,color in ((0,low,COLORS['low']),(low,high,COLORS['middle']),(high,100,COLORS['high'])):
        fig.add_hrect(y0=start,y1=end,fillcolor=color,opacity=.55,line_width=0,layer='below',exclude_empty_subplots=False,**options)
    for value in (low,high):
        fig.add_hline(y=value,line_dash='dot',line_color='#A18AAC',line_width=1,exclude_empty_subplots=False,**options)


def distribution(frame, params, selected_symbols=()):
    fig=go.Figure()
    low,high=params.get('q33'),params.get('q67')
    if low is not None and high is not None:
        for start,end,color in ((0,low,COLORS['low']),(low,high,COLORS['middle']),(high,100,COLORS['high'])):
            fig.add_vrect(x0=start,x1=end,fillcolor=color,opacity=.5,line_width=0,layer='below')
    for side in ('CEIL','FLOOR'):
        data=frame[(frame['side']==side)&frame['s'].notna()]
        fig.add_trace(go.Histogram(x=data['s'].tolist(),xbins={'start':0,'end':100,'size':12},
            name=SIDES[side],marker_color=COLORS[side],opacity=.8,
            hovertemplate='S: %{x}<br>Số mã: %{y}<extra>%{fullData.name}</extra>'))
        fig.add_trace(go.Scatter(x=data['s'].tolist(),y=[.5]*len(data),yaxis='y2',mode='markers',
            marker={'color':COLORS[side],'size':9,'symbol':'diamond','line':{'color':'white','width':1}},
            customdata=[[r.symbol,value_text(r.q,0)] for r in data.itertuples()],
            hovertemplate='Mã: %{customdata[0]}<br>S: %{x:.1f}<br>Q: %{customdata[1]} cổ phiếu<extra></extra>',
            showlegend=False,name='Từng mã'))
    for symbol in selected_symbols:
        data=frame[(frame['symbol']==symbol)&frame['s'].notna()]
        if not data.empty:
            row=data.iloc[0]
            fig.add_vline(x=float(row['s']),line_color=COLORS.get(row['side'],COLORS['CEIL']),line_dash='dot',
                          annotation_text=symbol,annotation_position='top')
    chart_theme(fig,height=370)
    fig.update_layout(barmode='stack',bargap=.16,hovermode='closest',
        xaxis={'title':'S · điểm (0–100)','range':[0,100],'dtick':20,'anchor':'y2'},
        yaxis={'title':'Số mã','domain':[.22,1],'rangemode':'tozero','dtick':1},
        yaxis2={'domain':[0,.12],'range':[0,1],'showticklabels':False,'showgrid':False,'zeroline':False,'title':'Mã'})
    return fig


def chart_series(frame, low=None, high=None):
    fig=make_subplots(rows=3,cols=1,shared_xaxes=True,row_heights=[.52,.26,.22],vertical_spacing=.075,
                      subplot_titles=None)
    x=[f'{row.trading_date} {row.slot}' for row in frame.itertuples()]
    hover=hover_values(frame)
    score_regions(fig,low,high,row=1,col=1)
    fig.add_trace(go.Scatter(x=x,y=frame['s'].where(frame['gap']==0).tolist(),name='S',mode='lines',
        line={'color':COLORS['CEIL'],'width':2.3},connectgaps=False,customdata=hover,hovertemplate=HOVER),row=1,col=1)
    alerts=frame['alert'].fillna(0).astype(bool)&frame['s'].notna()
    # Display labels sparsely; every stored alert still has its own point/hover.
    labels=[]; last_label=-1000
    for slot in frame.loc[alerts,'slot']:
        hour,minute=map(int,slot.split(':')[:2]);minute+=hour*60
        labels.append(slot if minute-last_label>=20 else '')
        if labels[-1]: last_label=minute
    fig.add_trace(go.Scatter(x=[v for v,a in zip(x,alerts) if a],y=frame.loc[alerts,'s'].tolist(),name='Dấu hiệu yếu đi',mode='markers+text',
        text=labels,textposition='top center',textfont={'size':12},
        marker={'color':COLORS['alert'],'size':9,'symbol':'triangle-down'},
        customdata=[h for h,a in zip(hover,alerts) if a],hovertemplate=HOVER),row=1,col=1)
    for side in ('CEIL','FLOOR'):
        mask=(frame['state']==side)&(frame['gap']==0)
        fig.add_trace(go.Scatter(x=x,y=frame['q'].where(mask).tolist(),name=SIDES[side],mode='lines',
            line={'color':COLORS[side],'width':1.8},connectgaps=False,customdata=hover,
            hovertemplate='Q: %{y:,.0f} cổ phiếu<br>D: %{customdata[3]} phút<extra>%{fullData.name}</extra>'),row=2,col=1)
    fig.add_trace(go.Scatter(x=x,y=frame['d'].where(frame['gap']==0).tolist(),name='D',mode='lines',
        line={'color':'#4B8C83','width':1.8},connectgaps=False,hovertemplate='D: %{y:.0f} phút<extra></extra>'),row=3,col=1)
    gaps=frame['gap'].astype(bool)
    fig.add_trace(go.Scatter(x=[v for v,gap in zip(x,gaps) if gap],y=[0]*int(gaps.sum()),mode='markers',
        marker={'symbol':'x','color':COLORS['alert'],'size':8},name='Mất dữ liệu',hovertemplate='Gap · không nội suy<extra></extra>'),row=1,col=1)
    chart_theme(fig,height=680)
    fig.update_layout(hoversubplots='axis',title={'text':'Hàng chờ thay đổi trong ngày','x':.02,'y':.98,'font':{'size':14}},
                      margin={'t':60,'b':32},legend={'y':1.04,'yanchor':'bottom'})
    fig.update_yaxes(title_text='S · điểm',range=[0,100],autorange=False,fixedrange=True,nticks=3,row=1,col=1)
    fig.update_yaxes(title_text='Q · cổ phiếu',rangemode='tozero',nticks=3,row=2,col=1)
    fig.update_yaxes(title_text='D · phút',rangemode='tozero',nticks=3,row=3,col=1)
    if not frame.empty:
        day=str(frame.iloc[0]['trading_date'])
        fig.update_xaxes(type='date',range=[day+' 09:00',day+' 14:45'],autorange=False)
    fig.update_xaxes(tickformat='%H:%M',showspikes=True,spikemode='across',spikesnap='cursor',tickfont={'size':12})
    fig.update_xaxes(title_text='Giờ Việt Nam · UTC+7',row=3,col=1)
    return fig


def comparison_chart(frame, symbols):
    fig=go.Figure()
    for symbol,color in zip(symbols,(COLORS['CEIL'],COLORS['FLOOR'],'#4B8C83')):
        selected=frame[frame['symbol']==symbol].sort_values('slot')
        fig.add_trace(go.Scatter(x=[f'{r.trading_date} {r.slot}' for r in selected.itertuples()],y=selected['s'].where(selected['gap']==0).tolist(),
            mode='lines',name=symbol,connectgaps=False,line={'color':color,'width':2},
            customdata=hover_values(selected),hovertemplate=HOVER))
    chart_theme(fig,height=360)
    fig.update_layout(xaxis_title='Giờ sàn · HH:MM',yaxis_title='S · điểm',yaxis_range=[0,100],
                      yaxis={'autorange':False,'fixedrange':True})
    if not frame.empty:
        day=str(frame.iloc[0]['trading_date'])
        fig.update_xaxes(type='date',range=[day+' 09:00',day+' 14:45'],tickformat='%H:%M',autorange=False)
    return fig


def auc_chart(methods):
    fig=make_subplots(rows=1,cols=2,subplot_titles=('AUC','Brier'),horizontal_spacing=.16)
    palette={'S':'#5B3294','raw_Q':'#78939B','imbalance3':'#95A6AE','logit_RTD':'#B1BEC4'}
    for col,metric in enumerate(('auc','brier'),1):
        for index,method in enumerate(methods):
            value=method[metric]
            if method['n_events']<20 or value is None:
                fig.add_annotation(x=index,y=.12,text='chưa kết luận' if method['n_events']<20 else 'không tính được',
                    showarrow=False,textangle=-45,row=1,col=col,font={'size':12,'color':COLORS['muted']})
                continue
            error=None
            if metric=='auc' and method.get('ci_low') is not None:
                error={'type':'data','symmetric':False,'array':[max(0,method['ci_high']-value)],'arrayminus':[max(0,value-method['ci_low'])],
                       'color':'#655275','thickness':1.4,'width':5}
            fig.add_trace(go.Bar(x=[method['name']],y=[value],name=method['name'],marker_color=palette[method['name']],
                error_y=error,text=[f'{value:.3f}'],textposition='none' if error else 'outside',cliponaxis=False,showlegend=False,
                customdata=[[method['n_events'],method['n_clusters']]],
                hovertemplate=metric.upper()+': %{y:.4f}<br>N: %{customdata[0]}<br>Cụm: %{customdata[1]}<extra>%{fullData.name}</extra>'),row=1,col=col)
            if error:
                fig.add_annotation(x=method['name'],y=method['ci_high']+.035,text=f'{value:.3f}',
                                   showarrow=False,row=1,col=col,font={'size':12})
        fig.update_xaxes(type='category',categoryorder='array',categoryarray=[m['name'] for m in methods],
            tickmode='array',tickvals=list(range(len(methods))),ticktext=[m['name'] for m in methods],
            range=[-.5,len(methods)-.5],title_text='Phương án',row=1,col=col)
        fig.update_yaxes(title_text=metric.upper(),range=[0,1.12] if metric=='auc' else [0,max(.25,max((m['brier'] or 0 for m in methods),default=0)*1.35)],row=1,col=col)
    fig.add_hline(y=.5,line_dash='dot',line_color='#A38DAD',annotation_text='AUC = 0,5',annotation_position='top left',row=1,col=1)
    chart_theme(fig,height=380)
    fig.update_layout(hovermode='closest')
    return fig


def sensitivity_chart(variants):
    fig=go.Figure()
    labels=[]
    for variant in variants:
        if variant['name'].startswith('window:'):
            labels.append(f"Cửa sổ {variant['w_minutes']} phút")
        else:
            weights=variant['weights']
            labels.append('Cân bằng 1/3-1/3-1/3' if max(weights)-min(weights)<1e-6 else
                          'Ưu tiên '+('R','T','D')[max(range(3),key=lambda i:weights[i])])
    for key,label,color in (('auc','S',COLORS['CEIL']),('raw_Q_auc','raw_Q','#60A195')):
        fig.add_trace(go.Scatter(x=labels,y=[v.get(key) for v in variants],mode='lines+markers',
            name=label,line={'color':color,'width':2},marker={'size':8},connectgaps=False,
            customdata=[[str(v['weights']),v['w_minutes'],v['n_events']] for v in variants],
            hovertemplate='AUC: %{y:.4f}<br>R/T/D: %{customdata[0]}<br>w: %{customdata[1]} phút<br>N: %{customdata[2]}<extra>%{fullData.name}</extra>'))
    chart_theme(fig,height=350)
    fig.update_layout(xaxis_title='Cấu hình đã kiểm',yaxis_title='AUC · tập kiểm tra',yaxis_range=[.8,1.0])
    fig.update_xaxes(tickangle=-25,automargin=True)
    return fig
