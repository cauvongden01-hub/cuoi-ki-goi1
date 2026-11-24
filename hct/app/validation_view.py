"""Presentation of saved validation only; never estimate or persist results."""
import html
import re
import pandas as pd
import streamlit as st
from .tables import table_style, render_table
from .strings_vi import TEXT as T

CI_HELP='chỉ tính khoảng tin cậy cho S; xem bảng so sánh cặp bên dưới'


def cluster_warning(methods, threshold):
    clusters=next((m['n_clusters'] for m in methods if m['name']=='S'),None)
    if clusters is None or clusters>=threshold:
        return None
    return (f'Kiểm tra chỉ có {clusters} cụm (mã × ngày), dưới ngưỡng {threshold}, '
            'nên khoảng tin cậy chỉ mang tính tham khảo. Các phương án chênh nhau '
            'chưa đủ căn cứ để kết luận ai hơn.')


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
    return '''<style>
    .hct-metric-table{overflow-x:auto;border:1px solid #e1d4ec;border-radius:18px;box-shadow:0 4px 16px #5b38780b}
    .hct-metric-table table{width:100%;border-collapse:collapse;font:inherit;font-size:.9rem}
    .hct-metric-table th{background:#eee4f8;color:#503077;font-weight:700;text-align:left}
    .hct-metric-table th,.hct-metric-table td{padding:13px 14px;border-bottom:1px solid #eee5f3;white-space:nowrap}
    .hct-metric-table td:not(:first-child){text-align:right}
    .hct-metric-table tbody tr:hover td{filter:brightness(.97)}
    .hct-metric-table .row_heading,.hct-metric-table .blank{display:none}
    .hct-ci-badge{display:inline-block;background:#fff0c7;color:#805d17;padding:2px 7px;border-radius:20px;font-size:.73rem}
    .hct-ci-missing{color:#9d91a8;font-style:italic;cursor:help}
    </style><div class="hct-metric-table">'''+markup+'</div>'


def render_metrics(frame, methods, threshold):
    st.html(metric_html(frame,methods,threshold))
    # HTML provides actual cell tooltips/badges; keep native sorting available.
    with st.expander('Sắp xếp / xem bảng tương tác'):
        render_table(frame,best=True,column_config={T['ci']:st.column_config.TextColumn(help=CI_HELP)})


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
        return ('S dự báo tốt (AUC '+f'{score:.2f}'.replace('.',',')+
                ', cao hơn hẳn mức đoán bừa 0,5) và tương đương các phương án đơn giản; '
                'chưa đủ căn cứ để nói S hơn.')
    return evaluation['conclusion']
