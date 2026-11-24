"""One presentation system for all three chapters, without competing overrides."""
CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=Noto+Serif:wght@500;600&display=swap');
:root {
 --hct-ink:#2e2144;--hct-muted:#756580;--hct-purple:#6c3fd1;--hct-lavender:#eee4fa;
 --hct-peach:#ffe7dd;--hct-ivory:#fffdf9;--hct-gold:#dcc297;--hct-line:#e1d3ec;
 --hct-radius:22px;--hct-shadow:0 5px 18px #5b387817;--hct-gap:16px;
}
[data-testid="stAppViewContainer"] {background:linear-gradient(140deg,#f8f2fc,#f5eaf4 65%,#faf5ed);color:var(--hct-ink);}
[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1800px;padding:1.3rem 1.75rem 2rem;}
html,body,p,label,button,input,textarea,h1,h2,h3,[data-testid="stMetricValue"] {font-family:'Be Vietnam Pro',Inter,'Segoe UI',Arial,sans-serif!important;font-synthesis:none;}
h1,h2,h3 {color:var(--hct-ink)!important;letter-spacing:-.025em;}
h1 {font-size:clamp(1.7rem,2.25vw,2.5rem)!important;line-height:1.2!important;font-weight:760!important;}
h2 {font-size:clamp(1.6rem,2.1vw,2.15rem)!important;line-height:1.3!important;}
h3 {font-size:1.1rem!important;line-height:1.3!important;padding:0 0 .55rem!important;}
[data-testid="stSidebar"] {background:linear-gradient(160deg,#231633,#3e2858 75%,#57406b);border-right:1px solid #6d5181;}
[data-testid="stSidebar"] * {color:#f6efff;}
[data-testid="stSidebar"] .stButton button {text-align:left;justify-content:flex-start;white-space:normal;min-height:64px;padding:.8rem 1rem;border:1px solid #a987c744;background:#ffffff08;border-radius:17px;}
[data-testid="stSidebar"] .stButton button:hover {background:#9165bd3d;border-color:#d7baff;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#d1badf;}
.st-key-replay_transport [data-baseweb="select"]>div {background:#403050!important;color:#fff!important;}
.hct-brand {font-size:1.65rem;font-weight:750;line-height:1.15;padding:.2rem 0 1.5rem;}
.hct-brand small {font-size:.8rem;letter-spacing:.17em;color:#d7c2e8;}
.hct-kicker {font-size:.74rem;letter-spacing:.1em;font-weight:750;color:#8962a5;margin:0 0 .4rem;}
.st-key-hero_shell {position:relative;isolation:isolate;overflow:hidden;border:1px solid #fff;border-radius:24px;height:320px;min-height:280px;padding:24px!important;background:linear-gradient(110deg,#e4d2f6,#f4e3ed 70%,#fff1d9);box-shadow:var(--hct-shadow);}
.st-key-hero_shell:before {content:'';position:absolute;inset:0;z-index:-2;background-size:cover;background-position:center 22%;transform:scaleX(-1);pointer-events:none;}
.st-key-hero_shell:after {content:'';position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,#fff9f6ed 0%,#f9eff9d9 34%,#f5e9f14a 66%,#f5e9f100 100%);pointer-events:none;}
.hct-hero {position:relative;width:min(630px,60%);background:transparent;padding:0;}
.hct-hero h1 {font-size:clamp(2.1rem,2.8vw,3rem)!important;line-height:1.12!important;font-weight:750!important;padding:0 0 8px;margin:0;max-width:600px;text-wrap:balance;}
.hct-hero p {margin:0;color:#59456b;font-size:.88rem;line-height:1.5;max-width:480px;}
.hct-hero-stats {display:flex;gap:10px;margin-top:16px;width:min(460px,100%);}
.hct-hero-stat {flex:1;min-width:0;display:flex;flex-direction:column;padding:7px 12px;background:#fffc;border:1px solid #fff;border-radius:15px;backdrop-filter:blur(12px);box-shadow:0 3px 12px #5b38780b;}
.hct-hero-stat span {font-size:.7rem;color:#69547c;white-space:nowrap;}
.hct-hero-stat strong {font-size:1.8rem;line-height:1.2;color:#674295;}
.hct-hero-stat:nth-child(2) strong {color:#ad6543;}
.hct-hero-stat:nth-child(3) strong {color:#ab426c;}
.hct-hero small {display:block;font-size:.66rem;color:#756580;margin-top:5px;}
.st-key-hero_controls {position:absolute!important;right:24px;bottom:24px;width:550px!important;max-width:calc(100% - 48px);z-index:2;}
.st-key-hero_controls [data-testid="stHorizontalBlock"] {align-items:center!important;gap:12px!important;}
.st-key-hero_controls label {font-size:.75rem;}
.st-key-hero_controls [data-baseweb="select"]>div,.st-key-hero_controls .stButton button {border-radius:999px!important;background:#fffaf9f2!important;}
.hct-source-pill {height:48px;box-sizing:border-box;width:100%;padding:0 9px;display:flex;align-items:center;justify-content:center;gap:7px;background:#fff2e7;color:#80513b;border:1px solid #e7c6a6;border-radius:999px;font-size:.74rem;font-weight:700;white-space:nowrap;}
.st-key-hero_controls .stMarkdown div {margin-top:0!important;margin-bottom:0!important;}
.hct-source-pill .hct-source-dot {display:block;flex-shrink:0;width:7px;height:7px;border-radius:50%;background:#39926a;box-shadow:0 0 0 3px #39926a14;}
.hct-source-label {min-width:0;overflow:hidden;text-overflow:ellipsis;background:transparent;}
.hct-source-pill.mock .hct-source-dot {background:#bc8a28;box-shadow:0 0 0 3px #bc8a2814;}
.hct-source-pill.unknown .hct-source-dot {background:#9a8aa8;box-shadow:none;}
[role="tablist"] {gap:var(--hct-gap)!important;padding:10px 0 14px!important;background:transparent!important;}
[role="tab"] {flex:1;min-height:64px!important;height:auto!important;white-space:normal!important;padding:10px 18px!important;border:1px solid #ddcde9!important;border-radius:36px!important;background:#fffaf7f5!important;color:#624873!important;box-shadow:var(--hct-shadow);}
[role="tab"] p {font-size:.95rem!important;font-weight:650;line-height:1.45;}
[role="tab"]:before {font-size:1.6rem;margin-right:10px;color:#a27abd;}
[role="tab"]:nth-child(1):before {content:'▥';}
[role="tab"]:nth-child(2):before {content:'⌁';}
[role="tab"]:nth-child(3):before {content:'▱';}
[role="tab"][aria-selected="true"] {background:linear-gradient(115deg,#58317f,#9863bb)!important;border-color:#d3abc9!important;box-shadow:0 3px 14px #85549c33;}
[role="tab"][aria-selected="true"] p,[role="tab"][aria-selected="true"]:before {color:#fff!important;}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"] {display:none;}
.st-key-market_layout>[data-testid="stHorizontalBlock"] {align-items:flex-start;gap:20px;}
.st-key-market_layout>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {min-width:0;}
.hct-chapter {margin:0 0 .5rem;}
.hct-chapter .hct-kicker {display:inline-block;background:linear-gradient(100deg,#fff2d7,#f7ddcf);border:1px solid #ead1b1;border-radius:20px;padding:.25rem .7rem;color:#80513e;letter-spacing:.04em;}
.hct-chapter h2 {margin:0;padding:.15rem 0 .4rem!important;}
.hct-chapter p {color:var(--hct-muted);margin:.2rem 0;font-size:.95rem;}
.st-key-market_metrics {gap:.5rem;}
.st-key-metric_0,.st-key-metric_1,.st-key-metric_2,.st-key-metric_3 {border-radius:18px;min-height:112px;padding:.75rem!important;border:1px solid #d8c2ef;background:linear-gradient(140deg,#fbf5ff,#eadbfb);box-shadow:var(--hct-shadow);gap:0!important;}
.st-key-metric_1 {background:linear-gradient(140deg,#fff5ef,#ffe0d7);border-color:#f0c9bb;}
.st-key-metric_2 {background:linear-gradient(140deg,#f4f0ff,#e4ddf8);border-color:#d6cbed;}
.st-key-metric_3 {background:linear-gradient(140deg,#fff1f7,#f8dce9);border-color:#ecc4d5;}
[class*="st-key-metric_"] [data-testid="stMetric"] {padding:0!important;border:0;background:transparent;box-shadow:none;min-height:70px;}
[class*="st-key-metric_"] [data-testid="stMetricLabel"] p {font-size:.82rem;line-height:1.3;}
[class*="st-key-metric_"] [data-testid="stMetricValue"] {font-size:2rem;font-weight:750;color:#503077;line-height:1.2;}
.st-key-metric_1 [data-testid="stMetricValue"] {color:#a35343;}
.st-key-metric_3 [data-testid="stMetricValue"] {color:#a74070;}
[class*="st-key-metric_"] [data-testid="stMetricLabel"]:before {font-size:1.15rem;color:#9464bb;margin-right:.3rem;}
.st-key-metric_0 [data-testid="stMetricLabel"]:before {content:'↗';}
.st-key-metric_1 [data-testid="stMetricLabel"]:before {content:'↘';}
.st-key-metric_2 [data-testid="stMetricLabel"]:before {content:'▱';}
.st-key-metric_3 [data-testid="stMetricLabel"]:before {content:'⚠';}
[class*="st-key-metric_"] [data-testid="stCaptionContainer"] p {font-size:.7rem;color:var(--hct-muted);line-height:1.35;margin:0;}
.st-key-market_controls {padding:.3rem 0;gap:.5rem;}
.st-key-play button,.st-key-stop button {padding:.3rem;min-height:36px;}
.st-key-play button p,.st-key-stop button p {font-size:.8rem;white-space:nowrap;}
.st-key-market_card,.st-key-distribution_card,.st-key-quality_card,.st-key-story_card,.st-key-comparison_card,.st-key-validation_card,.st-key-alert_card {
 background:#fffdf9ed;border:1px solid var(--hct-line)!important;border-radius:var(--hct-radius)!important;padding:.85rem!important;box-shadow:var(--hct-shadow);gap:.6rem!important;box-sizing:border-box;
}
.st-key-market_card h3 {background:linear-gradient(105deg,#f1e6fa,#fff7f2);border-bottom:1px solid #e4d4ec;margin:-.85rem -.85rem .25rem;padding:.8rem 1rem!important;border-radius:21px 21px 0 0;}
.hct-quality-rows {display:grid;gap:.45rem;font-size:.9rem;}
.hct-quality-row {display:flex;align-items:center;justify-content:space-between;gap:.5rem;line-height:1.45;}
.hct-quality-label {display:flex;align-items:center;min-width:0;}
.hct-dot {display:inline-block;width:9px;height:9px;min-width:9px;border-radius:50%;margin-right:9px;}
.hct-dot.accepted {background:#52976b;box-shadow:0 0 0 3px #52976b13;}
.hct-dot.rejected {background:#c55c65;box-shadow:0 0 0 3px #c55c6513;}
.hct-dot.neutral {background:#a594b4;}
.st-key-journey_1,.st-key-journey_2 {position:relative;isolation:isolate;overflow:hidden;border:1px solid var(--hct-gold)!important;border-radius:var(--hct-radius);padding:18px!important;background:linear-gradient(105deg,#f5e8f6,#fff2e1);box-shadow:var(--hct-shadow);gap:12px!important;}
.hct-journey-copy {position:relative;z-index:1;display:flex;flex-direction:column;justify-content:center;min-height:140px;padding-left:72px;}
.hct-journey-copy:before {content:'\1F9ED';position:absolute;left:0;top:50%;transform:translateY(-50%);font-size:3rem;pointer-events:none;}
.hct-journey-copy h3 {font-size:1.25rem!important;font-weight:700;letter-spacing:normal;margin:0;padding:0 0 8px!important;line-height:1.5!important;}
.hct-journey-copy p {font-size:.86rem;color:#6c5279;line-height:1.6;margin:0;}
.hct-journey-art {position:absolute;left:-22px;top:50%;transform:translateY(-50%);width:165px;height:165px;background-size:520px 390px;background-position:-14px -172px;background-repeat:no-repeat;mask-image:radial-gradient(ellipse,#000 40%,transparent 72%);pointer-events:none;}
.hct-journey-copy:has(.hct-journey-art) {padding-left:130px;}
.hct-journey-copy:has(.hct-journey-art):before {display:none;}
.hct-journey-ribbon {position:absolute;inset:0;z-index:0;background-size:cover;background-position:center 49%;opacity:.13;mask-image:linear-gradient(90deg,transparent 12%,#000 60%,transparent);pointer-events:none;}
.st-key-journey_1 [data-testid="stButton"],.st-key-journey_2 [data-testid="stButton"],.st-key-continue_1,.st-key-continue_2 {position:relative;z-index:3;pointer-events:auto;}
.st-key-journey_1 button,.st-key-journey_2 button {position:relative;z-index:3;pointer-events:auto;width:100%;min-height:46px;border-radius:999px!important;}
.stButton button,.stDownloadButton button {border-radius:14px;border:1px solid #d5bbee;background:#fffaf8;color:#60328f;box-shadow:0 2px 8px #8252aa0b;}
.stButton button:hover,.stDownloadButton button:hover {border-color:#b38bdb;background:#f1e3ff;}
button[kind="primary"] {background:linear-gradient(105deg,#694197,#9460b5)!important;color:#fff!important;border-color:#9460b5!important;}
[data-baseweb="select"]>div,[data-baseweb="input"] {border-radius:14px!important;border-color:#dbc8ee!important;background:#fffdfc!important;}
[data-testid="stDataFrame"] {border:1px solid #e9dbf2;border-radius:14px;overflow:hidden;}
[data-testid="stExpander"] {border-radius:15px!important;background:#ffffff90;}
[data-testid="stSlider"] [role="slider"] {background:var(--hct-purple)!important;box-shadow:0 0 0 3px #6c3fd126;}
.hct-footer {border-top:1px solid #ddcceb;padding-top:1rem;margin-top:1.3rem;font-size:.8rem;color:#776087;line-height:1.6;}
[data-testid="stMain"] {position:relative;isolation:isolate;}
[data-testid="stMainBlockContainer"] {position:relative;z-index:1;}
.block-container {max-width:none;width:100%;padding:1.3rem 1.75rem 2rem;}
.st-key-hero_controls [data-testid="stHorizontalBlock"] {align-items:center!important;gap:12px!important;}
.st-key-hero_controls [data-testid="stAlert"] {height:48px;min-height:48px;box-sizing:border-box;padding:0 12px!important;display:flex;align-items:center;justify-content:center;margin:0!important;}
.st-key-hero_controls [data-testid="stAlert"] p {font-size:.72rem;white-space:nowrap;margin:0;}
.st-key-hero_controls [data-baseweb="select"]>div,.st-key-hero_controls .stButton button {height:48px!important;min-height:48px!important;box-sizing:border-box;}
.st-key-hero_controls [data-testid="stColumn"] {min-width:0;gap:0!important;}
.st-key-hero_controls [data-testid="stVerticalBlock"] {gap:0!important;}
.st-key-hero_controls [data-testid="stSelectbox"] {padding:0!important;}
[data-testid="stExpander"] details {overflow:visible!important;}
[data-testid="stExpander"] summary {display:flex;align-items:center;min-height:50px;padding:.75rem 1rem!important;box-sizing:border-box;line-height:1.5;}
[data-testid="stExpander"] summary p {margin:0!important;line-height:1.5!important;}
[data-testid="stExpander"] summary svg {align-self:center;flex-shrink:0;}
[data-testid="stDataFrame"] {box-shadow:var(--hct-shadow);border-radius:var(--hct-radius);min-width:0;}
.st-key-quality_card {overflow:visible!important;height:auto!important;min-height:fit-content;padding-bottom:1.2rem!important;}
.hct-quality-rows {padding:.25rem 0 .5rem;}
.hct-quality-row {min-height:28px;gap:12px;align-items:baseline;}
.hct-quality-row strong {white-space:nowrap;font-variant-numeric:tabular-nums;}
.hct-quality-label {line-height:1.6;}
[data-testid="stTabs"] [data-testid="stTabPanel"] {padding-top:.5rem;}
[data-testid="stPlotlyChart"] {min-width:0;overflow:visible;}
.st-key-market_card,.st-key-story_card,.st-key-comparison_card,.st-key-validation_card,.st-key-alert_card {overflow:visible;}
[data-testid="stExpander"] {box-shadow:0 3px 12px #5b38780a;border:1px solid var(--hct-line);}
.st-key-session_day .react-aria-ComboBox>[role="group"] {height:48px!important;min-height:48px!important;border-radius:24px!important;background:#fffaf9!important;border:1px solid #dbc8ee;box-sizing:border-box;}
.st-key-session_day input[role="combobox"] {height:46px!important;min-height:46px!important;font-size:.8rem;}
.st-key-session_day button[aria-label="Clear value"] {display:none;}
.st-key-hero_controls [data-testid="stAlertContent"] {background:transparent!important;padding:0!important;}
.st-key-hero_controls [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {background:transparent!important;}
@media(max-width:1550px) and (min-width:901px) {
 .st-key-hero_shell {height:300px;}
 .st-key-market_layout>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
 .st-key-market_layout>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {width:100%!important;flex:1 1 100%!important;min-width:0!important;}
 .st-key-market_layout>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:nth-child(2)>[data-testid="stVerticalBlock"] {display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:start;gap:16px;}
 .st-key-market_layout>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:nth-child(2)>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]:has(.st-key-journey_1) {grid-column:1 / -1;}
}
@media(max-width:1200px) {
 .block-container{padding:1rem 1.25rem 2rem;}
 .st-key-hero_shell>[data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
 .st-key-hero_shell>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {min-width:100%;flex:1 1 100%;}
 .st-key-hero_artwork img {height:270px;}
 .st-key-market_controls>[data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
 .st-key-market_controls>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {min-width:100%;}
}
@media(max-width:900px) {
 .st-key-hero_shell {height:auto;min-height:400px;}
 .hct-hero {width:100%;}
 .st-key-hero_controls {position:relative!important;right:auto;bottom:auto;width:100%!important;max-width:none;margin-top:20px;}
 .st-key-market_layout>[data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
 .st-key-market_layout>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {width:100%;flex:1 1 100%;}
 [role="tab"] {padding:8px!important;min-height:65px!important;}
 [role="tab"] p {font-size:.8rem!important;}[role="tab"]:before{display:none;}
}
@media(max-width:500px) {
 .block-container{padding:.8rem;} .st-key-hero_shell{padding:.8rem!important;}
 .st-key-market_metrics>[data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
 .st-key-market_metrics [data-testid="stColumn"] {min-width:calc(50% - 8px);flex:1 1 45%;}
}
</style>
"""
