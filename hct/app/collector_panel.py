"""Optional, explicit collector controls; Streamlit never opens dotenv."""
import streamlit as st
from .collector_control import Controller,MISSING,OUTSIDE,WEEKEND,EXTERNAL,FAILURE
from .help_texts import HELP
from .strings_vi import TEXT

MISSING_HELP='Chế độ Trực tiếp cần khóa API riêng (xem README, mục Chế độ Trực tiếp). Chế độ Phát lại vẫn dùng bình thường.'

def reason_text(status):
    reason=status.get('reason')
    known={MISSING:MISSING_HELP,
           OUTSIDE:'Ngoài giờ giao dịch (09:00–15:00, UTC+7)',
           WEEKEND:WEEKEND,
           EXTERNAL:'Đã có bộ thu khác hoặc bộ chấm điểm chạy ngoài giao diện; giao diện sẽ không dừng chúng.'}
    if reason: return known.get(reason,'Chưa kiểm tra được bộ thu trên máy này')
    if status.get('message'):
        return FAILURE if status.get('state')=='Lỗi' else 'Đang dừng thu thập…'
    return ''


def empty_live_message(status=None):
    status=status or st.session_state.get('collector_ui_status',{})
    hint=('Bấm Bật ở thanh phía trên để bắt đầu thu dữ liệu' if status.get('can_start') and not status.get('can_stop')
          else 'Chọn Phát lại để xem các phiên đã lưu.')
    return TEXT['live_empty']+' '+hint


def render_collector(controller=None,status=None,columns=None):
    controller=controller or Controller()
    status=status or controller.status()
    badge,start,stop,reason=columns or st.columns([2,.6,.6,3],vertical_alignment='center')
    state=status.get('state')
    label,kind={'Đang chạy':('● Đang chạy','running'),'Đã dừng':('○ Đã dừng','stopped')}.get(state,('⚠ Lỗi','error'))
    badge.markdown('<div class="hct-collector-badge '+kind+'" role="status">Thu thập: '+label+'</div>',unsafe_allow_html=True)
    stop_enabled=bool(status.get('can_stop'))
    started=start.button('Bật',key='collector_start',disabled=not status.get('can_start') or stop_enabled,
                         on_click=controller.start,help=HELP['collector_start'],width='stretch')
    stopped=stop.button('Tắt',key='collector_stop',disabled=not stop_enabled,
                        on_click=controller.stop,help=HELP['collector_stop'],width='stretch')
    message=reason_text(status)
    if message and reason is not None: reason.caption(message)
    st.session_state['collector_ui_status']=status
    return status,bool(started or stopped)
