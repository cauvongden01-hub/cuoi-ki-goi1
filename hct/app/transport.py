"""Shared replay controls and in-memory live pause; no persistence or scoring."""
from copy import deepcopy
import time
import html
import streamlit as st
from .strings_vi import TABS, TEXT as T
from .help_texts import HELP
from .interaction import playback_start, playback_stop, playback_step, replay_interval


def replay_slots(cfg):
    # End-of-session cursor only: never add an observation or calculate a score.
    return sorted(set([*cfg['model']['observation_slots'],cfg['label']['state_at'][:5]]))


def score_slot(frame,cursor):
    slots=sorted(s for s in frame['slot'].unique() if s<=cursor) if not frame.empty else []
    return slots[-1] if slots else None


def toggle_play(slots):
    if st.session_state.get('playing'): playback_stop()
    else: playback_start(slots)


def step_cursor(slots,direction):
    playback_stop()
    current=st.session_state.get('moment',slots[0])
    index=slots.index(current) if current in slots else 0
    st.session_state['moment']=slots[max(0,min(len(slots)-1,index+direction))]


def speed_changed():
    if st.session_state.get('playing'):
        st.session_state['next_tick']=time.monotonic()+replay_interval()


def toggle_live_pause():
    paused=not st.session_state.get('live_paused',False)
    st.session_state['live_paused']=paused
    if paused:
        st.session_state['_frozen_live_view']=deepcopy(st.session_state.get('_last_live_view',{}))
    else:
        st.session_state.pop('_frozen_live_view',None)
        st.session_state['live_refresh_at']=time.monotonic()


def mode_changed():
    playback_stop()
    st.session_state['live_paused']=False
    st.session_state.pop('_frozen_live_view',None)


def mark_cursor(fig,day,moment):
    stamp=f'{day} {moment}'
    fig.add_shape(type='line',x0=stamp,x1=stamp,xref='x',y0=0,y1=1,yref='paper',line={'color':'#7352a3','dash':'dot','width':1.5})
    fig.add_annotation(x=stamp,xref='x',y=1,yref='paper',text='Đang xem '+moment,showarrow=False,
                       xanchor='right' if moment>='14:00' else 'left',yanchor='bottom',font={'size':12,'color':'#7352a3'})
    return fig


def live_controls(health,fixed):
    @st.fragment(run_every=30,key='live_toolbar')
    def toolbar():
        from . import collector_panel
        controller=collector_panel.Controller()
        status=controller.status()
        message=collector_panel.reason_text(status)
        widths=[2.7,1.8,1.8,.55,.55,2.5] if message else [3.2,2.1,2.3,.65,.65]
        with st.container(key='transport_live_row'):
            cols=st.columns(widths,gap='small',vertical_alignment='center')
            paused=st.session_state.get('live_paused',False)
            stamp=(health or {}).get('updated','—')
            state='Đã tạm dừng' if paused else '● Trực tiếp'
            cols[0].markdown('<div class="hct-transport-live" role="status">'+state+', cập nhật lúc '+html.escape(stamp)+'</div>',unsafe_allow_html=True)
            changed=cols[1].button('Tiếp tục' if paused else 'Tạm dừng cập nhật',key='live_pause',on_click=toggle_live_pause,
                                  help=HELP['live_pause'],disabled=fixed,width='stretch')
            _,acted=collector_panel.render_collector(controller,status,(*cols[2:5],cols[5] if message else None))
        if changed or acted: st.rerun()
        now=time.monotonic()
        previous=st.session_state.setdefault('live_refresh_at',now)
        if not paused and now-previous>=30:
            st.session_state['live_refresh_at']=now
            st.rerun()
    toolbar()


def render_transport(cfg,direct,available=(),health=None,scored=(),has_data=True):
    fixed=st.session_state.get('chapter')==TABS[2]
    slots=list(available) if direct and available else replay_slots(cfg)
    day=st.session_state.get('session_day')
    if st.session_state.get('moment_day')!=day:
        st.session_state['playing']=False
        observed=set(scored).intersection(cfg['model']['observation_slots'])
        st.session_state['moment']=max(observed) if observed else slots[-1]
        st.session_state['moment_day']=day
    if direct: st.session_state['moment']=slots[-1]
    if st.session_state.get('moment') not in slots: st.session_state['moment']=slots[-1]
    if fixed: playback_stop()

    with st.container(key='transport_bar'):
        with st.container(key='transport_clock'):
            @st.fragment(run_every=.5 if st.session_state.get('playing') and not direct and not fixed else None,key='replay_clock')
            def clock():
                before=st.session_state.get('moment')
                playback_step(slots)
                if st.session_state.get('moment')!=before: st.rerun()
            clock()
        if direct:
            if 'replay_speed' in st.session_state:
                st.session_state['replay_speed']=st.session_state['replay_speed']
            live_controls(health,fixed)
        else:
            play,back,next_,slider,speed,status=st.columns([1.7,.5,.5,5.2,1,1.2],gap='small',vertical_alignment='center')
            playing=st.session_state.get('playing',False)
            end=st.session_state['moment']==slots[-1]
            label='⏸ Dừng' if playing else '▶ Phát lại từ đầu' if end else '▶ Phát'
            play.button(label,key='play',on_click=toggle_play,args=(slots,),disabled=fixed or not has_data,
                        help=HELP['transport_play'],shortcut='Ctrl+Space',width='stretch')
            back.button('⏮',key='replay_back',on_click=step_cursor,args=(slots,-1),disabled=fixed or not has_data or st.session_state['moment']==slots[0],help=HELP['transport_back'],width='stretch')
            next_.button('⏭',key='replay_next',on_click=step_cursor,args=(slots,1),disabled=fixed or not has_data or end,help=HELP['transport_next'],width='stretch')
            slider.select_slider(T['time'],options=slots,key='moment',on_change=playback_stop,disabled=fixed or not has_data,
                                 help=HELP['moment'],label_visibility='collapsed')
            speed.selectbox(T['replay_speed'],[1,10,60],index=2,format_func=lambda v:f'{v}x',key='replay_speed',on_change=speed_changed,
                            disabled=fixed or not has_data,help=HELP['speed'],label_visibility='collapsed')
            status.markdown('<div class="hct-transport-state" role="status">'+('Đang phát' if playing else 'Đã dừng')+'</div>',unsafe_allow_html=True)
        if fixed:
            st.markdown('<div class="hct-transport-fixed">Kiểm chứng dùng cả 5 phiên, không phụ thuộc mốc giờ</div>',unsafe_allow_html=True)
