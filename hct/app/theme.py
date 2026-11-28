"""Editorial financial design with a locally served Vietnamese Merriweather."""
import streamlit as st
from pathlib import Path
from .artwork import artwork_uri

from .design_system import CSS


@st.cache_data(show_spinner=False)
def local_fonts(signature):
    from .background import _publish,STATIC_DIR
    rules=[]
    for filename,weight,mtime,size in signature:
        url=_publish(filename,mtime,size,str(STATIC_DIR))
        rules.append("@font-face{font-family:'Be Vietnam Pro';font-style:normal;font-weight:"+str(weight)+
                     ";font-display:swap;src:url("+url+") format('truetype');}")
    return '<style>'+''.join(rules)+'</style>'


def apply_theme():
    st.html(CSS)
    fonts=Path(__file__).parent/'assets/fonts'
    signature=tuple((str(font),weight,font.stat().st_mtime_ns,font.stat().st_size)
        for name,weight in (('Regular',400),('SemiBold',600),('Bold',700))
        if (font:=fonts/f'BeVietnamPro-{name}.ttf').is_file())
    if signature:
        st.html(local_fonts(signature))
    hero = artwork_uri('chapter_1')
    if hero:
        st.html('<style>.st-key-hero_shell:before{background-image:url('+hero+');}</style>')
    from .strings_vi import TABS
    chapter = st.session_state.get("chapter", TABS[0])
    index = TABS.index(chapter) if chapter in TABS else 0
    hidden=''.join('.st-key-chapter_'+str(i)+'{display:none!important;}' for i in range(3) if i!=index)
    st.html('<style>'+hidden+'</style>')
    st.html(f'<style>.st-key-nav_{index} button {{background:#574172!important;color:#fff!important;'
                'border-color:#8d73b1!important;box-shadow:inset 3px 0 #d7bd8b;}</style>')
