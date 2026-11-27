"""Narrative lavender shell, real sidebar controls and bounded chapter panels."""
CSS = r"""<style>
:root{--hct-ink:#39284f;--hct-line:#e1d4ec;--hct-radius:16px;--hct-shadow:0 3px 12px #58357812;}
html,body,p,label,button,input,textarea,h1,h2,h3{font-family:'Be Vietnam Pro',Inter,'Segoe UI',Arial,sans-serif!important;font-synthesis:none;}
[data-testid="stAppViewContainer"]{background:linear-gradient(120deg,#f8f4fc,#fcf8f4);color:var(--hct-ink);}
[data-testid="stHeader"]{height:0;background:transparent;}[data-testid="stToolbar"]{display:none;}
.block-container,[data-testid="stMainBlockContainer"]{max-width:none;padding:10px 22px 44px!important;}
[data-testid="stVerticalBlock"]{gap:8px;}[data-testid="stHorizontalBlock"]{gap:16px;}
h1{font-size:1.45rem!important;line-height:1.3!important;margin:0!important;padding:0!important;color:#40265f;}
h2{font-size:1.2rem!important;padding:0 0 6px!important;line-height:1.4!important;}
h3{font-size:1.05rem!important;padding:0 0 6px!important;line-height:1.4!important;}p{line-height:1.5;}
.st-key-app_header{position:sticky;top:0;z-index:30;background:#fffaf8f2;backdrop-filter:blur(12px);border:1px solid var(--hct-line);border-radius:16px;padding:8px 14px!important;box-shadow:var(--hct-shadow);gap:2px!important;}
.st-key-app_header [data-testid="stHorizontalBlock"]{gap:12px;}.st-key-app_header .stMarkdown div{margin-bottom:0!important;}
.st-key-app_header [data-testid="stWidgetLabel"] p{font-size:.8rem;}
.st-key-app_header [data-testid="stSelectbox"] input{height:34px;min-height:34px;}
.st-key-app_header .react-aria-ComboBox>[role="group"]{height:36px;min-height:36px;border-radius:12px;}
.st-key-app_header .stButton button{min-height:36px;height:36px;}
.st-key-live_status [data-testid="stAlert"]{padding:4px 8px!important;}.st-key-live_status [data-testid="stAlert"] p{font-size:.8rem;}
.st-key-live_status [data-testid="stCaptionContainer"] p{margin:0;font-size:.8rem;}
.st-key-live_status,.st-key-live_status [data-testid="stVerticalBlock"]{gap:2px!important;}
.st-key-live_status [data-testid="stAlert"] p{line-height:1.4;}
.hct-health-message{font-size:.8rem;line-height:1.4;color:#756580;}
.hct-health-message.warning{color:#a34257;font-weight:600;}
.hct-source-pill{height:28px;box-sizing:border-box;padding:0 13px;display:flex;align-items:center;justify-content:center;gap:8px;background:#fff2e7;color:#80513b;border:1px solid #e7c6a6;border-radius:999px;font-size:.75rem;font-weight:700;white-space:nowrap;}
.hct-source-dot{display:block;width:7px;height:7px;flex-shrink:0;border-radius:50%;background:#39926a;}.hct-source-pill.mock .hct-source-dot{background:#b88322;}.hct-source-pill.unknown .hct-source-dot{background:#9a8aa8;}
[role="tablist"]{gap:8px!important;padding:2px 0 5px!important;min-height:40px;}
[role="tab"]{height:36px!important;min-height:36px!important;padding:4px 18px!important;border-radius:12px!important;border:1px solid #e1d4ec!important;background:#fffdf9!important;white-space:nowrap;}
[role="tab"] p{font-size:.9rem!important;font-weight:600;}[role="tab"][aria-selected="true"]{background:#72509e!important;color:#fff!important;}[role="tab"][aria-selected="true"] p{color:#fff!important;}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none;}[data-testid="stTabs"] [data-testid="stTabPanel"]{padding-top:5px;}
.stButton button,.stDownloadButton button{border-radius:12px;border:1px solid #d7c4e8;background:#fffdf9;color:#64418e;min-height:36px;}.stButton button:hover,.stDownloadButton button:hover{background:#f0e8fa;border-color:#ad88ce;}
[data-testid="stDataFrame"]{border:1px solid var(--hct-line);border-radius:16px;box-shadow:var(--hct-shadow);}
[data-testid="stMetric"]{padding:10px 14px;border:1px solid var(--hct-line);border-radius:16px;background:#f4edfc;}[data-testid="stMetricValue"]{font-size:1.8rem;}
.hct-chart-notes{font-size:.82rem;line-height:1.45;color:#81748d;margin-top:-4px;min-height:40px;}.hct-chart-notes p{margin:0;line-height:1.45;}
.hct-footer{position:fixed;bottom:0;left:0;right:0;height:34px;display:flex;align-items:center;justify-content:center;background:#fcf9fff5;border-top:1px solid var(--hct-line);font-size:.8rem;color:#756580;z-index:90;}
.hct-conclusion{font-size:1rem;line-height:1.5;font-weight:650;margin:6px 0;}
.hct-definition-table{height:400px;overflow:auto;border:1px solid var(--hct-line);border-radius:16px;background:#fffdf9;}.hct-definition-table table{width:100%;border-collapse:collapse;}.hct-definition-table th{position:sticky;top:0;background:#eee4f8;text-align:left;}.hct-definition-table td,.hct-definition-table th{padding:10px 12px;border-bottom:1px solid #eee5f3;vertical-align:top;}.hct-definition-table td:first-child{font-weight:700;white-space:nowrap;}.hct-definition-table tbody tr:nth-child(even){background:#f7f2fb;}
.hct-metric-table th,.hct-metric-table td{padding:8px 10px!important;}
@media(max-width:900px){.block-container,[data-testid="stMainBlockContainer"]{padding:8px 12px 44px!important;}.st-key-app_header{position:relative;}[role="tab"]{padding:4px 10px!important;}}
/* Narrative frame: the hero and sidebar remain outside the motion layer. */
:root{--hct-sidebar:260px;--hct-radius:20px;--hct-shadow:0 6px 22px #59336e12;}
[data-testid="stSidebar"]{min-width:var(--hct-sidebar)!important;max-width:var(--hct-sidebar)!important;width:var(--hct-sidebar)!important;background:linear-gradient(160deg,#21152f,#3b2655 78%,#56366f);border-right:1px solid #b493c5;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:12px;}
[data-testid="stSidebarUserContent"]{padding-top:16px!important;}
@media(min-width:1001px){[data-testid="stSidebarHeader"]{display:none!important;}}
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"]{display:none;}
[data-testid="stSidebar"] .stButton button{min-height:64px;width:100%;text-align:left;justify-content:flex-start;padding:10px 14px;background:#ffffff08;color:#f8f1ff;border:1px solid #b69bc247;border-radius:16px;}
[data-testid="stSidebar"] .stButton button:hover{background:#ab7edc38;border-color:#d6b3f4;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#d2bddf;}
[data-testid="stSidebar"] .stSelectbox [role="group"]{background:#49335f;color:#fff;}
.hct-brand{padding:10px 4px 24px;font-size:1.7rem;line-height:1.05;font-weight:700;color:#fff;letter-spacing:.05em;}.hct-brand span{float:left;margin-right:12px;color:#f3c28d;font-size:2.8rem;}.hct-brand small{font-size:.85rem;letter-spacing:.2em;}
.block-container,[data-testid="stMainBlockContainer"]{padding:12px 22px 24px!important;}
.st-key-hero_shell{position:relative;isolation:isolate;height:252px;min-height:240px;flex-shrink:0;padding:18px!important;overflow:hidden;border:1px solid #fff7f2;border-radius:24px;box-shadow:var(--hct-shadow);background:linear-gradient(110deg,#e6d4f4,#fae4e6,#fff3de);}
.st-key-hero_shell:before{content:'';position:absolute;inset:0;z-index:-2;background-size:cover;background-position:center 22%;transform:scaleX(-1);pointer-events:none;}
.st-key-hero_shell:after{content:'';position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,#fff9f6f0 0%,#fcf3f9d9 33%,#f6e7f045 65%,#fff0 100%);pointer-events:none;}
.st-key-hero_mode{position:absolute!important;top:12px;left:20px;width:290px!important;}
.st-key-live_status{position:absolute!important;top:16px;right:20px;width:45%!important;text-align:right;}
.hct-hero{position:relative;margin-top:40px;width:64%;pointer-events:none;}
.hct-kicker{font-size:.72rem;color:#805a82;letter-spacing:.13em;font-weight:600;margin-bottom:7px;}
.hct-hero h1{font-size:clamp(1.9rem,2.5vw,2.8rem)!important;line-height:1.15!important;font-weight:700!important;text-wrap:balance;max-width:650px;}
.hct-hero p{font-size:.9rem;max-width:560px;margin:10px 0 0;color:#614b70;}
.st-key-hero_controls{position:absolute!important;right:18px;bottom:16px;width:74%!important;max-width:820px;}
.st-key-hero_controls [data-testid="stHorizontalBlock"]{gap:12px!important;}
.st-key-hero_controls .stMarkdown div:has(>.hct-source-pill){margin-bottom:0!important;}
.st-key-hero_controls .hct-source-pill,.st-key-hero_controls button,.st-key-hero_controls .react-aria-ComboBox>[role="group"]{height:42px!important;min-height:42px!important;box-sizing:border-box;border-radius:999px!important;box-shadow:0 3px 12px #67418515;}
.hct-source-pill{background:#fff4e8!important;border:1px solid #e4bfa2!important;color:#855036!important;font-size:.72rem;}
.hct-source-pill>span{background:transparent;}.hct-source-pill>.hct-source-dot{background:#39926a!important;}.hct-source-pill.mock>.hct-source-dot{background:#b88322!important;}
.st-key-chapter_content{position:relative;isolation:isolate;border-radius:22px;padding:10px 12px!important;min-height:calc(100dvh - 318px);background:linear-gradient(115deg,#f7effb,#fff7eb);box-shadow:var(--hct-shadow);border:1px solid #e7d7ec;}
.st-key-motion_mount{position:absolute!important;inset:0;z-index:-1;pointer-events:none;overflow:hidden;border-radius:22px;width:100%!important;height:100%!important;}
.st-key-motion_mount [data-testid="stHtml"],.hct-motion-layer{position:absolute;inset:0;pointer-events:none;}
.st-key-motion_mount>[data-testid="stElementContainer"]{position:absolute!important;inset:0;height:100%!important;}
.st-key-motion_mount [data-testid="stElementContainer"],.st-key-motion_mount [data-testid="stHtml"]{height:100%!important;width:100%!important;}
.hct-motion-layer{background:linear-gradient(120deg,#eee0f8,#fff4e5);}
.hct-motion-layer:before{content:'';position:absolute;inset:-24px;background-image:var(--hct-poster,none);background-size:cover;background-position:center;filter:blur(20px);opacity:.8;pointer-events:none;}
.hct-motion-media{position:absolute;width:100%;height:100%;object-fit:contain;object-position:center;pointer-events:none;}
.hct-gif-media{width:auto;max-width:100%;left:50%;transform:translateX(-50%) scale(1.08);mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent);}
.hct-gif-picture{display:contents;}.hct-reduced-motion-note{display:none;font-size:.8rem;color:#ead9fa;line-height:1.5;}
.hct-motion-overlay{position:absolute;inset:0;background:linear-gradient(110deg,#fff9f26b,#f6f0fa70);pointer-events:none;}
.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{position:relative;min-height:456px;}
[role="tablist"]{justify-content:center!important;gap:8px!important;flex-wrap:nowrap;background:#fffaf4ed;border-radius:18px;}
[role="tab"]{border-radius:999px!important;box-shadow:0 2px 7px #6741850b;}
[data-testid="stTabPanel"]:not([hidden]){animation:hct-fade .18s ease-out;}
@keyframes hct-fade{from{opacity:.5;transform:translateY(2px)}to{opacity:1;transform:translateY(0)}}
[data-testid="stPlotlyChart"]{background:#fffdf8f5;border:1px solid #d9c9e6;border-radius:18px;box-shadow:0 4px 16px #59336e12;backdrop-filter:blur(10px);overflow:hidden;}
.st-key-plot_frame_score_distribution,.st-key-plot_frame_symbol_comparison{height:clamp(280px,calc(100dvh - 620px),440px)!important;min-height:clamp(280px,calc(100dvh - 620px),440px)!important;flex:none!important;}
.st-key-plot_frame_symbol_story{height:clamp(310px,calc(100dvh - 590px),470px)!important;min-height:clamp(310px,calc(100dvh - 590px),470px)!important;flex:none!important;}
.st-key-plot_frame_group_auc,.st-key-plot_frame_paired_auc,.st-key-plot_frame_sensitivity_chart{height:clamp(280px,calc(100dvh - 620px),440px)!important;min-height:clamp(280px,calc(100dvh - 620px),440px)!important;flex:none!important;}
[data-testid="stDataFrame"]{background:#fffdf8;border-color:#d9c9e6;box-shadow:0 4px 16px #59336e18;backdrop-filter:blur(10px);}
[data-testid="stMetric"]{padding:8px 12px;background:linear-gradient(120deg,#f6eaffef,#eee4fbe6);box-shadow:var(--hct-shadow);}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{background:linear-gradient(115deg,#ffe9e9f0,#fbe0e9e6);}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"]{background:linear-gradient(115deg,#ece7fff0,#e2def9e6);}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"]{background:linear-gradient(115deg,#fff0e0f0,#fce7cce6);}
[data-testid="stMetricValue"]{font-size:1.65rem;line-height:1.2;}[data-testid="stMetricLabel"] p{font-size:.8rem!important;}
.st-key-overview_filters{min-height:clamp(350px,calc(100dvh - 550px),510px)!important;justify-content:space-between!important;padding:12px 14px!important;border:1px solid #e8dbef;border-radius:18px;background:#fffaf6d9;backdrop-filter:blur(10px);}
.hct-chart-notes{background:#fffdf8f2;border-radius:10px;padding:4px 8px;margin-top:0;font-size:.78rem;min-height:40px;backdrop-filter:blur(8px);}
.hct-definition-table{height:300px;background:#fffdf8f5;backdrop-filter:blur(12px);}
.hct-metric-table{background:#fffdf8f5;}
.hct-metric-table th,.hct-metric-table td{padding:7px 8px!important;}
.hct-conclusion{font-size:.9rem!important;line-height:1.45;}
.st-key-chapter_2 [data-testid="stAlert"]{padding:6px 14px!important;}
.st-key-chapter_2 [data-testid="stAlert"] p{font-size:.85rem;line-height:1.5;}
.st-key-chapter_journey{position:relative;z-index:2;border:1px solid #d9bbdf;background:linear-gradient(110deg,#f0e3f8ed,#fff2dfed);border-radius:18px;padding:8px 14px!important;box-shadow:var(--hct-shadow);}
.hct-journey-copy{font-size:1.05rem;color:#68418f;}.st-key-chapter_journey button{border-radius:999px;background:#fffaf4;position:relative;z-index:3;pointer-events:auto;min-height:40px;}
.hct-footer{left:var(--hct-sidebar);font-size:.74rem;}
@media(prefers-reduced-motion:reduce){.hct-motion-media:not(.hct-gif-media){display:none!important;}.hct-reduced-motion-note{display:block;}[data-testid="stTabPanel"]{animation:none!important;}}
@media(min-height:1000px){.st-key-hero_shell{height:280px;}.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{min-height:calc(100dvh - 450px);}}
@media(max-width:1000px){:root{--hct-sidebar:230px;}.st-key-hero_controls{width:95%!important;}.hct-hero{width:85%;}.hct-hero h1{font-size:1.8rem!important;}.st-key-live_status{width:52%!important;}[role="tab"]{padding:4px 10px!important;}[role="tab"] p{font-size:.8rem!important;}}
@media(max-width:700px){.hct-footer{left:0;padding:4px 10px;height:auto;min-height:34px;text-align:center;}.st-key-hero_shell{min-height:310px;height:auto;}.st-key-hero_controls{position:relative!important;right:auto;bottom:auto;margin-top:20px;width:100%!important;}.hct-hero{width:100%;margin-top:65px;}.st-key-live_status{top:48px;left:20px;width:90%!important;text-align:left;}[role="tablist"]{justify-content:flex-start!important;overflow-x:auto;}[data-testid="stHorizontalBlock"]{flex-wrap:wrap;}.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{min-height:0;}}
</style>"""
