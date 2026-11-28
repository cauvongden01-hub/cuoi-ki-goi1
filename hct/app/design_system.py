"""Shared editorial finance system: Merriweather, paper surfaces, measured hierarchy."""
CSS = r"""<style>
:root{--hct-font:'Merriweather',Georgia,'Times New Roman',serif;--hct-ink:#293247;--hct-muted:#737786;--hct-purple:#7352a3;--hct-line:#e3dfe8;--hct-paper:#fffefd;--hct-radius:14px;--hct-shadow:0 4px 18px #29213908;--hct-sidebar:260px;}
html,body,p,label,button,input,textarea,h1,h2,h3,h4,table{font-family:var(--hct-font)!important;font-synthesis:none;font-optical-sizing:auto;}
html,body{font-size:14px;}[data-testid="stAppViewContainer"]{background:#f6f5f3;color:var(--hct-ink);}
[data-testid="stHeader"]{height:0!important;min-height:0!important;background:transparent!important;pointer-events:none!important;}[data-testid="stToolbar"]{display:none!important;}
[data-testid="stSidebarCollapsedControl"]{pointer-events:auto;}
.block-container,[data-testid="stMainBlockContainer"]{max-width:none;padding:12px 24px 20px!important;}
[data-testid="stVerticalBlock"]{gap:8px;}[data-testid="stHorizontalBlock"]{gap:16px;}
p{line-height:1.65;}h1,h2,h3{color:var(--hct-ink);letter-spacing:-.025em;}
h1{font-size:2rem!important;line-height:1.28!important;font-weight:700!important;padding:0!important;margin:0!important;}
h2{font-size:1.2rem!important;line-height:1.5!important;padding:0 0 6px!important;}
h3{font-size:1.05rem!important;line-height:1.5!important;padding:0 0 6px!important;}
[data-testid="stCaptionContainer"] p{font-size:12px;color:var(--hct-muted);line-height:1.6;}
/* The journey lives in the navigation, not in large decorative panels. */
[data-testid="stSidebar"]{min-width:var(--hct-sidebar)!important;max-width:var(--hct-sidebar)!important;width:var(--hct-sidebar)!important;background:#242131;border-right:1px solid #393243;}
[data-testid="stSidebarContent"]{padding:12px 18px 0!important;}[data-testid="stSidebarUserContent"]{padding:16px 0 36px!important;}
@media(min-width:1001px){[data-testid="stSidebarHeader"]{display:none!important;}}
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"]{display:none;}
.hct-brand{display:flex;align-items:center;gap:12px;color:#fff;font-size:1.9rem;font-weight:700;line-height:1.2;letter-spacing:.02em;padding:0 4px 8px;}
.hct-monogram{display:flex;align-items:center;justify-content:center;width:40px;height:46px;flex-shrink:0;font-size:1.7rem;font-style:italic;color:#dbc18d;border:1px solid #7a6a56;border-radius:5px;}
.hct-brand small{display:block;font-size:.66rem;letter-spacing:.22em;line-height:2;color:#c4b9d0;}
.hct-brand-note{font-size:12px;line-height:1.6;color:#aaa0b8;padding:0 4px 24px;}
[data-testid="stSidebar"] .stMarkdown div:has(>.hct-brand){margin-bottom:0!important;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{font-size:11.5px;color:#a79eb3;letter-spacing:.02em;}
[data-testid="stSidebar"] .stButton button{width:100%;min-height:68px;justify-content:flex-start;text-align:left;padding:12px;background:transparent;color:#d7d0e1;border:1px solid transparent;border-radius:9px;box-shadow:none;}
[data-testid="stSidebar"] .stButton button p{font-size:.9rem;line-height:1.7;}
[data-testid="stSidebar"] .stButton button:hover{background:#342d44;border-color:#605070;color:#fff;}
[data-testid="stSidebar"] hr{border-color:#4b4158;margin:10px 0;}
[data-testid="stSidebar"] .stSelectbox [role="group"]{background:#342e43;color:#f9f6fc;border-color:#50435e;}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:13px;}
.hct-reduced-motion-note{display:none;font-size:12px;line-height:1.65;color:#c2b7ce;}
/* Editorial masthead and one real control row. */
.st-key-hero_shell{position:relative;isolation:isolate;flex-shrink:0;height:240px;min-height:240px;padding:20px 24px!important;border:1px solid var(--hct-line);border-radius:var(--hct-radius);background:#fffdf9;box-shadow:var(--hct-shadow);overflow:hidden;}
.st-key-hero_shell:before{content:'';position:absolute;inset:0 0 0 67%;z-index:-2;background-size:cover;background-position:center 22%;transform:scaleX(-1);opacity:.18;pointer-events:none;}
.st-key-hero_shell:after{content:'';position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,#fffdf9 0%,#fffdf9 58%,#fffdf9c9 73%,#fffdf94d 100%);pointer-events:none;}
.st-key-hero_mode{position:absolute!important;top:14px;left:24px;width:280px!important;}
.st-key-hero_mode [data-testid="stRadio"] p{font-size:13px;}
.st-key-live_status{position:absolute!important;top:17px;right:24px;width:47%!important;text-align:right;}
.st-key-live_status,.st-key-live_status [data-testid="stVerticalBlock"]{gap:2px!important;height:auto!important;min-height:max-content!important;}
.st-key-live_status [data-testid="stElementContainer"]{height:auto!important;min-height:20px!important;flex:0 0 auto!important;}
.st-key-live_status [data-testid="stCaptionContainer"] p{font-size:12px;margin:0;color:#85818d;}
.hct-health-message{font-size:12px;line-height:1.4;color:#7b7585;}.hct-health-message.warning{color:#b34b5d;font-weight:600;}
.hct-hero{position:relative;width:83%;margin-top:42px;pointer-events:none;}
.hct-kicker{display:flex;align-items:center;gap:18px;font-size:10.5px;font-weight:600;letter-spacing:.09em;color:#82768c;margin-bottom:10px;}
.hct-kicker span{padding-left:18px;border-left:1px solid #d9cedf;color:#7352a3;}
.hct-hero h1{font-size:clamp(1.75rem,2.15vw,2.35rem)!important;max-width:900px;line-height:1.32!important;}
.hct-hero p{font-size:.95rem;line-height:1.7;color:#75707e;max-width:850px;margin:10px 0 0;}
.hct-folio{position:absolute;right:32px;top:64px;font-size:6.5rem;line-height:1;font-weight:300;color:#5d477c13;letter-spacing:-.08em;pointer-events:none;}
.st-key-hero_controls{position:absolute!important;bottom:16px;right:24px;width:74%!important;max-width:820px;}
.st-key-hero_controls [data-testid="stHorizontalBlock"]{gap:10px!important;}
.st-key-hero_controls .stMarkdown div:has(>.hct-source-pill){margin-bottom:0!important;}
.st-key-hero_controls .hct-source-pill,.st-key-hero_controls button,.st-key-hero_controls .react-aria-ComboBox>[role="group"]{height:40px!important;min-height:40px!important;box-sizing:border-box;border-radius:8px!important;}
.hct-source-pill{display:flex;align-items:center;justify-content:center;gap:8px;background:#f0f6f2;border:1px solid #dbe7df;color:#406c53;font-size:11.5px;font-weight:600;white-space:nowrap;}
.hct-source-pill.mock{background:#fff5e3;border-color:#eddfc2;color:#866628;}.hct-source-pill.unknown{background:#f3f0f5;border-color:#e2dae8;color:#7e728b;}
.hct-source-dot{display:block;width:6px;height:6px;border-radius:50%;background:#4d9270;flex-shrink:0;}.hct-source-pill.mock .hct-source-dot{background:#b78c35;}.hct-source-pill.unknown .hct-source-dot{background:#9c90a9;}
/* A quiet, bounded workspace. Data surfaces are opaque. */
.st-key-chapter_content{position:relative;isolation:isolate;border:1px solid var(--hct-line);border-radius:var(--hct-radius);padding:10px!important;background:#f4f2f6;min-height:calc(100dvh - 322px);box-shadow:var(--hct-shadow);}
.st-key-motion_mount{position:absolute!important;inset:0;z-index:-1;pointer-events:none;overflow:hidden;border-radius:var(--hct-radius);width:100%!important;height:100%!important;}
.st-key-motion_mount [data-testid="stHtml"],.hct-motion-layer{position:absolute;inset:0;pointer-events:none;}
.st-key-motion_mount>[data-testid="stElementContainer"]{position:absolute!important;inset:0;height:100%!important;}
.st-key-motion_mount [data-testid="stElementContainer"],.st-key-motion_mount [data-testid="stHtml"]{height:100%!important;width:100%!important;}
.hct-motion-layer{background:#f3f1f5;}.hct-motion-media{position:absolute;width:100%;height:100%;object-fit:cover;object-position:center;opacity:.75;pointer-events:none;}
.hct-gif-media{left:0;transform:scale(1.08);}.hct-gif-picture{display:contents;}
.hct-motion-overlay{position:absolute;inset:0;background:#faf8f45c;pointer-events:none;}
.st-key-chapter_content [data-testid="stCaptionContainer"] p{color:#51465e;background:#fffefdcf;border-radius:6px;padding:3px 6px;}
.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{position:relative;min-height:456px;}
[role="tablist"]{justify-content:space-between!important;gap:8px!important;flex-wrap:nowrap;min-height:46px;padding:2px!important;border:1px solid #e3dde9;border-radius:10px;background:#fffefd;}
[role="tab"]{flex:1 1 0!important;justify-content:center!important;height:42px!important;min-height:42px!important;padding:6px 12px!important;background:#e9dff3!important;border:1px solid #d8c7e7!important;border-radius:7px!important;white-space:nowrap;}
[role="tab"] p{font-size:.95rem!important;font-weight:700!important;color:#614879;}
[role="tab"][aria-selected="true"]{background:#7352a3!important;border-color:#7352a3!important;}[role="tab"][aria-selected="true"] p{color:#fff!important;font-weight:700;}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none;}
[data-testid="stTabPanel"]{padding-top:8px!important;}[data-testid="stTabPanel"]:not([hidden]){animation:hct-fade .18s ease-out;}
@keyframes hct-fade{from{opacity:.5;transform:translateY(2px)}to{opacity:1;transform:translateY(0)}}
.stButton button,.stDownloadButton button{min-height:36px;border:1px solid #d9d1e3;border-radius:8px;background:#fffefd;color:#60457f;box-shadow:0 1px 2px #29213904;}
.stButton button:hover,.stDownloadButton button:hover{background:#f2edf8;border-color:#b89dce;color:#50356e;}
.stButton button p,.stDownloadButton button p{font-size:13px;font-weight:500;}
[data-testid="stWidgetLabel"] p{font-size:13px;line-height:1.5;}
[data-testid="stSelectbox"] [role="group"],[data-testid="stTextInput"] [data-baseweb="input"]{border-radius:8px!important;}
[data-testid="stPlotlyChart"]{background:#fffefd;border:1px solid #e2dce8;border-radius:12px;box-shadow:0 3px 12px #29213906;overflow:hidden;}
.st-key-plot_frame_score_distribution,.st-key-plot_frame_symbol_comparison{height:clamp(280px,calc(100dvh - 620px),440px)!important;min-height:clamp(280px,calc(100dvh - 620px),440px)!important;flex:none!important;}
.st-key-plot_frame_symbol_story{height:clamp(310px,calc(100dvh - 590px),470px)!important;min-height:clamp(310px,calc(100dvh - 590px),470px)!important;flex:none!important;}
.st-key-plot_frame_group_auc,.st-key-plot_frame_paired_auc,.st-key-plot_frame_sensitivity_chart{height:clamp(280px,calc(100dvh - 620px),440px)!important;min-height:clamp(280px,calc(100dvh - 620px),440px)!important;flex:none!important;}
[data-testid="stDataFrame"]{background:#fffefd;border:1px solid #e2dce8;border-radius:12px;box-shadow:0 3px 12px #29213908;}
[data-testid="stMetric"]{padding:10px 14px;border:1px solid #e2dce8;border-top:3px solid #9c7cbf;border-radius:10px;background:#fffefd;box-shadow:0 2px 8px #29213904;}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{border-top-color:#c48a61;background:#fffdfb;}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"]{border-top-color:#79a193;background:#fcfefd;}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"]{border-top-color:#c5808a;background:#fffdfd;}
[data-testid="stMetricValue"]{font-size:1.9rem;font-weight:600;line-height:1.2;letter-spacing:-.03em;font-variant-numeric:tabular-nums lining-nums;}
[data-testid="stMetricLabel"] p{font-size:12px!important;color:#777180;}
.st-key-overview_filters{min-height:clamp(350px,calc(100dvh - 550px),510px)!important;justify-content:space-between!important;padding:14px!important;border:1px solid #e2dce8;border-radius:12px;background:#fffefd;}
.hct-chart-notes{margin-top:0;padding:3px 8px;border-left:2px solid #ceb9e3;border-radius:0 6px 6px 0;background:#fffefdf5;color:#7a7581;font-size:12px;line-height:1.4;min-height:40px;}
.hct-chart-notes p{margin:0;line-height:1.4;}.hct-chart-notes b{color:#5e536b;font-weight:600;}
.hct-definition-table{height:auto;overflow:visible;border:1px solid var(--hct-line);border-radius:12px;background:#fffefd;}
.hct-definition-table table{width:100%;border-collapse:collapse;font-size:.87rem;}
.hct-definition-table th{position:sticky;top:0;background:#f0ecf5;text-align:left;color:#5c486e;}
.hct-definition-table td,.hct-definition-table th{padding:10px 12px;border-bottom:1px solid #eae5ee;vertical-align:top;line-height:1.65;}
.hct-definition-table td:first-child{font-weight:700;white-space:nowrap;}.hct-definition-table tbody tr:nth-child(even){background:#faf8fc;}
.hct-metric-table{border-radius:12px!important;border-color:#e2dce8!important;background:#fffefd;}
.hct-metric-table table{font-size:13px!important;font-variant-numeric:tabular-nums lining-nums;}
.hct-metric-table th,.hct-metric-table td{padding:8px 9px!important;}.hct-metric-table th{background:#f0ecf5!important;color:#59426f!important;}
.hct-conclusion{font-size:.9rem;line-height:1.7;font-weight:600;margin:6px 0;color:#443651;}
.st-key-chapter_2 [data-testid="stAlert"]{padding:8px 12px!important;border-radius:9px;}.st-key-chapter_2 [data-testid="stAlert"] p{font-size:12px;line-height:1.6;}
.st-key-chapter_journey{position:relative;z-index:2;padding:8px 14px!important;border:1px solid #dcd3e5;border-radius:10px;background:#fffdf9;box-shadow:0 2px 8px #29213904;}
.hct-journey-copy span{display:block;color:#97839d;font-size:10px;letter-spacing:.1em;line-height:1.6;}
.hct-journey-copy strong{display:block;color:#655174;font-size:13px;font-weight:500;line-height:1.6;}
.st-key-chapter_journey .stButton button{position:relative;z-index:3;pointer-events:auto;background:#f0eaf8;border-color:#ded2ed;color:#604080;min-height:40px;}
.hct-footer{position:fixed;bottom:0;left:var(--hct-sidebar);right:0;height:34px;display:flex;align-items:center;justify-content:center;border-top:1px solid #e4dfe8;background:#f8f7f5f5;color:#8b8390;font-size:11.5px;z-index:90;}
@media(prefers-reduced-motion:reduce){.hct-motion-media:not(.hct-gif-media){display:none!important;}.hct-reduced-motion-note{display:block;}[data-testid="stTabPanel"]{animation:none!important;}}
@media(min-height:1000px){.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{min-height:calc(100dvh - 450px);}}
@media(max-width:1100px){:root{--hct-sidebar:230px;}.block-container,[data-testid="stMainBlockContainer"]{padding:12px 16px 30px!important;}.hct-hero{width:90%;}.hct-hero h1{font-size:1.8rem!important;}.hct-hero p{font-size:13px;}.hct-kicker{gap:10px;}.hct-kicker span{padding-left:10px;}.st-key-hero_controls{width:90%!important;}[role="tab"]{padding:4px 10px!important;}}
@media(max-width:700px){.hct-footer{left:0;height:auto;min-height:34px;text-align:center;padding:4px 10px;}.st-key-hero_shell{height:auto;min-height:340px;padding:16px!important;}.st-key-hero_controls{position:relative!important;right:auto;bottom:auto;width:100%!important;margin-top:20px;}.hct-hero{width:100%;margin-top:70px;}.hct-hero h1{font-size:1.65rem!important;}.hct-kicker{display:block;}.hct-kicker span{display:block;margin-top:4px;border:0;padding:0;}.hct-folio{display:none;}.st-key-live_status{top:48px;left:24px;width:90%!important;text-align:left;}[role="tablist"]{justify-content:flex-start!important;overflow-x:auto;}[data-testid="stHorizontalBlock"]{flex-wrap:wrap;}.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{min-height:0;}[data-testid="stSidebarHeader"],[data-testid="stSidebarCollapseButton"]{display:flex!important;}}
</style>"""
