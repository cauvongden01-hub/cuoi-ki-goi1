"""Local CSS only: pastel chapters, readable cards and a dark sidebar."""
import streamlit as st
from .artwork import artwork_uri

from .design_system import CSS


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)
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
