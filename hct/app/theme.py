"""Local CSS only: pastel chapters, readable cards and a dark sidebar."""
import streamlit as st
import base64
from pathlib import Path
from .artwork import artwork_uri

from .design_system import CSS


@st.cache_data(show_spinner=False)
def local_fonts(signature):
    rules=[]
    for filename,weight,mtime,size in signature:
        encoded=base64.b64encode(Path(filename).read_bytes()).decode('ascii')
        rules.append("@font-face{font-family:'Be Vietnam Pro';font-style:normal;font-weight:"+str(weight)+
                     ";font-display:swap;src:url(data:font/ttf;base64,"+encoded+") format('truetype');}")
    return '<style>'+''.join(rules)+'</style>'


def apply_theme():
    st.markdown('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&amp;display=swap">',unsafe_allow_html=True)
    st.markdown(CSS, unsafe_allow_html=True)
    fonts=Path(__file__).parent/'assets/fonts'
    signature=tuple((str(path),weight,path.stat().st_mtime_ns,path.stat().st_size)
                    for name,weight in (('Regular',400),('SemiBold',600),('Bold',700))
                    if (path:=fonts/f'BeVietnamPro-{name}.ttf').is_file())
    if signature:
        st.markdown(local_fonts(signature),unsafe_allow_html=True)
    header=artwork_uri('chapter_1')
    if header:
        st.markdown('<style>.st-key-hero_shell:before{background-image:url('+header+');}</style>',unsafe_allow_html=True)
    background = artwork_uri("background")
    if background:
        st.markdown('<style>[data-testid="stAppViewContainer"]{background:#fbf7fc;}'
                    '[data-testid="stMain"]:before{content:"";position:fixed;inset:0;z-index:-1;'
                    f'background-image:url({background});background-size:cover;background-position:center;'
                    'opacity:.2;pointer-events:none;}</style>', unsafe_allow_html=True)
    from .strings_vi import TABS
    chapter = st.session_state.get("chapter", TABS[0])
    index = TABS.index(chapter) if chapter in TABS else 0
    st.markdown(f'<style>.st-key-nav_{index} button {{background:linear-gradient(110deg,#674295,#8c5ab6)!important;'
                'border-color:#d5badf!important;box-shadow:0 3px 18px #b69bd62b;}</style>', unsafe_allow_html=True)
