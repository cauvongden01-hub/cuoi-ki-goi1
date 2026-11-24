"""Pastel three-chapter dashboard; every interaction is read-only and UI-local."""
import html
import json
import logging
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st
from hct.app.queries import table, session_dates, latest_event, saved_paired
from hct.app.strings_vi import TEXT as T, TABS, SIDES, BANDS, FLOOR_BANDS, STATUS, COLUMNS, ALERT_COLUMNS, HELP
from hct.app.theme import apply_theme
from hct.app.artwork import artwork_uri
from hct.app.modes import mode_controls, live_state
from hct.app.interaction import (apply_pending, jump, continue_to, select_row, filter_scores, preview_weights,
                                 playback_start, playback_stop, playback_step, replay_interval)
from hct.app.views import (band_text, quality_frame, present_scores, chart_series, metric_table,
                           fallback_scores, distribution, comparison_chart, auc_chart, sensitivity_chart)
from hct.app.tables import render_table
from hct.app.validation_view import cluster_warning, render_metrics, paired_frame, main_conclusion
from hct.config import load_config
from hct.timeutil import now_vietnam, parse_ts


def footer():
    st.markdown('<div class="hct-footer">' + html.escape(T["disclaimer"]) + '</div>', unsafe_allow_html=True)


def plot_chart(fig, **kwargs):
    return st.plotly_chart(fig,config={'displayModeBar':False,'scrollZoom':True,'displaylogo':False},**kwargs)


def heading(number, title, subtitle=""):
    markup = ('<div class="hct-chapter"><div class="hct-chapter-copy">'
              f'<div class="hct-kicker">CHƯƠNG {number:02d}</div>'
              f'<h2>{html.escape(title)}</h2><p>{html.escape(subtitle)}</p></div></div>')
    st.markdown(markup, unsafe_allow_html=True)


def hero_copy(values=None, slot=None):
    """Only format counts already used by the market cards, never estimate them."""
    values=values if values is not None else [None,None,None,None]
    cards=''.join(f'<div class="hct-hero-stat"><span>{html.escape(T[label])}</span>'
        f'<strong data-hero-count="{kind}">{"—" if value is None else value}</strong></div>'
        for label,kind,value in zip(('ceil_count','floor_count','alert_count'),('ceil','floor','alerts'),
                                   (values[0],values[1],values[3])))
    return ('<div class="hct-hero"><div class="hct-kicker">HCT ANALYTICS · HOSE</div><h1>'+
        html.escape(T['title'])+'</h1><p>'+html.escape(T['subtitle'])+'</p><div class="hct-hero-stats">'+cards+
        '</div><small>'+('Tại '+html.escape(slot)+' · theo bộ lọc đang chọn' if slot else 'Chưa có mốc dữ liệu')+'</small></div>')


def hero(dates=None, mock=False, source=None, splits=None):
    with st.container(key="hero_shell"):
        summary=st.empty()
        summary.markdown(hero_copy(),unsafe_allow_html=True)
        if dates is None:
            return None,summary
        with st.container(key="hero_controls"):
            badge, date_column, refresh_column = st.columns([1.4, 1.9, 1], vertical_alignment="center")
            with badge:
                label=T['source'] if mock else T['source_real'] if source in ('real','ssi','ssi_v3') else T['unknown_source']
                tone='mock' if mock else 'real' if source in ('real','ssi','ssi_v3') else 'unknown'
                st.markdown(f'<div class="hct-source-pill {tone}" role="status" title="{html.escape(label,quote=True)}"><span aria-hidden="true" class="hct-source-dot"></span>'+
                            '<span class="hct-source-label">'+html.escape(label)+'</span></div>',unsafe_allow_html=True)
            splits=splits or {}
            day = date_column.selectbox(T["date"], dates, index=None if 'session_day' in st.session_state else len(dates)-1, key="session_day",
                format_func=lambda value:f'{value} · {splits[value]}' if value in splits else value,
                label_visibility='collapsed',
                disabled=st.session_state.get('view_mode')==T['live_mode']) if dates else None
            if refresh_column.button(T["refresh"], key="refresh", width="stretch", icon="🔄"):
                st.cache_data.clear()
                st.rerun()
            return day,summary


def journey(next_chapter, table_key=None, symbols=()):
    with st.container(key=f"journey_{next_chapter}"):
        illustration = artwork_uri("illustrations")
        decoration = (f'<span class="hct-journey-art" aria-hidden="true" style="background-image:url({illustration})"></span>'
                      if illustration else "")
        ribbon = (f'<span class="hct-journey-ribbon" aria-hidden="true" style="background-image:url({illustration})"></span>'
                  if illustration else "")
        st.markdown('<div class="hct-journey-copy">' + decoration +
                    f'<h3>{html.escape(T["journey"])}</h3><p>{html.escape(T[f"journey_body_{next_chapter}"])}</p></div>' + ribbon, unsafe_allow_html=True)
        st.button(TABS[next_chapter] + " →", key=f"continue_{next_chapter}",
                  on_click=continue_to, args=(TABS[next_chapter],table_key,symbols), width="stretch", type="primary")


def download(frame, name, key):
    labelled = frame.copy()
    labelled.insert(0, "nguon", T["source"] if st.session_state.get("mock_source", False) else T["source_real"] if st.session_state.get("data_source") == "real" else T["unknown_source"])
    st.download_button(T["csv"].format(name=name), labelled.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"{key}.csv", mime="text/csv", key=key)


def display_terms():
    with st.popover(T["terms"] + " " + T["info_mark"]):
        for key, description in HELP.items():
            st.markdown(f"**{key.upper() if key != 'delta_s' else 'ΔS'}** · {description}")


def counts(frame):
    return [int((frame["side"] == "CEIL").sum()), int((frame["side"] == "FLOOR").sum()),
            int((frame["band"] == "MONG").sum()), int(frame["alert"].fillna(0).astype(bool).sum())]


def render_quality(path, day, quality, cfg):
    st.subheader(T["quality"], help=T["quality_help"])
    if quality.empty:
        st.info(T["empty"])
        return
    values = dict(zip(quality["metric"], quality["value"]))
    rejected = quality[quality["metric"].str.startswith("rejected:")]["value"].dropna()
    rows = [(T["raw_received"], values.get("raw_total")), (T["raw_accepted"], values.get("accepted")),
            (T["raw_rejected"], rejected.sum() if not rejected.empty else None),
            (T["raw_skipped"], values.get("skipped:other_channel"))]
    rendered_rows = []
    for label, value in rows:
        shown = f"{int(value):,}" if value is not None and pd.notna(value) else "—"
        tone = "rejected" if label == T["raw_rejected"] else "neutral" if label == T["raw_skipped"] or value is None else "accepted"
        rendered_rows.append(f'<div class="hct-quality-row"><span class="hct-quality-label"><span class="hct-dot {tone}"></span>{html.escape(label)}</span><strong>{shown}</strong></div>')
    st.markdown('<div class="hct-quality-rows">' + ''.join(rendered_rows) + '</div>', unsafe_allow_html=True)
    with st.expander(T["not_scored"] + " · " + T["quality"]):
        render_table(quality_frame(quality))
    stamp = latest_event(path, day)
    if stamp:
        st.caption(T["latest"].format(stamp=stamp))
        now = now_vietnam()
        if st.session_state.get('view_mode')!=T['live_mode'] and now.date().isoformat() == day and any(start <= now.strftime("%H:%M") <= end for start, end in cfg["grid"]["sessions"]) and (now - parse_ts(stamp)).total_seconds() > 300:
            st.warning(T["stale"])


def render_experiment(frame):
    with st.expander(T["experiment"]):
        st.warning(T["experiment_notice"])
        st.caption(T["experiment_help"])
        columns = st.columns(3)
        weights = [column.slider(T[key], 0.0, 1.0, 1/3, .01, key=key)
                   for column, key in zip(columns, ("weight_r", "weight_t", "weight_d"))]
        if sum(weights) == 0:
            st.info(T["zero_weights"])
            return
        preview = preview_weights(frame, weights)
        if preview.empty:
            st.info(T["experiment_empty"])
            return
        st.caption(T["normalised_weights"])
        render_table(preview.rename(columns={"symbol":T["symbol"], "s":T["official_s"], "s_preview":T["preview_s"]}),
                     column_config={T["official_s"]:st.column_config.ProgressColumn(min_value=0,max_value=100,format="%.1f",color="#a586c7"),
                                    T["preview_s"]:st.column_config.ProgressColumn(min_value=0,max_value=100,format="%.1f",color="#e4a361")})


def market(path, day, daily, quality, models_empty, params, cfg, dates, live_slots=None, hero_summary=None):
    if st.session_state.get("pending_chapter"):
        st.rerun()
    if bool(st.session_state.get("playing")) != st.session_state.get("timer_active", False):
        st.rerun()
    direct=st.session_state.get('view_mode')==T['live_mode']
    slots = live_slots if direct and live_slots else list(cfg["model"]["observation_slots"])
    if direct:
        st.session_state['playing']=False
        st.session_state['moment']=slots[-1]
    if st.session_state.get("moment") not in slots:
        st.session_state["moment"] = slots[-1]
    stopped = playback_step(slots)
    if stopped:
        st.rerun()
    with st.container(key="market_layout"):
        left, right = st.columns([1.95,1],gap="medium")
    with left:
        heading(1, T["chapter_1"])
        introduction = st.empty()
        metric_area = st.container(key="market_metrics")
        control_area = st.container(key="market_controls")
    with control_area:
        timeline, filters = st.columns([1.45,1],gap="medium")
        with timeline:
            control, play, stop = st.columns([4.5, 1.6, 1.6],vertical_alignment='bottom')
            control.select_slider(T["time"], options=slots, key="moment", help=T["play_help"],disabled=direct)
            play.button(T["play"], key="play", on_click=playback_start, args=(slots,), disabled=direct or st.session_state.get("playing",False))
            stop.button(T["stop"], key="stop", on_click=playback_stop, disabled=direct or not st.session_state.get("playing",False))
        with filters:
            a, b = st.columns(2)
            side = a.selectbox(T["side"], ["all","CEIL","FLOOR"], format_func=lambda v:T["all"] if v=="all" else SIDES[v], key="side_filter")
            bands = FLOOR_BANDS if side=="FLOOR" else BANDS
            band = b.selectbox(T["band"], ["all","MONG","TRUNG_BINH","MANH"], format_func=lambda v:T["all"] if v=="all" else bands[v], key="band_filter")
        c, d = st.columns([1,1.4],vertical_alignment="center")
        only_alerts = c.checkbox(T["only_alerts"], key="alerts_filter")
        search = d.text_input(T["search"], key="symbol_search", placeholder=T["search_placeholder"],label_visibility="collapsed")
    current = daily[daily["slot"] == st.session_state["moment"]]
    eligible = current[current["status"]=="OK"] if not models_empty else current[current["side"].isin(["CEIL","FLOOR"])]
    filtered = filter_scores(eligible, side, band, only_alerts, search)
    values = counts(filtered)
    if models_empty:
        values[2:] = [None, None]
    if hero_summary is not None:
        hero_summary.markdown(hero_copy(values,st.session_state['moment']),unsafe_allow_html=True)
    introduction.caption(T["intro_1"].format(slot=st.session_state["moment"],ceil=values[0],floor=values[1]))
    previous = None
    if not models_empty and day in dates and dates.index(day)>0:
        old = table(path,"scores",where="trading_date=? AND slot=?",params=(dates[dates.index(day)-1], st.session_state["moment"]))
        if not old.empty:
            previous = counts(filter_scores(old[old["status"]=="OK"],side,band,only_alerts,search))
    with metric_area:
        metrics = st.columns(4,gap="small")
    for index,(column,label,value) in enumerate(zip(metrics,("ceil_count","floor_count","thin_count","alert_count"),values)):
        delta = f"{value-previous[index]:+d} {T['previous']}" if previous is not None else None
        with column:
            with st.container(key=f"metric_{index}"):
                st.metric(T[label],value if value is not None else "—",delta=delta,delta_color="off")
                st.caption(T["metric_note"])
    with left:
        with st.container(border=True,key="market_card"):
            st.subheader(T["list"])
            st.caption(T["selection_hint"])
            display = present_scores(filtered)
            if display.empty:
                st.info(T["filter_empty"])
            selector = "|".join([day,st.session_state["moment"],side,band,str(only_alerts),search])
            table_key = "market_table_" + selector
            render_table(display,key=table_key,low=params.get('q33'),high=params.get('q67'),selection_mode=['single-row','single-cell'],
                         on_select=lambda key=table_key,names=filtered["symbol"].tolist():select_row(key,names))
            download(display,T["list"],"current")
        with st.expander(T["not_scored"]):
            rejected=current[current["status"]!="OK"][["symbol","status"]].copy()
            rejected["status"]=rejected["status"].map(STATUS).fillna(T["no_limit"])
            render_table(rejected.rename(columns=COLUMNS))
        render_experiment(filtered)
        with st.expander(T["guide"]):
            st.write(T["guide_body"])
        display_terms()
    with right:
        with st.container(border=True,key="distribution_card"):
            st.subheader(T["distribution"],help=HELP["s"])
            if filtered["s"].notna().any():
                selected=list(dict.fromkeys([st.session_state.get('detail_symbol','')]+st.session_state.get('compare_symbols',[])))
                plot_chart(distribution(filtered,params,selected),width="stretch",key="score_distribution")
                st.caption('Nền theo q33/q67 đã fit; cột là số mã, chấm bên dưới để xem mã, S và Q. Đường dọc đánh dấu mã đang chọn.')
            else:
                st.info(T["distribution_empty"])
        with st.container(border=True,key="quality_card"):
            render_quality(path,day,quality,cfg)
        journey(1,table_key,tuple(filtered['symbol']))


def merged_detail(grid, scores):
    return grid.merge(scores[["symbol","slot","r","t","d","s","band","delta_s","alert"]],
                      on=["symbol","slot"],how="left")


def detail(daily, grid, params, model_cfg, cfg):
    heading(2,T["chapter_2"],T["intro_2"])
    symbols=sorted(grid["symbol"].unique())
    if not symbols:
        st.info(T["empty"])
        return
    ranked=daily.dropna(subset=["s"]).sort_values("s",ascending=False)
    default=ranked.iloc[0]["symbol"] if not ranked.empty else symbols[0]
    if st.session_state.get("detail_symbol") not in symbols:
        st.session_state["detail_symbol"]=default
    symbol=st.selectbox(T["symbol"],symbols,key="detail_symbol")
    selected_grid=grid[grid["symbol"]==symbol].sort_values("slot")
    selected=daily[daily["symbol"]==symbol]
    if not selected_grid["state"].isin(["CEIL","FLOOR"]).any():
        st.info(T["no_limit"])
    merged=merged_detail(selected_grid,selected)
    with st.container(border=True,key="story_card"):
        plot_chart(chart_series(merged,params.get("q33"),params.get("q67")),width="stretch",key="symbol_story")
        st.caption('Rê cùng một mốc để đọc S, Q và D; nền phân mức theo q33/q67, tam giác đỏ là cảnh báo ΔS. Gap không được nối.')
        st.caption(T["gap"])
        scored=selected.dropna(subset=["s"])
        if not scored.empty:
            row=scored.sort_values("slot").iloc[-1]
            st.write(T["explain"].format(symbol=symbol,side=SIDES[row["side"]],d=row["d"],r=row["r"],
                                        trend=T["growing"] if row["t"]>=0 else T["shrinking"],
                                        change=abs(math.expm1(row["t"]))*100,
                                        window=model_cfg.get("features",cfg["features"])["w_minutes"],
                                        s=row["s"],band=band_text(row["band"],row["side"])))
        else:
            st.info(T["no_score_detail"])
    with st.container(border=True,key="comparison_card"):
        st.subheader(T["comparison_title"])
        if "compare_symbols" not in st.session_state:
            st.session_state["compare_symbols"]=[symbol]
        st.session_state["compare_symbols"]=[s for s in st.session_state["compare_symbols"] if s in symbols][:3]
        compare=st.multiselect(T["compare"],symbols,key="compare_symbols",max_selections=3,help=T["compare_help"])
        if compare:
            compare_grid=grid[grid["symbol"].isin(compare)].sort_values(["symbol","slot"])
            compare_scores=daily[daily["symbol"].isin(compare)]
            plot_chart(comparison_chart(merged_detail(compare_grid,compare_scores),compare),width="stretch",key="symbol_comparison")
    frame=merged[["slot","q","r","t","d","s","delta_s","gap"]].rename(columns=COLUMNS)
    render_table(frame,low=params.get('q33'),high=params.get('q67'))
    download(frame,T["chapter_2"],"detail")
    display_terms()


def validation(path, params, cfg):
    heading(3,T["chapter_3"],T["intro_3"])
    evaluation=params.get("evaluation")
    if not evaluation:
        st.info(T["no_evaluate"])
    else:
        st.caption(f"Kiểm chứng cố định {len(evaluation['train_days'])+len(evaluation['test_days'])} phiên; không thay đổi theo ngày đang xem. "
                   'Train: '+', '.join(evaluation['train_days'])+' · Test: '+', '.join(evaluation['test_days']))
        paired=saved_paired(path,evaluation)
        scopes=["all"]+[scope for scope in evaluation["groups"] if scope!="all"]
        def scope_label(value):
            return {"all":T["scope_all"],"CEIL":T["scope_ceil"],"FLOOR":T["scope_floor"]}.get(value,value)
        scope=st.selectbox(T["select_scope"],scopes,format_func=scope_label,key="validation_scope")
        methods=evaluation["groups"][scope]
        with st.container(border=True,key="validation_card"):
            st.subheader(T["metrics"])
            warning=cluster_warning(methods,cfg['validation']['bootstrap']['min_clusters'])
            if warning:
                st.warning(warning)
            comparison=metric_table(methods)
            render_metrics(comparison,methods,cfg['validation']['bootstrap']['min_clusters'])
            st.markdown('### '+main_conclusion(evaluation,paired))
            download(pd.DataFrame(methods),T["metrics"],"comparison")
            st.subheader('So sánh cặp · paired bootstrap')
            st.caption('Bổ sung, thêm sau khi đã thấy kết quả · toàn bộ tập kiểm tra; không thay đổi theo nhóm đang chọn.')
            st.caption('khoảng chứa 0 nghĩa là chưa phân biệt được')
            if paired:
                render_table(paired_frame(paired))
            else:
                st.info('Chưa có bảng so sánh cặp đã lưu khớp nguồn, mô hình và tập kiểm tra này.')
            if all(row["n_events"]<cfg["validation"]["min_events_per_group"] for row in methods):
                st.info(T["small"])
            plot_chart(auc_chart(methods),width="stretch",key="group_auc")
            st.caption('AUC càng cao, Brier càng thấp càng tốt trên mẫu này. Thanh sai số chỉ vẽ khi CI đã được lưu; không ước lượng thêm CI.')
            st.caption('Chỉ tính khoảng tin cậy cho S; xem bảng so sánh cặp bên trên. Dấu — là chưa có CI, không phải bằng 0.')
        with st.expander(T["by_scope"]):
            grouped=[]
            for name,group in evaluation["groups"].items():
                if name=="all":
                    continue
                row=next(row for row in group if row["name"]=="S")
                grouped.append({T["scope"]:scope_label(name),T["auc"]:row["auc"],T["events"]:row["n_events"],
                                T["note"]:T["small"] if row["note"]=="chua_ket_luan" else T["one_class"] if row["auc"] is None else ""})
            groups=pd.DataFrame(grouped)
            render_table(groups)
            download(groups,T["by_scope"],"groups")
        alerts=evaluation["alert"]
        with st.container(border=True,key="alert_card"):
            st.subheader(T["alerts"])
            if alerts["note"]:
                st.info(T["small"])
            alert_frame=pd.DataFrame([{label:alerts[key] for key,label in ALERT_COLUMNS.items()}])
            render_table(alert_frame)
            download(alert_frame,T["alerts"],"alerts")
        with st.expander(T["sensitivity"],expanded=True):
            variants=pd.DataFrame(evaluation["sensitivity"]).rename(columns=COLUMNS)
            render_table(variants)
            plot_chart(sensitivity_chart(evaluation['sensitivity']),width='stretch',key='sensitivity_chart')
            st.caption('Mỗi điểm là một biến thể đã định trước; so S với raw_Q, không chọn lại trọng số từ kết quả này.')
            download(variants,T["sensitivity"],"sensitivity")
            if evaluation["sensitivity_range"]:
                lo,hi=evaluation["sensitivity_range"]
                st.write(T["sensitivity_range"].format(low=lo,high=hi))
            st.caption(T["stable"] if evaluation["sensitivity_order_stable"] else T["unstable"])
        with st.expander(T["quality"]):
            quality=table(path,"data_quality")
            if not quality.empty:
                shown=quality_frame(quality)
                render_table(shown)
                download(shown,T["quality"],"quality")
            st.caption(T["rest_unavailable"])
    st.subheader(T["limits"])
    st.write(T["limits_body"].format(n_test_days=len(params.get("test_days",[])) or cfg["validation"]["n_test_days"]))


def render(path,cfg):
    apply_pending()
    apply_theme()
    direct=mode_controls(path)
    if direct:
        st.session_state['playing']=False
    if not path.exists():
        hero()
        st.info(T["missing"])
        footer()
        return
    models=table(path,"models")
    official_params={}
    for record in models.to_dict('records'):
        candidate=json.loads(record['params_json'])
        if candidate.get('evaluation'):
            official_params=candidate
            break
    state=live_state(path) if direct else None
    if state and state['trading_date']==now_vietnam().date().isoformat():
        snapshot=json.loads(state['model_json'])
        models=pd.DataFrame([{'config_json':json.dumps(snapshot['config']), 'params_json':json.dumps(snapshot['params'])}])
    params,model_cfg={},{}
    if not models.empty:
        params=json.loads(models.iloc[0]["params_json"])
        model_cfg=json.loads(models.iloc[0]["config_json"])
    source=model_cfg.get("source")
    if source in ("ssi", "ssi_v3"):
        source="real"
    quality_all=table(path,"data_quality")
    if source is None and not quality_all.empty:
        flags=set(quality_all.loc[quality_all["metric"]=="source_mock","value"].dropna())
        source="mock" if flags=={1} else "real" if flags=={0} else None
    mock=source=="mock"
    st.session_state["mock_source"]=mock
    st.session_state["data_source"]=source
    dates=session_dates(path)
    if direct:
        dates=[now_vietnam().date().isoformat()]
        st.session_state['session_day']=dates[0]
    elif dates and st.session_state.get('session_day') not in dates:
        st.session_state['session_day']=dates[-1]
    split={date:kind for kind,key in (('train','train_days'),('test','test_days'))
           for date in (official_params or params).get(key,[])}
    day,hero_summary=hero(dates,mock,source,split)
    if not dates:
        st.info(T["empty"])
        footer()
        return
    if st.session_state.get("playback_day")!=day:
        st.session_state["playing"]=False
        st.session_state["playback_day"]=day
    with st.sidebar:
        st.markdown('<div class="hct-brand">▥ HCT<br><small>ANALYTICS</small></div>',unsafe_allow_html=True)
        st.caption(T["navigation"])
        for index,label in enumerate(TABS):
            st.button(label,key=f"nav_{index}",on_click=jump,args=(label,),width="stretch")
        st.divider()
        st.caption(T["source"] if mock else T["source_real"] if source in ("real","ssi","ssi_v3") else T["unknown_source"])
        st.caption(T["source_note"])
        if not direct:
            with st.container(key='replay_transport'):
                st.selectbox(T['replay_speed'],[1,10,60],index=2,format_func=lambda value:f'{value}x',key='replay_speed')
        display_terms()
    daily=table(path,"scores",where="trading_date=?",params=(day,))
    grid=table(path,"grid_states",where="trading_date=?",params=(day,))
    if direct:
        minute=now_vietnam().strftime('%H:%M')
        if not daily.empty:
            daily=daily[daily['slot']<=minute]
        if not grid.empty:
            grid=grid[grid['slot']<=minute]
    if models.empty:
        st.info(T["no_model"])
        if not grid.empty:
            daily=fallback_scores(grid,cfg["features"]["w_minutes"])
    empty=daily.empty or grid.empty
    quality=quality_all[quality_all["trading_date"]==day]
    st.session_state["timer_active"]=bool(st.session_state.get("playing"))
    tabs=st.tabs(TABS,key="chapter",on_change="rerun")
    with tabs[0]:
        @st.fragment(run_every=replay_interval() if st.session_state.get("playing") and not direct else None,key="market_playback")
        def live_market():
            try:
                if empty:
                    st.info(T['empty'])
                else:
                    market(path,day,daily,quality,models.empty,params,cfg,dates,sorted(grid['slot'].unique()) if direct else None,hero_summary=hero_summary)
            except Exception:
                logging.getLogger(__name__).exception("Market view failure")
                st.error(T["error"])
        live_market()
        footer()
    with tabs[1]:
        if empty:
            st.info(T['empty'])
        else:
            detail(daily,grid,params,model_cfg,cfg)
        journey(2)
        footer()
    with tabs[2]:
        validation(path,official_params or (params if not models.empty else {}),cfg)
        footer()


def main():
    st.set_page_config(page_title=T["title"],page_icon="◈",layout="wide",initial_sidebar_state="expanded")
    try:
        cfg=load_config()
        path=Path(os.environ.get("HCT_DB",ROOT/cfg["paths"]["hct_db"]))
        # Retire the archive override suggested by the previous UI: the
        # dashboard now uses the unified configured DB, not a second archive.
        if path.name=='hct_official.db' and path.parent.name.startswith('official_real_'):
            path=ROOT/cfg['paths']['hct_db']
        render(path,cfg)
    except Exception:
        logging.getLogger(__name__).exception("Dashboard query/render failure")
        st.error(T["error"])
        footer()


if __name__=="__main__":
    main()
