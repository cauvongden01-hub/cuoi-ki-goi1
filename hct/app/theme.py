"""Local CSS only: pastel chapters, readable cards and a dark sidebar."""
import streamlit as st

CSS = """
<style>
:root { --hct-ink:#291b42; --hct-muted:#756683; --hct-purple:#8656cf; }
[data-testid="stAppViewContainer"] {
 background:radial-gradient(ellipse at 90% 0%,#e6d5ff 0%,transparent 44%),
 radial-gradient(ellipse at 0% 40%,#ffe6eb 0%,transparent 52%),linear-gradient(145deg,#f9f5ff,#f0e8fa 65%,#fbf6ff);
 color:var(--hct-ink);
}
[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1560px;padding-top:2.2rem;padding-bottom:3rem;}
h1,h2,h3 {color:#33204c!important;letter-spacing:-.025em;}
h1 {font-family:Georgia,'Times New Roman',serif;font-size:2.55rem!important;}
h2 {font-family:Georgia,'Times New Roman',serif;font-size:1.95rem!important;}
body,p,label,button {font-family:'Segoe UI',Arial,sans-serif;}
[data-testid="stSidebar"] {background:linear-gradient(165deg,#20152f,#38204f 65%,#4b2b63);border-right:1px solid #654276;}
[data-testid="stSidebar"] * {color:#f3eafa;}
[data-testid="stSidebar"] .stButton button {background:#ffffff0a;border:1px solid #b49bc33d;border-radius:15px;text-align:left;justify-content:flex-start;white-space:normal;min-height:60px;}
[data-testid="stSidebar"] .stButton button:hover {background:#9165bd3d;border-color:#d7baff;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#d1badf;}
.hct-brand {font-size:1.55rem;font-weight:750;line-height:1.1;padding:.4rem 0 1.7rem;}
.hct-brand small {font-size:.79rem;font-weight:400;letter-spacing:.16em;color:#cfb7e5;}
.hct-kicker {font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:#9672b6;margin-bottom:.35rem;font-weight:700;}
.hct-hero {position:relative;padding:1.7rem 2rem;border-radius:26px;background:linear-gradient(110deg,#fff8 0%,#efe1ffbf 75%,#fbe6e9c9);border:1px solid #fff;box-shadow:0 10px 40px #6b408c12;margin-bottom:1.15rem;overflow:hidden;}
.hct-hero:after {content:'✦';position:absolute;right:1.7rem;top:-1.5rem;font-size:9rem;color:#d6b5f060;pointer-events:none;}
.hct-hero h1 {margin:0;padding:0 0 .4rem;position:relative;z-index:1;}
.hct-hero p {max-width:750px;font-size:.96rem;color:#756080;margin:0;}
.hct-chapter {margin:1.2rem 0 .9rem;}
.hct-chapter h2 {margin:0;}
.hct-chapter p {color:#79638a;margin:.35rem 0;}
.st-key-market_card,.st-key-distribution_card,.st-key-quality_card,.st-key-story_card,
.st-key-comparison_card,.st-key-validation_card,.st-key-alert_card {
 background:#ffffffb0;border-radius:22px!important;box-shadow:0 6px 24px #68458112;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(>div>div[data-testid="stVerticalBlock"]) {border-radius:22px;}
[data-testid="stVerticalBlockBorderWrapper"] {background:#ffffffb0;border:1px solid #fdf9ff!important;border-radius:22px!important;box-shadow:0 6px 24px #6845810c;}
[data-testid="stMetric"] {background:linear-gradient(145deg,#fcfaff,#eadbff);border:1px solid #d8c1f5;border-radius:19px;padding:1rem 1.1rem;min-height:122px;box-shadow:0 5px 15px #7549a015;}
[data-testid="stMetricValue"] {color:#623aa0;font-size:2rem;font-weight:750;}
[data-testid="stMetricLabel"] {color:#544062;}
[data-testid="stHorizontalBlock"]>div:nth-child(2) [data-testid="stMetric"] {background:linear-gradient(145deg,#fff9f4,#ffe4d4);border-color:#f6cfba;}
[data-testid="stHorizontalBlock"]>div:nth-child(2) [data-testid="stMetricValue"] {color:#ac5939;}
[data-testid="stHorizontalBlock"]>div:nth-child(4) [data-testid="stMetric"] {background:linear-gradient(145deg,#fff8fd,#ffe3ed);border-color:#f3c6d9;}
.stButton button,.stDownloadButton button {border-radius:14px;border:1px solid #d5bbee;background:#fff8;color:#60328f;box-shadow:0 2px 8px #8252aa0b;}
.stButton button:hover,.stDownloadButton button:hover {border-color:#b38bdb;background:#f1e3ff;}
button[kind="primary"] {background:#8955bd!important;color:white!important;border-color:#8955bd!important;}
[data-baseweb="tab-list"] {gap:12px;background:transparent;padding:6px 0 10px;}
[data-baseweb="tab"] {flex:1;min-height:68px;white-space:normal;background:#fff9;border:1px solid #fff;border-radius:19px;padding:14px 18px;color:#66447c;box-shadow:0 4px 15px #68448810;font-weight:650;}
[data-baseweb="tab"][aria-selected="true"] {background:linear-gradient(115deg,#78449f,#a96bcb);color:#fff;box-shadow:0 5px 22px #7547a42b;}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"] {display:none;}
[data-baseweb="select"]>div,[data-baseweb="input"] {border-radius:13px!important;border-color:#dbc8ee!important;background:#fffc!important;}
[data-testid="stDataFrame"] {border-radius:15px;overflow:hidden;border:1px solid #ecdef8;}
[data-testid="stExpander"] {border-radius:16px!important;background:#ffffff80;}
[data-testid="stAlert"] {border-radius:15px;}
.hct-footer {border-top:1px solid #ddcceb;padding-top:1.1rem;margin-top:1.7rem;font-size:.79rem;color:#776087;line-height:1.6;}
@media(max-width:800px) {h1{font-size:1.8rem!important}.block-container{padding:1rem}.hct-hero{padding:1.2rem}[data-baseweb="tab"]{padding:8px;min-height:75px;font-size:.8rem}}
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)
