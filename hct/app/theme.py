"""Local CSS only: pastel chapters, readable cards and a dark sidebar."""
import streamlit as st
from .artwork import artwork_uri

CSS = """
<style>
:root {
 --hct-ink:#2e2343; --hct-muted:#746681; --hct-purple:#6c3fd1;
 --hct-lavender:#ede3fb; --hct-peach:#ffe8df; --hct-ivory:#fffdf8; --hct-gold:#e6d2a5;
 --hct-line:#e2d6ee; --hct-radius:22px; --hct-space:1.25rem;
 --hct-shadow:0 6px 24px #4931640e;
}
[data-testid="stAppViewContainer"] {
 background:radial-gradient(ellipse at 90% 0%,#e6d5ff 0%,transparent 44%),
 radial-gradient(ellipse at 0% 40%,#ffe6eb 0%,transparent 52%),linear-gradient(145deg,#f9f5ff,#f0e8fa 65%,#fbf6ff);
 color:var(--hct-ink);
}
[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1800px;padding:2rem 2.25rem 3rem;}
h1,h2,h3 {color:#33204c!important;letter-spacing:-.025em;}
h1 {font-family:'Segoe UI',Arial,sans-serif;font-size:clamp(1.7rem,2.6vw,2.8rem)!important;font-weight:780!important;line-height:1.18!important;}
h2 {font-family:'Segoe UI',Arial,sans-serif;font-size:1.9rem!important;font-weight:720!important;}
h3 {font-size:1.18rem!important;line-height:1.4!important;}
body,p,label,button {font-family:'Segoe UI',Arial,sans-serif;}
[data-testid="stSidebar"] {background:linear-gradient(165deg,#20152f,#38204f 65%,#4b2b63);border-right:1px solid #654276;}
[data-testid="stSidebar"] * {color:#f3eafa;}
[data-testid="stSidebar"] .stButton button {background:#ffffff0a;border:1px solid #b49bc33d;border-radius:15px;text-align:left;justify-content:flex-start;white-space:normal;min-height:60px;}
[data-testid="stSidebar"] .stButton button:hover {background:#9165bd3d;border-color:#d7baff;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#d1badf;}
.hct-brand {font-size:1.55rem;font-weight:750;line-height:1.1;padding:.4rem 0 1.7rem;}
.hct-brand small {font-size:.79rem;font-weight:400;letter-spacing:.16em;color:#cfb7e5;}
.hct-kicker {font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:#9672b6;margin-bottom:.35rem;font-weight:700;}
.st-key-hero_shell {position:relative;padding:1.8rem 1.7rem!important;border-radius:28px;background:radial-gradient(circle at 85% -40%,#ffffffaa 0 24%,transparent 24.5%),radial-gradient(circle at 60% 110%,#f6d2dd80 0 22%,transparent 22.5%),linear-gradient(115deg,#e8dafb,#f3e7f4 65%,#fff0df);border:1px solid #fff;box-shadow:var(--hct-shadow);overflow:hidden;margin-bottom:.65rem;}
.hct-hero {position:relative;padding:0;background:transparent;}
.hct-hero h1 {margin:0;padding:0 0 .4rem;position:relative;z-index:1;}
.hct-hero p {max-width:680px;font-size:1rem;line-height:1.65;color:#665477;margin:0;}
.st-key-hero_controls [data-testid="stAlert"] {background:#fff2e7!important;border:1px solid #e7c6a6!important;border-radius:40px!important;color:#894a31!important;padding:.65rem .75rem!important;box-shadow:0 3px 12px #b38d6320;}
.st-key-hero_controls [data-testid="stAlert"] p {font-size:.75rem;font-weight:750;line-height:1.3;}
.st-key-hero_controls [data-testid="stAlert"] svg {display:none;}
.st-key-hero_controls [data-testid="stSelectbox"] label {font-size:.75rem;margin-bottom:0;}
.st-key-hero_controls [data-baseweb="select"]>div {border-radius:30px!important;background:#fffafae8!important;}
.st-key-hero_controls .stButton button {border-radius:30px;min-height:44px;background:#fff9;white-space:nowrap;}
.hct-chapter {margin:1.2rem 0 .9rem;}
.hct-chapter h2 {margin:0;}
.hct-chapter p {color:#79638a;margin:.35rem 0;}
.st-key-hero_shell {min-height:170px;padding:1.5rem 1.7rem!important;}
.st-key-hero_artwork {position:absolute!important;inset:0;z-index:0;opacity:.5;overflow:hidden;pointer-events:none;}
.st-key-hero_artwork [data-testid="stImage"] {width:100%!important;}
.st-key-hero_artwork img {display:block;width:100%;height:200px;object-fit:cover;object-position:center 28%;}
.st-key-hero_shell>[data-testid="stHorizontalBlock"] {position:relative;z-index:1;}
.hct-hero {background:#fff9;border-radius:16px;padding:.65rem .8rem;}
.hct-hero h1 {font-size:clamp(1.6rem,2.35vw,2.5rem)!important;}
.hct-chapter {margin:.25rem 0 .5rem;}
.hct-chapter h2 {font-family:Georgia,'Times New Roman',serif;font-size:2rem!important;}
.st-key-market_metrics {gap:.5rem;}
.st-key-market_controls {padding:.4rem 0 .2rem;gap:.5rem;}
.st-key-market_controls [data-testid="stHorizontalBlock"] {align-items:center;}
.st-key-play button,.st-key-stop button {padding:.35rem;min-height:36px;}
.st-key-play button p,.st-key-stop button p {font-size:.8rem;white-space:nowrap;}
[class*="st-key-metric_"] {padding:.7rem .7rem .5rem!important;}
[class*="st-key-metric_"] [data-testid="stMetricLabel"] p {font-size:.82rem!important;}
[class*="st-key-metric_"] [data-testid="stMetricValue"] {font-size:2rem!important;}
[class*="st-key-metric_"] [data-testid="stCaptionContainer"] p {font-size:.68rem!important;}
.st-key-distribution_card,.st-key-quality_card {margin-bottom:.75rem;}
.st-key-journey_1 {margin-top:.25rem!important;padding:1rem!important;}
.st-key-journey_1>[data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
.st-key-journey_1>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {width:100%!important;flex:1 1 100%!important;}
.st-key-market_card {padding:.2rem;}
.st-key-market_card [data-testid="stVerticalBlock"] {gap:.6rem;}
[data-testid="stAppViewContainer"]>.main,[data-testid="stMain"] {position:relative;isolation:isolate;}
[data-testid="stMainBlockContainer"] {position:relative;z-index:1;}
@media(min-width:1800px) {.block-container{max-width:none;padding-left:2.6rem;padding-right:2.6rem;}}
@media(max-width:800px) {.st-key-hero_artwork img{height:100%;min-height:220px;}.st-key-market_controls>[data-testid="stHorizontalBlock"]{flex-wrap:wrap;}.st-key-market_controls>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:100%;}}
.st-key-market_card,.st-key-distribution_card,.st-key-quality_card,.st-key-story_card,
.st-key-comparison_card,.st-key-validation_card,.st-key-alert_card {
 background:var(--hct-ivory);border:1px solid var(--hct-line)!important;border-radius:var(--hct-radius)!important;box-shadow:var(--hct-shadow);padding:.35rem;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(>div>div[data-testid="stVerticalBlock"]) {border-radius:22px;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:var(--hct-radius)!important;}
[data-testid="stMetric"] {background:linear-gradient(145deg,#fcfaff,#eadbff);border:1px solid #d8c1f5;border-radius:19px;padding:1rem 1.1rem;min-height:122px;box-shadow:0 5px 15px #7549a015;}
[data-testid="stMetricValue"] {color:#623aa0;font-size:2rem;font-weight:750;}
[data-testid="stMetricLabel"] {color:#544062;}
.st-key-metric_0,.st-key-metric_1,.st-key-metric_2,.st-key-metric_3 {border-radius:19px;padding:.95rem 1.1rem .7rem;border:1px solid #d9c6f0;background:linear-gradient(135deg,#f7efff,#eadcfb);box-shadow:var(--hct-shadow);gap:.2rem;}
.st-key-metric_1 {background:linear-gradient(135deg,#fff5ee,#ffe2d7);border-color:#eed0bf;}
.st-key-metric_2 {background:linear-gradient(135deg,#f3f0ff,#e5dff7);border-color:#d6cdef;}
.st-key-metric_3 {background:linear-gradient(135deg,#fff3f6,#f9dfea);border-color:#edc7d6;}
.st-key-metric_0 [data-testid="stMetric"],.st-key-metric_1 [data-testid="stMetric"],.st-key-metric_2 [data-testid="stMetric"],.st-key-metric_3 [data-testid="stMetric"] {background:transparent!important;border:0!important;padding:0!important;box-shadow:none;min-height:82px;}
.st-key-metric_0 [data-testid="stMetricLabel"]:before {content:'↗';}
.st-key-metric_1 [data-testid="stMetricLabel"]:before {content:'↘';}
.st-key-metric_2 [data-testid="stMetricLabel"]:before {content:'▱';}
.st-key-metric_3 [data-testid="stMetricLabel"]:before {content:'⚠';}
[class*="st-key-metric_"] [data-testid="stMetricLabel"]:before {font-size:1.3rem;color:var(--hct-purple);margin-right:.4rem;}
[class*="st-key-metric_"] [data-testid="stCaptionContainer"] p {font-size:.73rem;color:var(--hct-muted);margin:0;}
[data-testid="stMetricValue"] {font-size:2.5rem!important;line-height:1.2;}
[data-testid="stHorizontalBlock"]>div:nth-child(2) [data-testid="stMetric"] {background:linear-gradient(145deg,#fff9f4,#ffe4d4);border-color:#f6cfba;}
[data-testid="stHorizontalBlock"]>div:nth-child(2) [data-testid="stMetricValue"] {color:#ac5939;}
[data-testid="stHorizontalBlock"]>div:nth-child(4) [data-testid="stMetric"] {background:linear-gradient(145deg,#fff8fd,#ffe3ed);border-color:#f3c6d9;}
.stButton button,.stDownloadButton button {border-radius:14px;border:1px solid #d5bbee;background:#fff8;color:#60328f;box-shadow:0 2px 8px #8252aa0b;}
.stButton button:hover,.stDownloadButton button:hover {border-color:#b38bdb;background:#f1e3ff;}
button[kind="primary"] {background:#8955bd!important;color:white!important;border-color:#8955bd!important;}
[data-baseweb="tab-list"],[role="tablist"] {gap:16px!important;background:transparent!important;padding:8px 0 14px!important;}
[data-baseweb="tab"],[role="tab"] {flex:1;min-height:76px!important;height:auto!important;white-space:normal!important;background:#fffdf9!important;border:1px solid var(--hct-line)!important;border-radius:40px!important;padding:14px 22px!important;color:#56416e!important;box-shadow:var(--hct-shadow);font-weight:650;}
[role="tab"] p {font-size:1rem!important;font-weight:650;line-height:1.5;}
[role="tab"]:nth-child(1):before {content:'▥';}
[role="tab"]:nth-child(2):before {content:'⌁';}
[role="tab"]:nth-child(3):before {content:'▱';}
[role="tab"]:before {font-size:1.8rem;margin-right:12px;color:#9b73c7;}
[data-baseweb="tab"][aria-selected="true"],[role="tab"][aria-selected="true"] {background:linear-gradient(110deg,#57309c,#8551c5)!important;color:#fff!important;border-color:#a280c5!important;box-shadow:0 5px 22px #7547a42b;}
[role="tab"][aria-selected="true"] p,[role="tab"][aria-selected="true"]:before {color:#fff!important;}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"] {display:none;}
[data-baseweb="select"]>div,[data-baseweb="input"] {border-radius:13px!important;border-color:#dbc8ee!important;background:#fffc!important;}
[data-testid="stDataFrame"] {border-radius:15px;overflow:hidden;border:1px solid #ecdef8;}
[data-testid="stExpander"] {border-radius:16px!important;background:#ffffff80;}
[data-testid="stAlert"] {border-radius:15px;}
.hct-dot {display:inline-block;width:9px;height:9px;min-width:9px;border-radius:50%;margin-right:10px;}
.hct-dot.accepted {background:#52976b;box-shadow:0 0 0 4px #52976b13;}
.hct-dot.rejected {background:#c55c65;box-shadow:0 0 0 4px #c55c6513;}
.hct-dot.neutral {background:#a594b4;}
.hct-quality-row {display:inline-flex;align-items:center;font-size:.92rem;line-height:1.8;}
.st-key-journey_1,.st-key-journey_2 {background:linear-gradient(105deg,#f0e6fb,#fff0e2);border:1px solid var(--hct-gold);border-radius:var(--hct-radius);padding:1.2rem 1.5rem;margin-top:1rem;box-shadow:var(--hct-shadow);}
.st-key-journey_1 .stButton button,.st-key-journey_2 .stButton button {border-radius:32px;min-height:46px;}
[data-testid="stSlider"] [role="slider"] {background:var(--hct-purple)!important;border-color:#fff!important;box-shadow:0 0 0 3px #6c3fd126;}
[data-testid="stSidebar"] {width:250px!important;min-width:250px!important;}
[data-testid="stSidebar"] .stButton button {font-size:.95rem;line-height:1.55;padding:.8rem 1rem;}
.st-key-quality_card [data-testid="stHorizontalBlock"] {border-bottom:1px solid #eee6f3;padding:.2rem 0;}
.hct-footer {border-top:1px solid #ddcceb;padding-top:1.1rem;margin-top:1.7rem;font-size:.79rem;color:#776087;line-height:1.6;}
@media(max-width:1100px) {.st-key-hero_shell>[data-testid="stHorizontalBlock"]{flex-wrap:wrap}.st-key-hero_shell>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:100%;flex:1 1 100%}.block-container{padding:1.5rem}}
@media(max-width:800px) {h1{font-size:1.8rem!important}.block-container{padding:1rem}.st-key-hero_shell{padding:1.2rem!important}[role="tab"]{padding:8px!important;min-height:75px;font-size:.8rem}[role="tab"]:before{display:none}[role="tab"] p{font-size:.8rem!important}}
</style>
"""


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
