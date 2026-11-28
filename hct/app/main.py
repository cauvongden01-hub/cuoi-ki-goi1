"""Read-only narrative dashboard: three sidebar chapters and bounded subtabs."""
import html,json,logging,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
import pandas as pd
import streamlit as st
from hct.config import load_config
from hct.timeutil import now_vietnam,parse_ts
from hct.app.strings_vi import TEXT as T,TABS,SIDES,BANDS,STATUS,COLUMNS
from hct.app.help_texts import HELP as H,CHART_NOTES
from hct.app.queries import table,session_dates,latest_event,saved_paired
from hct.app.modes import mode_controls,live_state
from hct.app.theme import apply_theme
from hct.app.interaction import (apply_pending,select_row,filter_scores,preview_weights,playback_start,playback_stop,playback_step,replay_interval)
from hct.app.tables import render_table
from hct.app.views import (present_scores,quality_frame,fallback_scores,metric_table,distribution,chart_series,comparison_chart,auc_chart,sensitivity_chart)
from hct.app.validation_view import render_metrics,cluster_warning,paired_frame,main_conclusion
from hct.app.tab_views import alert_history,paired_chart,definition_html
from hct.app.background import background_html
from hct.app.interaction import jump,continue_to
from hct.app.editorial import STORIES

SUBTABS={TABS[0]:('Tổng quan','Danh sách mã','Chưa chấm điểm','Dữ liệu & giải thích'),TABS[1]:('Diễn biến','So sánh mã','Các lần cảnh báo'),TABS[2]:('Kết quả chính','So sánh cặp','Độ nhạy trọng số','Giới hạn')}
CHAPTER_LABELS=tuple(f'Chương {i} · '+T[f'chapter_{i}'] for i in (1,2,3))


def open_glossary():
    jump(TABS[0])
    st.session_state['market_view']='Dữ liệu & giải thích'


def sidebar():
    with st.sidebar:
        st.markdown('<div class="hct-brand"><span class="hct-monogram">H</span><div>HCT<small>ANALYTICS</small></div></div><div class="hct-brand-note">Dữ liệu làm nền cho câu chuyện.</div>',unsafe_allow_html=True)
        st.caption('HÀNH TRÌNH KHÁM PHÁ')
        for index,(chapter,label) in enumerate(zip(TABS,CHAPTER_LABELS)):
            st.button(label,key=f'nav_{index}',on_click=jump,args=(chapter,),width='stretch',help=H['chapter'])
        st.divider()
        st.selectbox(T['replay_speed'],[1,10,60],index=2,format_func=lambda value:f'{value}x',key='replay_speed',disabled=st.session_state.get('view_mode')==T['live_mode'],help=H['speed'])
        st.button('ⓘ Chú giải chỉ số',key='open_glossary',on_click=open_glossary,width='stretch',help=H['glossary'])
        st.toggle('Nền động',value=True,key='motion_enabled',help=H['motion'])
        st.caption('Tắt để tạm dừng nền động và giảm tải máy.')
        if st.session_state.get('motion_enabled',True):
            st.markdown('<div class="hct-reduced-motion-note" role="status">Giảm chuyển động đang bật: nền dùng ảnh tĩnh. Tắt chế độ này của máy/trình duyệt để phát nền ở tốc độ gốc.</div>',unsafe_allow_html=True)


def journey():
    index=TABS.index(st.session_state['chapter']); following=(index+1)%3
    with st.container(key='chapter_journey'):
        text,button=st.columns([1,1.4],vertical_alignment='center')
        text.markdown('<div class="hct-journey-copy"><span>TIẾP TỤC HÀNH TRÌNH</span><strong>'+html.escape(STORIES[index]['next'])+'</strong></div>',unsafe_allow_html=True)
        button.button(CHAPTER_LABELS[following]+' →',key='continue_chapter',on_click=continue_to,args=(TABS[following],),width='stretch',help=H['journey'])


def footer():
    st.markdown('<div class="hct-footer">'+html.escape(T['disclaimer'])+'</div>',unsafe_allow_html=True)


def plot_chart(fig,note,key,height):
    fig.update_layout(height=height)
    with st.container(key='plot_frame_'+key,border=False):
        st.plotly_chart(fig,width='stretch',height='stretch',key=key,config={'displayModeBar':False,'scrollZoom':True,'displaylogo':False})
    read,meaning=CHART_NOTES[note]
    st.markdown('<div class="hct-chart-notes" data-chart="'+key+'"><p><b>Cách đọc:</b> '+html.escape(read)+'</p><p><b>Ý nghĩa:</b> '+html.escape(meaning)+'</p></div>',unsafe_allow_html=True)


def download(frame,name,key):
    labelled=frame.copy()
    labelled.insert(0,'nguon',T['source'] if st.session_state.get('mock_source') else T['source_real'] if st.session_state.get('data_source')=='real' else T['unknown_source'])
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
        with st.container(key='live_status'): health_area=st.container()
        with st.container(key='hero_mode'): direct=mode_controls(path,health_area)
        story=STORIES[TABS.index(st.session_state.get('chapter',TABS[0]))]
        st.markdown('<div class="hct-hero"><div class="hct-kicker">HCT ANALYTICS / HOSE <span>CHƯƠNG '+story['step']+' · '+story['verb']+'</span></div><h1>'+html.escape(T['title'])+'</h1><p>'+html.escape(story['lead'])+'</p></div><div class="hct-folio" aria-hidden="true">'+story['step']+'</div>',unsafe_allow_html=True)
        if direct:
            dates=[now_vietnam().date().isoformat()]; st.session_state['session_day']=dates[0]; st.session_state['playing']=False
        elif dates and st.session_state.get('session_day') not in dates: st.session_state['session_day']=dates[-1]
        with st.container(key='hero_controls'):
            badge,date,refresh=st.columns([1.3,1.4,.85],vertical_alignment='center')
            label=T['source'] if source=='mock' else T['source_real'] if source=='real' else T['unknown_source']
            badge.markdown(f'<div class="hct-source-pill {source or "unknown"}" role="status" title="{html.escape(H["source"],quote=True)}"><span class="hct-source-dot" aria-hidden="true"></span>'+html.escape(label)+'</div>',unsafe_allow_html=True)
            day=date.selectbox(T['date'],dates,index=None if 'session_day' in st.session_state else len(dates)-1 if dates else None,key='session_day',format_func=lambda value:f'{value} · {splits[value]}' if value in splits else value,disabled=direct,help=H['date'],label_visibility='collapsed')
            if refresh.button(T['refresh'],key='refresh',help=H['refresh'],width='stretch'):
                st.cache_data.clear(); st.rerun()
        if not direct:
            with health_area:
                stamp=latest_event(path,day) if day and path.exists() else None
                st.caption('Tin gần nhất: '+(str(stamp)[-8:] if stamp else '—')+' · UTC+7')
                now=now_vietnam()
                if stamp and day==now.date().isoformat() and any(a<=now.strftime('%H:%M')<=b for a,b in cfg['grid']['sessions']) and (now-parse_ts(stamp)).total_seconds()>300:
                    st.markdown('<div class="hct-health-message warning" role="alert">'+html.escape(T['stale'])+'</div>',unsafe_allow_html=True)
        return day,direct,dates


def market(daily,params,cfg,models_empty,direct,live_slots=None,quality=None):
    if st.session_state.get('pending_chapter') or bool(st.session_state.get('playing'))!=st.session_state.get('timer_active',False): st.rerun()
    slots=live_slots if direct and live_slots else list(cfg['model']['observation_slots'])
    if direct: st.session_state['moment']=slots[-1]
    if st.session_state.get('moment') not in slots: st.session_state['moment']=slots[-1]
    if playback_step(slots): st.rerun()
    tabs=st.tabs(SUBTABS[TABS[0]],key='market_view',on_change='rerun')
    with tabs[0]:
        metric_area=st.container(key='overview_metrics')
        a,b=st.columns([1,1.6],gap='medium')
        with a:
            with st.container(key='overview_filters'):
                slider,play,stop=st.columns([3,1.2,1.2],vertical_alignment='bottom')
                slider.select_slider(T['time'],options=slots,key='moment',disabled=direct,help=H['moment'])
                play.button(T['play'],key='play',on_click=playback_start,args=(slots,),disabled=direct or st.session_state.get('playing',False),help=H['play'])
                stop.button(T['stop'],key='stop',on_click=playback_stop,disabled=direct or not st.session_state.get('playing',False),help=H['stop'])
                f1,f2=st.columns(2)
                side=f1.selectbox(T['side'],['all','CEIL','FLOOR'],format_func=lambda v:T['all'] if v=='all' else SIDES[v],key='side_filter',help=H['side_filter'])
                band=f2.selectbox(T['band'],['all','MONG','TRUNG_BINH','MANH'],format_func=lambda v:T['all'] if v=='all' else BANDS[v],key='band_filter',help=H['band_filter'])
                only=st.checkbox(T['only_alerts'],key='alerts_filter',help=H['alerts_filter'])
                search=st.text_input(T['search'],key='symbol_search',help=H['search'])
        current=daily[daily['slot']==st.session_state['moment']]
        eligible=current[current['status']=='OK'] if not models_empty else current[current['side'].isin(['CEIL','FLOOR'])]
        filtered=filter_scores(eligible,side,band,only,search)
        values=counts(filtered)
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
        st.caption(f"Mốc {st.session_state['moment']} · {len(filtered)} mã trong bộ lọc. Chọn dòng để theo dõi mã ở Chương 2.")
        key='market_table_'+'|'.join([str(st.session_state.get('session_day')),st.session_state['moment'],side,band,str(only),search])
        display=present_scores(filtered)
        if display.empty: st.info(T['filter_empty'])
        render_table(display,key=key,low=params.get('q33'),high=params.get('q67'),height=320,selection_mode=['single-row','single-cell'],on_select=lambda:select_row(key,filtered['symbol'].tolist()))
        download(display,T['list'],'current')
    with tabs[2]:
        rejected=current[current['status']!='OK'][['symbol','status']].copy()
        rejected['status']=rejected['status'].map(STATUS).fillna(T['no_limit'])
        render_table(rejected.rename(columns=COLUMNS),height=320)
        download(rejected,'Chưa chấm điểm','rejected')
    with tabs[3]: data_explanation(quality if quality is not None else pd.DataFrame(),params)
    return filtered


def detail(daily,grid,params,cfg):
    symbols=sorted(grid['symbol'].unique()); ranked=daily.dropna(subset=['s']).sort_values('s',ascending=False)
    if st.session_state.get('detail_symbol') not in symbols: st.session_state['detail_symbol']=ranked.iloc[0]['symbol'] if not ranked.empty else symbols[0]
    tabs=st.tabs(SUBTABS[TABS[1]],key='detail_view',on_change='rerun')
    selected=st.session_state.get('detail_view',SUBTABS[TABS[1]][0])
    with tabs[SUBTABS[TABS[1]].index(selected)]:
        picker,export=st.columns([2,5],vertical_alignment='bottom')
        symbol=picker.selectbox(T['symbol'],symbols,key='detail_symbol',help=H['symbol'],label_visibility='collapsed')
    merged=merged_detail(grid[grid['symbol']==symbol].sort_values('slot'),daily[daily['symbol']==symbol])
    with export: download(merged[['slot','q','r','t','d','s','delta_s','gap']].rename(columns=COLUMNS),'Chuỗi một mã','detail')
    with tabs[0]:
        if not merged['state'].isin(['CEIL','FLOOR']).any(): st.caption(T['no_limit'])
        plot_chart(chart_series(merged,params.get('q33'),params.get('q67')),'story','symbol_story',320)
    with tabs[1]:
        st.session_state.setdefault('compare_symbols',[symbol])
        st.session_state['compare_symbols']=[s for s in st.session_state['compare_symbols'] if s in symbols][:3]
        compare=st.multiselect(T['compare'],symbols,key='compare_symbols',max_selections=3,help=H['compare'])
        if compare:
            chart=comparison_chart(merged_detail(grid[grid['symbol'].isin(compare)].sort_values(['symbol','slot']),daily[daily['symbol'].isin(compare)]),compare)
            plot_chart(chart,'compare','symbol_comparison',290)
        else: st.info('Chọn ít nhất một mã để so sánh.')
    with tabs[2]:
        alerts=alert_history(merged,cfg['model']['alert_horizon_minutes'])
        render_table(alerts,height=290); download(alerts,'Các lần cảnh báo','symbol_alerts')


def experiment(filtered,evaluation):
    st.warning(T['experiment_notice'])
    left,right=st.columns([1,1.2],gap='large')
    with left:
        cols=st.columns(3)
        weights=[c.slider(T[key],0.,1.,1/3,.01,key=key,help=H['weight']) for c,key in zip(cols,('weight_r','weight_t','weight_d'))]
        if sum(weights)==0: st.info(T['zero_weights'])
        else:
            preview=preview_weights(filtered,weights).rename(columns={'symbol':T['symbol'],'s':T['official_s'],'s_preview':T['preview_s']})
            render_table(preview,height=220,column_config={T['official_s']:st.column_config.ProgressColumn(min_value=0,max_value=100,format='%.1f',help=H['s']),T['preview_s']:st.column_config.ProgressColumn(min_value=0,max_value=100,format='%.1f',help=H['weight'])})
            download(preview,'Trọng số xem thử','weights_preview')
    with right:
        if evaluation and evaluation.get('sensitivity'):
            plot_chart(sensitivity_chart(evaluation['sensitivity']),'sensitivity','sensitivity_chart',300)
            download(pd.DataFrame(evaluation['sensitivity']),'Độ nhạy chính thức','sensitivity')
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
    with tabs[0]:
        scopes=['all']+[s for s in evaluation['groups'] if s!='all']
        label=lambda v:{'all':T['scope_all'],'CEIL':T['scope_ceil'],'FLOOR':T['scope_floor']}.get(v,v)
        scope=st.selectbox(T['select_scope'],scopes,format_func=label,key='validation_scope',help=H['scope'])
        methods=evaluation['groups'][scope]; left,right=st.columns([1.3,1],gap='medium')
        with left:
            warning=cluster_warning(methods,cfg['validation']['bootstrap']['min_clusters'])
            if warning: st.warning(warning)
            render_metrics(metric_table(methods),methods,cfg['validation']['bootstrap']['min_clusters'])
            st.markdown('<p class="hct-conclusion">'+html.escape(main_conclusion(evaluation,paired))+'</p>',unsafe_allow_html=True)
            download(pd.DataFrame(methods),'Kết quả chính','comparison')
        with right: plot_chart(auc_chart(methods),'auc','group_auc',300)
    with tabs[1]:
        st.caption('Bổ sung, thêm sau khi đã thấy kết quả · toàn bộ tập kiểm tra.')
        if paired:
            left,right=st.columns([1.1,1],gap='large')
            with left: render_table(paired_frame(paired),height=240); download(pd.DataFrame(paired),'So sánh cặp','paired')
            with right: plot_chart(paired_chart(paired),'paired','paired_auc',300)
        else: st.info('Chưa có bảng so sánh cặp đã lưu khớp nguồn, mô hình và tập kiểm tra này.')
    with tabs[2]: experiment(filtered,evaluation)
    with tabs[3]:
        a,b=st.columns(2,gap='large')
        with a:
            st.subheader('Phạm vi mẫu kiểm tra')
            st.caption('Train: '+', '.join(evaluation['train_days'])+' · Test: '+', '.join(evaluation['test_days']))
            group=evaluation['groups']
            render_table(pd.DataFrame([{'Phía':SIDES[s],'Số quan sát':group[s][0]['n_events'],'Số cụm':group[s][0]['n_clusters']} for s in ('CEIL','FLOOR')]),height=150)
            st.write(evaluation.get('limitation',T['limits_body'].format(n_test_days=len(evaluation['test_days']))))
        with b:
            st.subheader('Đọc kết quả có chừng mực')
            st.write('Ít cụm mã × ngày làm khoảng tin cậy thiếu ổn định; huy hiệu tham khảo ở kết quả chính đánh dấu điều này.')
            st.write('Nếu mẫu nghiêng về một phía, chưa thể suy rộng sang phía còn lại. Điểm cao hơn chưa chứng minh phương án tốt hơn; xem khoảng chênh lệch ở So sánh cặp.')
            st.write('Nhãn chính là trạng thái sổ lệnh lúc 14:45:30; giá đóng cửa REST chạm biên không chứng minh còn hàng chờ. Không dùng REST dự phòng (DEC-1).')
            render_table(pd.DataFrame([evaluation['alert']]).rename(columns={'n_alert':'Số cảnh báo','precision_break_15m':'Độ chính xác vỡ trong 15 phút','base_rate_non_alert':'Tỷ lệ nền','mean_lead_min':'Báo trước trung bình (phút)','note':'Ghi chú'}),height=100)


def data_explanation(quality,params):
    left,right=st.columns([1,1.1],gap='large')
    with left:
        st.subheader('Chất lượng dữ liệu cả phiên',help=H['quality'])
        values=dict(zip(quality['metric'],quality['value'])) if not quality.empty else {}
        rejected=quality[quality['metric'].str.startswith('rejected:')]['value'].dropna() if not quality.empty else pd.Series(dtype=float)
        for col,label,value in zip(st.columns(3),('Tin nhận','Tin chấp nhận','Tin loại'),(values.get('raw_total'),values.get('accepted'),rejected.sum() if not rejected.empty else None)):
            col.metric(label,f'{int(value):,}' if value is not None and pd.notna(value) else '—',help=H['quality'])
        details=quality[~quality['metric'].isin(['raw_total','accepted','source_mock'])].drop(columns='trading_date') if not quality.empty else quality
        render_table(quality_frame(details),height=230); download(quality_frame(quality),'Chất lượng dữ liệu','quality')
    with right:
        st.subheader('Chỉ số, nguồn và giờ sàn'); st.html(definition_html())
        st.caption('Mốc phân mức đã lưu: q33 = '+('—' if params.get('q33') is None else f"{params['q33']:.2f}")+' · q67 = '+('—' if params.get('q67') is None else f"{params['q67']:.2f}"))


def render(path,cfg):
    apply_pending()
    if st.session_state.get('chapter') not in TABS: st.session_state['chapter']=TABS[0]
    sidebar(); apply_theme(); exists=path.exists()
    models=table(path,'models') if exists else pd.DataFrame(); quality=table(path,'data_quality') if exists else pd.DataFrame()
    params,model_cfg,official,source=source_metadata(models,quality)
    st.session_state['mock_source']=source=='mock'; st.session_state['data_source']=source
    dates=session_dates(path) if exists else []
    split={date:kind for kind,key in (('train','train_days'),('test','test_days')) for date in (official or params).get(key,[])}
    day,direct,dates=header(path,dates,source,split,cfg)
    if not exists or not dates:
        st.info(T['missing'] if not exists else T['empty']); footer(); return
    if st.session_state.get('playback_day')!=day: st.session_state['playing']=False; st.session_state['playback_day']=day
    state=live_state(path) if direct else None
    if state and state['trading_date']==day:
        snapshot=json.loads(state['model_json']); params,model_cfg=snapshot['params'],snapshot['config']
    daily=table(path,'scores',where='trading_date=?',params=(day,)); grid=table(path,'grid_states',where='trading_date=?',params=(day,))
    if direct:
        minute=now_vietnam().strftime('%H:%M')
        if not daily.empty: daily=daily[daily['slot']<=minute]
        if not grid.empty: grid=grid[grid['slot']<=minute]
    if models.empty and not grid.empty: daily=fallback_scores(grid,cfg['features']['w_minutes'])
    st.session_state['timer_active']=bool(st.session_state.get('playing'))
    with st.container(key='chapter_content'):
        with st.container(key='motion_mount'):
            st.html(background_html(st.session_state.get('motion_enabled',True)))
        with st.container(key='chapter_0'):
            @st.fragment(run_every=replay_interval() if st.session_state.get('playing') and not direct else None,key='market_playback')
            def live_market():
                if daily.empty or grid.empty: st.info(T['empty']); return daily.iloc[0:0]
                if models.empty: st.info(T['no_model'])
                return market(daily,params,cfg,models.empty,direct,sorted(grid['slot'].unique()) if direct else None,quality[quality['trading_date']==day] if not quality.empty else quality)
            filtered=live_market()
        with st.container(key='chapter_1'):
            if daily.empty or grid.empty: st.info(T['empty'])
            else: detail(daily,grid,params,cfg)
        with st.container(key='chapter_2'):
            validation(path,official or params,cfg,filtered if filtered is not None else daily.iloc[0:0])
        journey()
    footer()


def main():
    st.set_page_config(page_title=T['title'],page_icon='◈',layout='wide',initial_sidebar_state='expanded')
    try:
        cfg=load_config(); path=Path(os.environ.get('HCT_DB',ROOT/cfg['paths']['hct_db']))
        if path.name=='hct_official.db' and path.parent.name.startswith('official_real_'): path=ROOT/cfg['paths']['hct_db']
        render(path,cfg)
    except Exception:
        logging.getLogger(__name__).exception('Dashboard render failure'); st.error(T['error']); footer()


if __name__=='__main__': main()
