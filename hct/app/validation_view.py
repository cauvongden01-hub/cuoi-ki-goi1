"""Presentation of saved validation only; never estimate or persist results."""
import html
import re
import pandas as pd
import streamlit as st
from .help_texts import column_help,HELP
from .tables import table_style, render_table
from .strings_vi import TEXT as T

CI_HELP=HELP['ci_missing']


def cluster_warning(methods, threshold):
    clusters=next((m['n_clusters'] for m in methods if m['name']=='S'),None)
    if clusters is None or clusters>=threshold:
        return None
    return (f'Chỉ có {clusters} nhóm (mã × ngày), dưới ngưỡng {threshold} nên khoảng tin cậy chỉ để tham khảo. '
            'Chưa đủ căn cứ để kết luận cách nào hơn.')


def metric_html(frame, methods, threshold):
    """Rich CI cells; escape table inputs and keep numbers entirely untouched."""
    markup=table_style(frame,best=True).format(escape='html',na_rep='—',
        subset=[T['method'],T['ci']]).hide(axis='index').to_html()
    ci_column=list(frame.columns).index(T['ci'])
    def decorate(match):
        opening,content=match.group(1),match.group(2)
        row=int(re.search(r'row(\d+)',opening).group(1))
        method=methods[row]
        if method.get('ci_low') is None:
            content='<span class="hct-ci-missing" title="'+html.escape(CI_HELP,quote=True)+'">—</span>'
        elif method['n_clusters']<threshold:
            content=html.escape(str(frame.iloc[row,ci_column]))+' <span class="hct-ci-badge">tham khảo</span>'
        else:
            content=html.escape(str(frame.iloc[row,ci_column]))
        return opening+content+'</td>'
    markup=re.sub(r'(<td[^>]*class="[^"]*\bcol'+str(ci_column)+r'\b[^"]*"[^>]*>)(.*?)</td>',decorate,markup,flags=re.S)
    markup=markup.replace('>'+html.escape(T['small'])+'</td>',
        '><span class="hct-small-badge" title="'+html.escape(HELP['small'],quote=True)+'">'+html.escape(T['small'])+'</span></td>')
    markup=re.sub(r'(<th[^>]*>)(.*?)(</th>)',lambda m:m[1][:-1]+' title="'+html.escape(column_help(html.unescape(re.sub('<[^>]+>','',m[2]))),quote=True)+'">'+m[2]+m[3],markup,flags=re.S)
    return '''<style>
    .hct-metric-table{overflow-x:auto;border:1px solid #e1d4ec;border-radius:18px;box-shadow:0 4px 16px #5b38780b}
    .hct-metric-table table{width:100%;border-collapse:collapse;font:inherit;font-size:.9rem}
    .hct-metric-table th{background:#eee4f8;color:#503077;font-weight:700;text-align:left}
    .hct-metric-table th,.hct-metric-table td{padding:13px 14px;border-bottom:1px solid #eee5f3;white-space:nowrap}
    .hct-metric-table td:not(:first-child){text-align:right}
    .hct-metric-table tbody tr:hover td{filter:brightness(.97)}
    .hct-metric-table .row_heading,.hct-metric-table .blank{display:none}
    .hct-ci-badge{display:inline-block;background:#fff0c7;color:#805d17;padding:2px 7px;border-radius:20px;font-size:12px}
    .hct-ci-missing{color:#9d91a8;font-style:italic;cursor:help}
    .hct-small-badge{display:inline-block;background:#eeebf0;color:#665d70;border-radius:12px;padding:2px 6px;font-size:12px}
    </style><div class="hct-metric-table">'''+markup+'</div>'


def render_metrics(frame, methods, threshold):
    st.html(metric_html(frame,methods,threshold))
    from .ux import note_html
    note=note_html('table','metrics')
    score=next((m.get('auc') for m in methods if m['name']=='S'),None)
    if score is not None:
        note=note.replace('AUC cao và Brier thấp hơn là tốt hơn; ô xanh đánh dấu số tốt nhất, không khẳng định ai hơn.',
            f'S xếp đúng khoảng {score:.0%} cặp còn/hết kẹt (50% là đoán bừa); Brier là sai số, càng nhỏ càng tốt.')
    st.markdown(note,unsafe_allow_html=True)


def paired_frame(rows):
    return pd.DataFrame([{'So sánh':'S − '+row['baseline'],
        'Hiệu AUC':row['delta_auc'],
        'Khoảng tin cậy 95%':f"[{row['ci_low']:.3f} – {row['ci_high']:.3f}]".replace('.',',')
            if pd.notna(row['ci_low']) and pd.notna(row['ci_high']) else '—',
        'Số cụm':row['n_clusters'],'B':row['B'],'Seed':row['seed']} for row in rows])


def main_conclusion(evaluation, paired):
    score=evaluation['models']['S']['auc']
    lower=evaluation['models']['S'].get('ci_low')
    if score is not None and lower is not None and lower>.5 and len(paired)==3 and all(
            pd.notna(r['ci_low']) and pd.notna(r['ci_high']) and r['ci_low']<=0<=r['ci_high'] for r in paired):
        return ('Điểm S dự báo khá tốt (AUC '+f'{score:.2f}'.replace('.',',')+
                ', mức đoán bừa là 0,5) và ngang các cách đơn giản khác; '
                'chưa đủ dữ liệu để nói S hơn hẳn.')
    return evaluation['conclusion']
