"""Optional, explicit collector controls; Streamlit never opens dotenv."""
import streamlit as st
from .collector_control import Controller


def render_collector(controller=None):
    controller=controller or Controller()
    status=controller.status()
    st.markdown('**Thu thập dữ liệu**')
    st.caption('Collector · '+status['state'])
    start,stop=st.columns(2)
    start.button('Bật thu thập',key='collector_start',disabled=not status['can_start'],
                 on_click=controller.start,help=status['reason'] or 'Thu dữ liệu thị trường bằng tiến trình riêng.')
    stop.button('Tắt thu thập',key='collector_stop',disabled=not status['can_stop'],
                on_click=controller.stop,help=status['reason'] or 'Ghi nốt tin đang chờ rồi dừng collector của giao diện.')
    if status['reason']: st.caption(status['reason'])
    if status['message']: st.caption(status['message'])
