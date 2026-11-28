"""Display-only projections of saved rows; no fitting, evaluation or writes."""
import html
import pandas as pd
import plotly.graph_objects as go
from .palette import chart_theme,COLORS
from .help_texts import HELP,LABELS


def alert_history(frame,horizon):
    rows=[]
    sequence=frame.sort_values('slot').to_dict('records')
    for i,row in enumerate(sequence):
        if not row.get('alert') or pd.isna(row.get('alert')):
            continue
        future=sequence[i+1:i+1+horizon]
        enough=len(future)==horizon
        lead=next((n for n,s in enumerate(future,1) if not s['gap'] and s['state']!=row['state']),None) if enough else None
        rows.append({'Thời điểm':row['slot'],'S':row['s'],'ΔS':row['delta_s'],
            'Sau 15 phút':'Chưa đủ mốc tiếp theo' if not enough else 'Có rời biên' if lead else 'Không ghi nhận rời biên',
            'Phút rời biên':lead,'Ghi chú':'Có mốc mất dữ liệu' if any(s['gap'] for s in future) else '—'})
    return pd.DataFrame(rows,columns=['Thời điểm','S','ΔS','Sau 15 phút','Phút rời biên','Ghi chú'])


def paired_chart(rows):
    fig=go.Figure()
    valid=[r for r in rows if pd.notna(r.get('delta_auc'))]
    for row in valid:
        error=None
        if pd.notna(row.get('ci_low')) and pd.notna(row.get('ci_high')):
            error=dict(type='data',symmetric=False,array=[max(0,row['ci_high']-row['delta_auc'])],arrayminus=[max(0,row['delta_auc']-row['ci_low'])])
        fig.add_trace(go.Scatter(x=[row['delta_auc']],y=['S − '+row['baseline']],mode='markers',
            marker=dict(size=11,color=COLORS['CEIL']),error_x=error,showlegend=False,
            hovertemplate='Hiệu AUC: %{x:.4f}<extra>%{y}</extra>'))
    fig.add_vline(x=0,line_dash='dot',line_color=COLORS['muted'])
    chart_theme(fig,height=350)
    fig.update_layout(xaxis_title='AUC(S) − AUC(phương án)',yaxis_title='So sánh cặp',hovermode='closest')
    return fig


def definition_html():
    labels={'q':LABELS['Q'],'r':LABELS['R'],'t':LABELS['T'],'d':LABELS['D (phút)'],'s':LABELS['S'],'delta_s':LABELS['ΔS'],'band':'Mỏng / Vừa / Dày',
            'scoring':'Cách chấm điểm','source':'Nguồn dữ liệu','time':'Giờ sàn'}
    rows=''.join('<tr><td>'+html.escape(label)+'</td><td>'+html.escape(HELP[key])+'</td></tr>' for key,label in labels.items())
    from .ux import note_html
    return '<div class="hct-definition-table"><table><thead><tr><th title="'+html.escape(HELP['definition_label'],quote=True)+'">Chỉ số</th><th title="'+html.escape(HELP['definition_text'],quote=True)+'">Giải thích</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+note_html('table','definitions')
