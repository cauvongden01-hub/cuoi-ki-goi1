"""Full-width glossary, illustrative examples and saved thresholds; no writes."""
import html
import math
import streamlit as st
from .help_texts import HELP,GLOSSARY_TERMS
from .ux import note_html
from .branding import BRAND

GLOSSARY_TABS=('Chỉ số và trạng thái hàng chờ','Cách điểm S được tính','Các thuật ngữ kiểm chứng','Giờ giao dịch và múi giờ')


def number(value):
    try:
        return f'{float(value):.2f}'.replace('.',',') if math.isfinite(float(value)) else '—'
    except (TypeError,ValueError):
        return '—'


def terms_html(keys,kind):
    rows=[]
    for key in keys:
        label,example=GLOSSARY_TERMS[key]
        rows.append('<tr><td>'+html.escape(label)+'</td><td>'+html.escape(HELP[key])+
                    '</td><td>'+html.escape(example)+'</td></tr>')
    return ('<div class="hct-glossary-table" data-glossary="'+kind+'"><table><thead><tr>'
            '<th>Tên chỉ số</th><th>Hiểu bằng lời đời thường</th><th>Ví dụ minh họa</th>'
            '</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')


def render_glossary(params,cfg):
    with st.container(key='glossary_content'):
        st.caption('Đề tài: '+BRAND['official_title'])
        tabs=st.tabs(GLOSSARY_TABS,key='glossary_view',on_change='rerun')
        examples='Ví dụ trong bảng chỉ để giải thích, không phải số liệu của mã đang xem.'
        with tabs[0]:
            st.caption(examples)
            st.html(terms_html(('q','r','t','d','s','delta_s','band','alert','ceil','floor'),'indicators'))
            st.markdown(note_html('table','definitions'),unsafe_allow_html=True)
        with tabs[1]:
            for col,index in zip(st.columns(3,gap='medium'),(1,2,3)):
                with col:
                    with st.container(border=True,key=f'glossary_step_{index}'):
                        st.markdown(f'**Bước {index}**')
                        st.write(HELP[f'score_step_{index}'])
            st.info('Ngưỡng đã lưu: q33 = '+number(params.get('q33'))+' · q67 = '+
                    number(params.get('q67'))+' · ngưỡng thay đổi điểm p10 = '+number(params.get('dS_p10'))+'.')
            st.caption('Đây là công cụ học thuật. Chỉ đọc ngưỡng đã lưu, không học lại hoặc chỉnh ngưỡng tại trang này.')
        with tabs[2]:
            st.caption(examples)
            st.html(terms_html(('auc','brier','ci','small','train_test'),'validation'))
            st.markdown(note_html('table','definitions'),unsafe_allow_html=True)
        with tabs[3]:
            left,right=st.columns([1,1.3],gap='medium')
            with left:
                with st.container(border=True,key='glossary_hours'):
                    st.markdown('**Giờ sàn · UTC+7**')
                    st.write(HELP['time'])
                    st.markdown('**Các khoảng dựng dữ liệu**')
                    st.write(' · '.join(a+'–'+b for a,b in cfg['grid']['sessions']))
            with right:
                with st.container(border=True,key='glossary_slots'):
                    st.markdown('**Các mốc quan sát đã lưu**')
                    st.html('<div class="hct-glossary-slots">'+''.join('<span>'+html.escape(slot)+'</span>' for slot in cfg['model']['observation_slots'])+'</div>')
