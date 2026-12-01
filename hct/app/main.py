"""Read-only narrative dashboard: sidebar chapters, subtabs and full glossary."""
import html,json,logging,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
import pandas as pd
import streamlit as st
from hct.config import load_config
from hct.timeutil import now_vietnam,parse_ts
from hct.app.strings_vi import TEXT as T,TABS,GLOSSARY,SIDES,BANDS,STATUS,COLUMNS
from hct.app.help_texts import HELP as H,CHART_NOTES
from hct.app.queries import table,session_dates,latest_event,saved_paired
from hct.app.modes import mode_controls,live_state,health
from hct.app.transport import render_transport,score_slot,mark_cursor
from hct.app.theme import apply_theme
from hct.app.interaction import apply_pending,select_row,filter_scores,preview_weights
from hct.app.tables import render_table
from hct.app.views import (present_scores,quality_frame,fallback_scores,metric_table,distribution,chart_series,comparison_chart,auc_chart,sensitivity_chart)
from hct.app.validation_view import render_metrics,cluster_warning,paired_frame,main_conclusion
from hct.app.tab_views import alert_history,paired_chart,hide_empty_columns,comparison_defaults
from hct.app.background import background_html
from hct.app.interaction import jump,continue_to
from hct.app.editorial import STORIES
from hct.app.ux import note_html,summary_html,market_sentence,symbol_choices,detail_sentence
from hct.app.glossary import render_glossary
from hct.app.collector_panel import empty_live_message
from hct.app.branding import BRAND,page_title,logo_path,logo_url

SUBTABS={TABS[0]:('Tổng quan','Danh sách mã','Chất lượng dữ liệu'),TABS[1]:('Diễn biến','So sánh mã','Các lần cảnh báo'),TABS[2]:('Kết quả chính','So sánh cặp','Độ nhạy trọng số','Giới hạn')}
CHAPTER_LABELS=tuple(f'Chương {i} · '+T[f'chapter_{i}'] for i in (1,2,3))


def open_glossary():
    chapter=st.session_state.get('chapter',TABS[0])
    if chapter in TABS: st.session_state['glossary_return']=chapter
    jump(GLOSSARY)


def sidebar():
    with st.sidebar:
        url=logo_url()
        symbol='<img src="'+html.escape(url,quote=True)+'" alt="'+html.escape(BRAND['name'],quote=True)+'">' if url else BRAND['initial']
        st.markdown('<div class="hct-brand"><span class="hct-monogram">'+symbol+'</span><div>'+html.escape(BRAND['name'])+'<small>'+BRAND['market']+'</small></div></div><div class="hct-brand-note">'+html.escape(BRAND['tagline'])+'</div>',unsafe_allow_html=True)
        st.caption('HÀNH TRÌNH KHÁM PHÁ')
        for index,(chapter,label) in enumerate(zip(TABS,CHAPTER_LABELS)):
            st.button(label,key=f'nav_{index}',on_click=jump,args=(chapter,),width='stretch',help=H['chapter'])
        st.button('ⓘ Chú giải chỉ số',key='open_glossary',on_click=open_glossary,width='stretch',help=H['glossary'])
        st.divider()
        st.toggle('Nền động',value=True,key='motion_enabled',help=H['motion'])
        st.caption('Tắt để tạm dừng nền động và giảm tải máy.')
        if st.session_state.get('motion_enabled',True):
            st.markdown('<div class="hct-reduced-motion-note" role="status">Giảm chuyển động đang bật: nền dùng ảnh tĩnh. Tắt chế độ này của máy/trình duyệt để phát nền ở tốc độ gốc.</div>',unsafe_allow_html=True)


def journey():
    if st.session_state['chapter']==GLOSSARY:
        following=TABS.index(st.session_state.get('glossary_return',TABS[0]))
        description='Trở về câu chuyện đang xem, giữ ngày và mã đã chọn.'
    else:
        index=TABS.index(st.session_state['chapter']); following=(index+1)%3
        description=STORIES[index]['next']
    with st.container(key='chapter_journey'):
        text,button=st.columns([1,1.4],vertical_alignment='center')
        text.markdown('<div class="hct-journey-copy"><span>TIẾP TỤC HÀNH TRÌNH</span><strong>'+html.escape(description)+'</strong></div>',unsafe_allow_html=True)
        button.button(CHAPTER_LABELS[following]+' →',key='continue_chapter',on_click=continue_to,args=(TABS[following],),width='stretch',help=H['journey'])


def footer():
    st.markdown('<div class="hct-footer">'+html.escape(BRAND['official_title'])+' · '+html.escape(T['disclaimer'])+'</div>',unsafe_allow_html=True)


def plot_chart(fig,note,key,height):
    fig.update_layout(height=height)
    with st.container(key='plot_frame_'+key,border=False):
        st.plotly_chart(fig,width='stretch',height='stretch',key=key,config={'displayModeBar':False,'scrollZoom':True,'displaylogo':False})
    st.markdown(note_html('chart',note),unsafe_allow_html=True)


def download(frame,name,key):
    labelled=frame.copy()
    labelled.insert(0,'nguon',T['source'] if st.session_state.get('mock_source') else T['source_real'] if st.session_state.get('data_source')=='real' else T['unknown_source'])
    with st.container(key='download_'+key):
        st.download_button('Xuất CSV · '+name,labelled.to_csv(index=False).encode('utf-8-sig'),file_name=key+'.csv',mime='text/csv',key=key,help=H['csv'])


def counts(frame):
    return [int((frame['side']=='CEIL').sum()),int((frame['side']=='FLOOR').sum()),int((frame['band']=='MONG').sum()),int(frame['alert'].fillna(0).astype(bool).sum())]


def merged_detail(grid,scores):
    return grid.merge(scores[['symbol','slot','r','t','d','s','band','delta_s','alert']],on=['symbol','slot'],how='left')


def source_metadata(models,quality):
    params,cfg,official={},{},{}
    for row in models.to_dict('records'):
        candidate=json.loads(row['params_json'])
        if candidate.get('evaluation'): official=candidate; break
    if not models.empty:
        params=json.loads(models.iloc[0]['params_json']); cfg=json.loads(models.iloc[0]['config_json'])
    source=cfg.get('source')
    if source in ('ssi','ssi_v3'): source='real'
    if source is None and not quality.empty:
        flags=set(quality.loc[quality['metric']=='source_mock','value'].dropna())
        source='mock' if flags=={1} else 'real' if flags=={0} else None
    return params,cfg,official,source


def header(path,dates,source,splits,cfg):
    with st.container(key='hero_shell'):
        with st.container(key='hero_mode'):
            direct=mode_controls(path)
        glossary=st.session_state.get('chapter')==GLOSSARY
        story=STORIES[TABS.index(st.session_state.get('chapter',TABS[0]))] if not glossary else None
        kicker=GLOSSARY.upper() if glossary else 'CHƯƠNG '+story['step']
        narrative='' if glossary else '<div class="hct-hero-story">'+html.escape(story['lead'])+'</div>'
        st.markdown('<div class="hct-hero"><div class="hct-kicker">'+BRAND['name'].upper()+' · '+BRAND['market']+' <span>'+kicker+'</span></div><h1>'+html.escape(BRAND['name'])+'</h1><p class="hct-brand-tagline">'+html.escape(BRAND['tagline'])+'</p>'+narrative+'</div>',unsafe_allow_html=True)
        with st.container(key='hero_controls'):
            controls=st.columns([1.1,1.1,.7] if direct else [1.1,1.1,.7,1.5],gap='small',vertical_alignment='center')
            badge,date,refresh=controls[:3]
            if not direct:
                with controls[3]:
                    with st.container(key='live_status'): health_area=st.empty()
            if direct:
                dates=[now_vietnam().date().isoformat()]; st.session_state['session_day']=dates[0]; st.session_state['playing']=False
            elif dates and st.session_state.get('session_day') not in dates:
                test_dates=[d for d in dates if splits.get(d)=='test']
                st.session_state['session_day']=(test_dates or dates)[-1]
            label=T['source'] if source=='mock' else T['source_real'] if source=='real' else T['unknown_source']
            badge.markdown(f'<div class="hct-source-pill {source or "unknown"}" role="status" title="{html.escape(H["source"],quote=True)}"><span class="hct-source-dot" aria-hidden="true"></span>'+html.escape(label)+'</div>',unsafe_allow_html=True)
            day=date.selectbox(T['date'],dates,index=None if 'session_day' in st.session_state else len(dates)-1 if dates else None,key='session_day',format_func=lambda value:f'{value} · {splits[value]}' if value in splits else value,disabled=direct,help=H['live_date'] if direct else H['date'],label_visibility='collapsed')
            if direct:
                explanation=html.escape(H['live_date'],quote=True)
                date.markdown('<span class="hct-live-date-info" title="'+explanation+'" aria-label="'+explanation+'" tabindex="0">ⓘ</span>',unsafe_allow_html=True)
            if refresh.button(T['refresh'],key='refresh',help=H['refresh'],width='stretch'):
                st.cache_data.clear(); st.rerun()
        if not direct:
            with health_area.container():
                stamp=latest_event(path,day) if day and path.exists() else None
                st.caption('Tin gần nhất: '+(str(stamp)[-8:] if stamp else '—')+' · UTC+7')
                now=now_vietnam()
                if stamp and day==now.date().isoformat() and any(a<=now.strftime('%H:%M')<=b for a,b in cfg['grid']['sessions']) and (now-parse_ts(stamp)).total_seconds()>300:
                    st.markdown('<div class="hct-health-message warning" role="alert">'+html.escape(T['stale'])+'</div>',unsafe_allow_html=True)
        return day,direct,dates


def market(daily,params,cfg,models_empty,direct,live_slots=None,quality=None,latest_stamp=None):
    slots=live_slots if direct and live_slots else list(cfg['model']['observation_slots'])
    if st.session_state.get('moment_day')!=st.session_state.get('session_day'):
        available=sorted(set(daily['slot']).intersection(slots))
        st.session_state['moment']=(available or slots)[-1]
        st.session_state['moment_day']=st.session_state.get('session_day')
    if direct: st.session_state['moment']=slots[-1]
    if st.session_state.get('market_view') not in SUBTABS[TABS[0]]:
        st.session_state['market_view']='Chất lượng dữ liệu' if st.session_state.get('market_view')=='Dữ liệu & giải thích' else 'Tổng quan'
    tabs=st.tabs(SUBTABS[TABS[0]],key='market_view',on_change='rerun')
    with tabs[0]:
        summary=st.empty()
        metric_area=st.container(key='overview_metrics')
        a,b=st.columns([1,1.6],gap='medium')
        with a:
            with st.container(key='overview_filters'):
                f1,f2=st.columns(2)
                side=f1.selectbox(T['side'],['all','CEIL','FLOOR'],format_func=lambda v:T['all'] if v=='all' else SIDES[v],key='side_filter',help=H['side_filter'])
                band=f2.selectbox(T['band'],['all','MONG','TRUNG_BINH','MANH'],format_func=lambda v:T['all'] if v=='all' else BANDS[v],key='band_filter',help=H['band_filter'])
                only=st.checkbox(T['only_alerts'],key='alerts_filter',help=H['alerts_filter'])
                search=st.text_input(T['search'],key='symbol_search',help=H['search'])
        effective=score_slot(daily,st.session_state['moment'])
        current=daily[daily['slot']==effective]
        eligible=current[current['status']=='OK'] if not models_empty else current[current['side'].isin(['CEIL','FLOOR'])]
        filtered=filter_scores(eligible,side,band,only,search)
        values=counts(filtered)
        sentence=market_sentence(filtered,effective or st.session_state['moment'])
        if effective and effective!=st.session_state['moment']: sentence=f"Đang xem {st.session_state['moment']} · điểm đã lưu gần nhất: "+sentence
        summary.markdown(summary_html(sentence),unsafe_allow_html=True)
        if models_empty: values[2:]=[None,None]
        with metric_area:
            labels=('ceil_count','floor_count','thin_count','alert_count')
            for col,key,value in zip(st.columns(4),labels,values):
                col.metric(T[key],value if value is not None else '—',help=H[key])
        with b:
            st.subheader(T['distribution'],help=H['s'])
            if filtered['s'].notna().any():
                selected=list(dict.fromkeys([st.session_state.get('detail_symbol','')]+st.session_state.get('compare_symbols',[])))
                plot_chart(distribution(filtered,params,selected),'distribution','score_distribution',290)
            else: st.info(T['distribution_empty'])
    with tabs[1]:
        st.markdown(summary_html(sentence+' Bấm dòng để xem mã.'),unsafe_allow_html=True)
        rejected=current[current['status']!='OK'][['symbol','status']].copy()
        if not rejected.empty:
            with st.expander(f'ⓘ {len(rejected)} mã chưa đủ dữ liệu để chấm điểm ở mốc này — xem danh sách'):
                rejected['status']=rejected['status'].map(lambda v:H['young_reason'].format(minutes=cfg['features']['w_minutes']) if v=='NOT_SCORED_YOUNG' else H['history_reason'] if v=='NOT_SCORED_NO_HISTORY' else STATUS.get(v,T['no_limit']))
                if len(rejected)>12: st.caption('Cuộn để xem thêm')
                kind=' long' if len(rejected)>12 else ''
                st.html('<div class="hct-unscored-list'+kind+'">'+rejected.rename(columns=COLUMNS).to_html(index=False,escape=True)+'</div>')
                st.markdown(note_html('table','missing'),unsafe_allow_html=True)
        key='market_table_'+'|'.join([str(st.session_state.get('session_day')),st.session_state['moment'],side,band,str(only),search])
        display=present_scores(filtered)
        if display.empty: st.info(T['filter_empty'])
        render_table(display,key=key,low=params.get('q33'),high=params.get('q67'),height=290,note='scores',selection_mode=['single-row','single-cell'],on_select=lambda:select_row(key,filtered['symbol'].tolist()))
        download(display,T['list'],'current')
    with tabs[2]: data_quality(quality if quality is not None else pd.DataFrame(),latest_stamp)
    return filtered


def detail(daily,grid,params,cfg):
    symbols,sides=symbol_choices(daily,grid,st.session_state.get('moment','14:15'))
    current=st.session_state.get('detail_symbol')
    day=st.session_state.get('session_day')
    day_changed=st.session_state.get('detail_day')!=day
    if day_changed or current is None:
        if current not in symbols or not daily.loc[daily['symbol']==current,'s'].notna().any():
            st.session_state['detail_symbol']=symbols[0] if symbols else None
        st.session_state['detail_day']=day
    current=st.session_state.get('detail_symbol')
    if current and current not in symbols: symbols.append(current)
    tabs=st.tabs(SUBTABS[TABS[1]],key='detail_view',on_change='rerun')
    if not symbols:
        for panel in tabs:
            with panel: st.info('Ngày này chưa có mã kẹt trần/sàn để vẽ. Chọn một phiên khác ở đầu trang.')
        return
    selected=st.session_state.get('detail_view',SUBTABS[TABS[1]][0])
    with tabs[SUBTABS[TABS[1]].index(selected)]:
        summary=st.empty()
        picker,export=st.columns([2,5],vertical_alignment='bottom')
        symbol=picker.selectbox(T['symbol'],symbols,key='detail_symbol',format_func=lambda s:s+(' · '+SIDES[sides[s]] if s in sides else ''),help=H['symbol'],label_visibility='collapsed')
    merged=merged_detail(grid[grid['symbol']==symbol].sort_values('slot'),daily[daily['symbol']==symbol])
    for index,panel in enumerate(tabs):
        if SUBTABS[TABS[1]][index]==selected:
            summary.markdown(summary_html(detail_sentence(merged,symbol)),unsafe_allow_html=True)
        else:
            with panel: st.markdown(summary_html(detail_sentence(merged,symbol)),unsafe_allow_html=True)
    with export: download(merged[['slot','q','r','t','d','s','delta_s','gap']].rename(columns=COLUMNS),'Chuỗi một mã','detail')
    with tabs[0]:
        if not merged['state'].isin(['CEIL','FLOOR']).any() or not merged['s'].notna().any():
            st.info(f'{symbol} chưa có điểm sức mạnh hợp lệ hôm nay. Thử một mã khác bên dưới.')
            from hct.app.interaction import queue_symbol
            suggestions=[s for s in symbols if s!=symbol][:3]
            for col,suggestion in zip(st.columns(max(1,len(suggestions))),suggestions):
                col.button('Xem '+suggestion,key='suggest_'+suggestion,on_click=queue_symbol,args=(suggestion,),help=H['symbol'])
        else: plot_chart(mark_cursor(chart_series(merged,params.get('q33'),params.get('q67')),day,st.session_state['moment']),'story','symbol_story',310)
    with tabs[1]:
        st.session_state.setdefault('compare_symbols',comparison_defaults(daily,grid,st.session_state['moment']) or [symbol])
        st.session_state['compare_symbols']=[s for s in st.session_state['compare_symbols'] if s in symbols][:3]
        if day_changed and not st.session_state['compare_symbols']:
            st.session_state['compare_symbols']=[symbol]
        compare=st.multiselect(T['compare'],symbols,key='compare_symbols',max_selections=3,help=H['compare'])
        if compare:
            comparison=merged_detail(grid[grid['symbol'].isin(compare)].sort_values(['symbol','slot']),daily[daily['symbol'].isin(compare)])
            if comparison['s'].notna().any():
                plot_chart(mark_cursor(comparison_chart(comparison,compare),day,st.session_state['moment']),'compare','symbol_comparison',290)
            else: st.info('Các mã đang chọn chưa có điểm hôm nay. Hãy chọn mã khác trong ô so sánh.')
        else: st.info('Chọn ít nhất một mã để so sánh.')
    with tabs[2]:
        alerts=alert_history(merged,cfg['model']['alert_horizon_minutes'])
        render_table(hide_empty_columns(alerts,('Phút rời biên','Ghi chú')),note='alerts')
        download(alerts,'Các lần cảnh báo','symbol_alerts')


def experiment(filtered,evaluation):
    notice,preview_export,official_export=st.columns([2.7,1.1,1.2],vertical_alignment='center')
    notice.warning(T['experiment_notice'])
    left,right=st.columns([1,1.2],gap='large')
    with left:
        cols=st.columns(3)
        weights=[c.slider(T[key],0.,1.,1/3,.01,key=key,help=H['weight']) for c,key in zip(cols,('weight_r','weight_t','weight_d'))]
        if sum(weights)==0: st.info(T['zero_weights'])
        else:
            preview=preview_weights(filtered,weights).rename(columns={'symbol':T['symbol'],'s':T['official_s'],'s_preview':T['preview_s']})
            render_table(preview,height=180,note='weights',column_config={T['official_s']:st.column_config.ProgressColumn(min_value=0,max_value=100,format='%.1f',help=H['s']),T['preview_s']:st.column_config.ProgressColumn(min_value=0,max_value=100,format='%.1f',help=H['weight'])})
            with preview_export: download(preview,'Điểm xem thử','weights_preview')
    with right:
        if evaluation and evaluation.get('sensitivity'):
            plot_chart(sensitivity_chart(evaluation['sensitivity']),'sensitivity','sensitivity_chart',300)
            st.caption('Trục bắt đầu từ 0,8 để nhìn rõ khác biệt; giá trị AUC không thay đổi.')
            with official_export: download(pd.DataFrame(evaluation['sensitivity']),'Độ nhạy đã lưu','sensitivity')
        else: st.info('Chưa có kết quả độ nhạy đã lưu.')


def validation(path,params,cfg,filtered):
    evaluation=params.get('evaluation')
    tabs=st.tabs(SUBTABS[TABS[2]],key='validation_view',on_change='rerun')
    if not evaluation:
        with tabs[0]: st.info(T['no_evaluate'])
        with tabs[2]: experiment(filtered,None)
        with tabs[3]: st.info('Chưa có kết quả kiểm chứng để mô tả giới hạn.')
        return
    paired=saved_paired(path,evaluation)
    all_methods=evaluation['groups'].get('all',[])
    official_s=next((m for m in all_methods if m['name']=='S'),{})
    intro=f"Đối chiếu trên {official_s.get('n_events',0)} quan sát kiểm tra, từ {official_s.get('n_clusters',0)} nhóm mã × ngày; không tính lại mô hình."
    with tabs[0]:
        conclusion=('Toàn mẫu kiểm tra: ' if st.session_state.get('validation_scope','all')!='all' else '')+main_conclusion(evaluation,paired)
        st.markdown('<div class="hct-conclusion" role="note" style="font-size:1.15rem;font-weight:700;padding:16px 20px;background:#eee6f6;border:1px solid #d6c5e6;border-radius:16px;margin-bottom:16px">'+html.escape(conclusion)+'</div>',unsafe_allow_html=True)
        intro_col,scope_col,export_col=st.columns([2.8,1.2,1.1],vertical_alignment='center')
        intro_area=intro_col.empty()
        scopes=['all']+[s for s in evaluation['groups'] if s!='all']
        label=lambda v:{'all':T['scope_all'],'CEIL':T['scope_ceil'],'FLOOR':T['scope_floor']}.get(v,v)
        scope=scope_col.selectbox(T['select_scope'],scopes,format_func=label,key='validation_scope',help=H['scope'],label_visibility='collapsed')
        methods=evaluation['groups'][scope]; left,right=st.columns([1.3,1],gap='medium')
        shown=next((m for m in methods if m['name']=='S'),{})
        intro_area.markdown(summary_html(f"Nhóm này: {shown.get('n_events',0)} quan sát, {shown.get('n_clusters',0)} nhóm mã × ngày; kết quả đã lưu."),unsafe_allow_html=True)
        with export_col: download(pd.DataFrame(methods),'Kết quả chính','comparison')
        with left:
            warning=cluster_warning(methods,cfg['validation']['bootstrap']['min_clusters'])
            if warning: st.warning(warning)
            render_metrics(metric_table(methods),methods,cfg['validation']['bootstrap']['min_clusters'])
        with right: plot_chart(auc_chart(methods),'auc','group_auc',300)
    with tabs[1]:
        st.markdown(summary_html(f"Có {len(paired)} phép so sánh S với các cách đơn giản; khoảng chứa 0 nghĩa là chưa phân biệt được."),unsafe_allow_html=True)
        st.caption('Bổ sung, thêm sau khi đã thấy kết quả · toàn bộ tập kiểm tra.')
        if paired:
            st.caption(f"Bootstrap {paired[0]['B']:,} lần, seed {paired[0]['seed']}".replace(',','.'))
            left,right=st.columns([1.1,1],gap='large')
            with left: render_table(paired_frame(paired),note='paired'); download(pd.DataFrame(paired),'So sánh cặp','paired')
            with right: plot_chart(paired_chart(paired),'paired','paired_auc',300)
        else: st.info('Chưa có bảng so sánh cặp đã lưu khớp nguồn, mô hình và tập kiểm tra này.')
    with tabs[2]:
        st.markdown(summary_html(f"Có {len(evaluation.get('sensitivity',[]))} cấu hình đã kiểm; thanh trượt bên dưới chỉ cho xem thử điểm."),unsafe_allow_html=True)
        experiment(filtered,evaluation)
    with tabs[3]:
        st.markdown(summary_html(f"Chỉ có {len(evaluation['test_days'])} phiên kiểm tra; kết quả có giới hạn, chưa thể suy rộng cho mọi mã hay mọi phiên."),unsafe_allow_html=True)
        a,b=st.columns(2,gap='large')
        with a:
            st.subheader('Phạm vi mẫu kiểm tra')
            st.caption('Train: '+', '.join(evaluation['train_days'])+' · Test: '+', '.join(evaluation['test_days']))
            group=evaluation['groups']
            render_table(pd.DataFrame([{'Phía':SIDES[s],'Số quan sát':group[s][0]['n_events'],'Số cụm':group[s][0]['n_clusters']} for s in ('CEIL','FLOOR')]),height=150)
            st.write(evaluation.get('limitation',T['limits_body'].format(n_test_days=len(evaluation['test_days']))))
        with b:
            st.subheader('Đọc kết quả có chừng mực')
            st.caption('Ít nhóm mã × ngày làm kết quả chưa chắc. Mẫu nghiêng về một phía thì không suy rộng sang phía kia. Nhãn dựa vào hàng chờ lúc 14:45:30, không suy từ giá đóng cửa (DEC-1).')
            render_table(pd.DataFrame([evaluation['alert']]).rename(columns={'n_alert':'Số cảnh báo','precision_break_15m':'Tỷ lệ hàng chờ vỡ trong 15 phút sau cảnh báo','base_rate_non_alert':'Tỷ lệ nền','mean_lead_min':'Báo trước trung bình (phút)','note':'Ghi chú'}))


def data_quality(quality,stamp=None):
    values=dict(zip(quality['metric'],quality['value'])) if not quality.empty else {}
    st.markdown(summary_html(H['quality_intro']),unsafe_allow_html=True)
    with st.container(key='quality_content'):
        st.subheader('Chất lượng dữ liệu cả phiên',help=H['quality'])
        rejected=quality[quality['metric'].str.startswith('rejected:')]['value'].dropna() if not quality.empty else pd.Series(dtype=float)
        for col,label,value in zip(st.columns(3),('Tin nhận','Tin chấp nhận','Tin loại'),(values.get('raw_total'),values.get('accepted'),rejected.sum() if not rejected.empty else None)):
            col.metric(label,f'{int(value):,}' if value is not None and pd.notna(value) else '—',help=H['quality'])
        source=T['source'] if st.session_state.get('mock_source') else T['source_real'] if st.session_state.get('data_source')=='real' else T['unknown_source']
        st.caption(source+' · Tin gần nhất: '+(str(stamp)+' · UTC+7' if stamp else '—'))
        details=quality[~quality['metric'].isin(['raw_total','accepted','source_mock'])].drop(columns='trading_date',errors='ignore') if not quality.empty else quality
        render_table(quality_frame(details),all_rows=True,note='quality')
        download(quality_frame(quality),'Chất lượng dữ liệu','quality')


def render(path,cfg):
    apply_pending()
    if st.session_state.get('chapter') not in (*TABS,GLOSSARY): st.session_state['chapter']=TABS[0]
    sidebar(); apply_theme(); exists=path.exists()
    models=table(path,'models') if exists else pd.DataFrame(); quality=table(path,'data_quality') if exists else pd.DataFrame()
    params,model_cfg,official,source=source_metadata(models,quality)
    frozen=st.session_state.get('_frozen_live_view') if st.session_state.get('view_mode')==T['live_mode'] and st.session_state.get('live_paused') else None
    if frozen:
        models,quality,params,model_cfg,official,source=(frozen[k] for k in ('models','quality','params','model_cfg','official','source'))
    st.session_state['mock_source']=source=='mock'; st.session_state['data_source']=source
    dates=session_dates(path) if exists else []
    split={date:kind for kind,key in (('train','train_days'),('test','test_days')) for date in (official or params).get(key,[])}
    day,direct,dates=header(path,dates,source,split,cfg)
    state=frozen.get('state') if frozen else live_state(path) if direct else None
    if state and state['trading_date']==day:
        snapshot=json.loads(state['model_json']); params,model_cfg=snapshot['params'],snapshot['config']
    if st.session_state['chapter']==GLOSSARY:
        for key in ('detail_symbol','compare_symbols','detail_day','moment','moment_day','replay_speed','side_filter','band_filter','alerts_filter','symbol_search','market_view','detail_view','validation_view'):
            if key in st.session_state: st.session_state[key]=st.session_state[key]
        render_glossary(params,{**cfg,**model_cfg})
        journey();footer();return
    if st.session_state.get('playback_day')!=day: st.session_state['playing']=False; st.session_state['playback_day']=day
    daily=table(path,'scores',where='trading_date=?',params=(day,)) if exists and day else pd.DataFrame()
    grid=table(path,'grid_states',where='trading_date=?',params=(day,)) if exists and day else pd.DataFrame()
    stamp=latest_event(path,day) if exists and day else None
    live_health=health(path) if direct else None
    if frozen:
        daily,grid,stamp,live_health=(frozen[k] for k in ('daily','grid','stamp','health'))
    if direct:
        minute=now_vietnam().strftime('%H:%M')
        if not daily.empty: daily=daily[daily['slot']<=minute]
        if not grid.empty: grid=grid[grid['slot']<=minute]
    if models.empty and not grid.empty: daily=fallback_scores(grid,cfg['features']['w_minutes'])
    if direct and not frozen:
        st.session_state['_last_live_view']={k:v for k,v in locals().copy().items() if k in ('models','quality','params','model_cfg','official','source','state','daily','grid','stamp')}
        st.session_state['_last_live_view']['health']=live_health
    render_transport(cfg,direct,sorted(grid['slot'].unique()) if not grid.empty else (),live_health,
                     sorted(daily['slot'].unique()) if not daily.empty else (),has_data=not daily.empty)
    if direct and live_health and live_health.get('stale'):
        st.markdown('<div class="hct-live-warning" role="alert">'+html.escape(T['live_stale'])+'</div>',unsafe_allow_html=True)
    if not exists or not dates:
        st.info(empty_live_message() if direct else T['missing'] if not exists else T['empty']); footer(); return
    with st.container(key='chapter_content'):
        with st.container(key='motion_mount'):
            st.html(background_html(st.session_state.get('motion_enabled',True)))
        with st.container(key='chapter_0'):
            if daily.empty or grid.empty:
                st.info(empty_live_message() if direct else T['empty']); filtered=daily.iloc[0:0]
            else:
                if models.empty: st.info(T['no_model'])
                filtered=market(daily,params,cfg,models.empty,direct,sorted(grid['slot'].unique()) if direct else None,quality[quality['trading_date']==day] if not quality.empty else quality,stamp)
        with st.container(key='chapter_1'):
            if daily.empty or grid.empty: st.info(empty_live_message() if direct else T['empty'])
            else: detail(daily,grid,params,cfg)
        with st.container(key='chapter_2'):
            validation(path,official or params,cfg,filtered if filtered is not None else daily.iloc[0:0])
        journey()
    footer()


def live_database(replay_path):
    return Path(replay_path).parent/'hct_live.db'


def main():
    icon=logo_path()
    st.set_page_config(page_title=page_title(),page_icon=str(icon) if icon else '🔒',layout='wide',initial_sidebar_state='expanded')
    try:
        cfg=load_config(); path=Path(os.environ.get('HCT_DB',ROOT/cfg['paths']['hct_db']))
        if path.name=='hct_official.db' and path.parent.name.startswith('official_real_'): path=ROOT/cfg['paths']['hct_db']
        if st.session_state.get('view_mode')==T['live_mode']:
            path=live_database(path)
        render(path,cfg)
    except Exception:
        logging.getLogger(__name__).exception('Dashboard render failure'); st.error(T['error']); footer()


if __name__=='__main__': main()
