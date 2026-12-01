"""Shared editorial finance system: Merriweather, paper surfaces, measured hierarchy."""
CSS = r"""<style>
:root{--hct-gap:16px;--hct-font:'Be Vietnam Pro',Inter,'Segoe UI',sans-serif;--hct-ink:#293247;--hct-muted:#737786;--hct-purple:#7352a3;--hct-line:#e3dfe8;--hct-paper:#fffefd;--hct-radius:14px;--hct-shadow:0 4px 18px #29213908;--hct-sidebar:260px;}
html,body,p,label,button,input,textarea,h1,h2,h3,h4,table{font-family:var(--hct-font)!important;font-synthesis:none;font-optical-sizing:auto;}
html,body{font-size:14px;}[data-testid="stAppViewContainer"]{background:#f6f5f3;color:var(--hct-ink);}
[data-testid="stHeader"]{height:0!important;min-height:0!important;background:transparent!important;pointer-events:none!important;}[data-testid="stToolbar"]{display:none!important;}
[data-testid="stSidebarCollapsedControl"]{pointer-events:auto;}
.block-container,[data-testid="stMainBlockContainer"]{max-width:none;padding:12px 24px 0!important;}
[data-testid="stVerticalBlock"]{gap:var(--hct-gap);}[data-testid="stHorizontalBlock"]{gap:var(--hct-gap)!important;}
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
.hct-monogram img{display:block;width:100%;height:100%;object-fit:contain;padding:4px;box-sizing:border-box;}
.hct-brand small{display:block;font-size:12px;letter-spacing:.22em;line-height:2;color:#c4b9d0;}
.hct-brand-note{font-size:12px;line-height:1.6;color:#aaa0b8;padding:0 4px 24px;}
[data-testid="stSidebar"] .stMarkdown div:has(>.hct-brand){margin-bottom:0!important;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{font-size:12px;color:#a79eb3;letter-spacing:.02em;}
[data-testid="stSidebar"] .stButton button{width:100%;min-height:68px;justify-content:flex-start;text-align:left;padding:12px;background:transparent;color:#d7d0e1;border:1px solid transparent;border-radius:9px;box-shadow:none;}
[data-testid="stSidebar"] .stButton button p{font-size:14px;line-height:1.6;}
[data-testid="stSidebar"] .stButton button:hover{background:#342d44;border-color:#605070;color:#fff;}
[data-testid="stSidebar"] hr{border-color:#4b4158;margin:10px 0;}
[data-testid="stSidebar"] .stSelectbox [role="group"]{background:#342e43;color:#f9f6fc;border-color:#50435e;}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:13px;}
.hct-reduced-motion-note{display:none;font-size:12px;line-height:1.65;color:#c2b7ce;}
/* Editorial masthead and one real control row. */
.st-key-hero_shell{position:relative;isolation:isolate;flex-shrink:0;height:250px;min-height:250px;padding:20px 24px!important;border:1px solid var(--hct-line);border-radius:var(--hct-radius);background:#fffdf9;box-shadow:var(--hct-shadow);overflow:visible;}
.st-key-hero_shell:before{content:'';position:absolute;inset:0;z-index:-2;border-radius:inherit;background-size:cover;background-position:center 27%;transform:scaleX(-1);opacity:1;pointer-events:none;}
.st-key-hero_shell:after{content:'';position:absolute;inset:0;z-index:-1;border-radius:inherit;background:linear-gradient(90deg,#fff9f2f5 0%,#fff9f2de 37%,#fff9f240 66%,#fff9f210 100%);pointer-events:none;}
.st-key-hero_mode{position:relative!important;width:100%!important;min-height:40px;justify-content:center;}
.st-key-hero_mode [data-testid="stRadio"] p{font-size:14px;}
.st-key-live_status{position:relative!important;width:100%!important;height:40px!important;min-height:40px!important;justify-content:center!important;text-align:center;background:#fff8ed;border:1px solid #ded5e6;border-radius:22px;padding:2px 10px!important;box-sizing:border-box;}
.st-key-live_status,.st-key-live_status [data-testid="stVerticalBlock"]{gap:1px!important;}
.st-key-live_status [data-testid="stVerticalBlock"]{height:auto!important;}
.st-key-live_status [data-testid="stElementContainer"]{height:auto!important;min-height:16px!important;flex:0 0 auto!important;}
.st-key-live_status [data-testid="stCaptionContainer"] p{font-size:12px;line-height:1.25;margin:0;color:#574860;}
.hct-health-message{font-size:12px;line-height:1.25;color:#665671;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}.hct-health-message.warning{color:#b34b5d;font-weight:600;}
.hct-hero{position:relative;width:72%;margin-top:8px;pointer-events:none;}
.hct-kicker{display:flex;align-items:center;gap:18px;font-size:12px;font-weight:600;letter-spacing:.09em;color:#82768c;margin-bottom:10px;}
.hct-kicker span{padding-left:18px;border-left:1px solid #d9cedf;color:#7352a3;}
.hct-hero h1{font-size:clamp(30px,2.4vw,42px)!important;max-width:760px;line-height:1.32!important;}
.hct-hero p{font-size:14px;line-height:1.6;color:#514562;max-width:680px;margin:10px 0 0;}
.hct-hero .hct-brand-tagline{font-size:21px;line-height:1.4;font-weight:600;color:#60457e;margin-top:8px;}
.hct-hero-story{font-size:13px;line-height:1.5;color:#62566c;margin-top:8px;}
.hct-folio{position:absolute;right:32px;top:64px;font-size:6.5rem;line-height:1;font-weight:300;color:#5d477c13;letter-spacing:-.08em;pointer-events:none;}
.st-key-hero_controls{position:absolute!important;bottom:18px;left:24px;right:24px;width:auto!important;max-width:none;}
.st-key-hero_controls [data-testid="stHorizontalBlock"]{gap:10px!important;}
.st-key-hero_controls .stMarkdown div:has(>.hct-source-pill){margin-bottom:0!important;}
.st-key-hero_controls .hct-source-pill,.st-key-hero_controls button,.st-key-hero_controls .react-aria-ComboBox>[role="group"]{height:40px!important;min-height:40px!important;box-sizing:border-box;border-radius:22px!important;}
.hct-source-pill{display:flex;align-items:center;justify-content:center;gap:8px;background:#f0f6f2;border:1px solid #dbe7df;color:#406c53;font-size:12px;font-weight:600;white-space:nowrap;}
.hct-source-pill.mock{background:#fff5e3;border-color:#eddfc2;color:#866628;}.hct-source-pill.unknown{background:#f3f0f5;border-color:#e2dae8;color:#7e728b;}
.hct-source-dot{display:block;width:6px;height:6px;border-radius:50%;background:#4d9270;flex-shrink:0;}.hct-source-pill.mock .hct-source-dot{background:#b78c35;}.hct-source-pill.unknown .hct-source-dot{background:#9c90a9;}
/* A quiet, bounded workspace. Data surfaces are opaque. */
.st-key-chapter_content{position:relative;isolation:isolate;border:1px solid var(--hct-line);border-radius:var(--hct-radius);padding:10px!important;background:linear-gradient(125deg,#eae1f5,#fff1dd);min-height:0;box-shadow:var(--hct-shadow);}
.st-key-motion_mount{position:absolute!important;inset:0;z-index:-1;pointer-events:none;overflow:hidden;border-radius:var(--hct-radius);width:100%!important;height:100%!important;}
.st-key-motion_mount [data-testid="stHtml"],.hct-motion-layer{position:absolute;inset:0;pointer-events:none;}
.st-key-motion_mount>[data-testid="stElementContainer"]{position:absolute!important;inset:0;height:100%!important;}
.st-key-motion_mount [data-testid="stElementContainer"],.st-key-motion_mount [data-testid="stHtml"]{height:100%!important;width:100%!important;}
.hct-motion-layer{background:linear-gradient(125deg,#e8dbf5,#fff0da);}.hct-motion-media{position:absolute;width:100%;height:100%;object-fit:cover;object-position:center;opacity:.7;pointer-events:none;}
.hct-gif-media{left:0;transform:scale(1.08);}.hct-gif-picture{display:contents;}
.hct-motion-overlay{position:absolute;inset:0;background:#fff9f266;pointer-events:none;}
.st-key-chapter_content [data-testid="stCaptionContainer"] p{color:#51465e;background:#fffefdcf;border-radius:6px;padding:3px 6px;}
.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{position:relative;min-height:0;}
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
[data-testid="stPlotlyChart"]{background:#fffdf5e6;backdrop-filter:blur(8px);border:1px solid #e2dce8;border-radius:12px;box-shadow:0 3px 12px #29213906;overflow:hidden;}
.st-key-plot_frame_score_distribution{height:clamp(250px,calc(100dvh - 650px),430px)!important;min-height:clamp(250px,calc(100dvh - 650px),430px)!important;flex:none!important;}
.st-key-plot_frame_symbol_comparison{height:clamp(230px,calc(100dvh - 670px),410px)!important;min-height:clamp(230px,calc(100dvh - 670px),410px)!important;flex:none!important;}
.st-key-plot_frame_symbol_story{height:clamp(290px,calc(100dvh - 610px),470px)!important;min-height:clamp(290px,calc(100dvh - 610px),470px)!important;flex:none!important;}
.st-key-plot_frame_group_auc,.st-key-plot_frame_paired_auc,.st-key-plot_frame_sensitivity_chart{height:clamp(250px,calc(100dvh - 650px),320px)!important;min-height:clamp(250px,calc(100dvh - 650px),320px)!important;flex:none!important;}
[data-testid="stDataFrame"]{background:#fffefd;border:1px solid #e2dce8;border-radius:12px;box-shadow:0 3px 12px #29213908;}
[data-testid="stMetric"]{padding:9px 12px;border:1px solid #e2dce8;border-top:3px solid #9c7cbf;border-radius:10px;background:linear-gradient(135deg,#fffdf9,#eadcfc);box-shadow:0 2px 8px #29213904;}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"]{border-top-color:#c48a61;background:linear-gradient(135deg,#fffdf9,#fce2cf);}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"]{border-top-color:#79a193;background:linear-gradient(135deg,#fffdf9,#e0eee5);}
.st-key-overview_metrics [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"]{border-top-color:#c5808a;background:linear-gradient(135deg,#fffdf9,#f8dfe8);}
[data-testid="stMetricValue"]{font-size:1.9rem;font-weight:600;line-height:1.2;letter-spacing:-.03em;font-variant-numeric:tabular-nums lining-nums;}
[data-testid="stMetricLabel"] p{font-size:14px!important;color:#514562;white-space:normal;}
.st-key-overview_filters{min-height:0!important;justify-content:flex-start!important;padding:14px!important;border:1px solid #e2dce8;border-radius:12px;background:#fffefd;}
.hct-chart-notes,.hct-table-notes{margin-top:0;margin-bottom:12px;padding:12px;border-left:2px solid #ceb9e3;border-radius:0 6px 6px 0;background:#fffefdf5;color:#62586e;font-size:12.5px;line-height:1.5;min-height:84px;box-sizing:border-box;}
.hct-chart-notes p,.hct-table-notes p{margin:0;line-height:1.5;font-size:12.5px;}.hct-chart-notes b,.hct-table-notes b{color:#5e536b;font-weight:600;}
.hct-definition-table{height:238px;overflow:auto;border:1px solid var(--hct-line);border-radius:12px;background:#fffefd;}
.hct-definition-table table{width:100%;border-collapse:collapse;font-size:14px;}
.hct-definition-table th{position:sticky;top:0;background:#f0ecf5;text-align:left;color:#5c486e;}
.hct-definition-table td,.hct-definition-table th{padding:10px 12px;border-bottom:1px solid #eae5ee;vertical-align:top;line-height:1.65;}
.hct-definition-table td:first-child{font-weight:700;white-space:nowrap;}.hct-definition-table tbody tr:nth-child(even){background:#faf8fc;}
.hct-metric-table{border-radius:12px!important;border-color:#e2dce8!important;background:#fffefd;}
.hct-metric-table table{font-size:14px!important;font-variant-numeric:tabular-nums lining-nums;}
.hct-metric-table th,.hct-metric-table td{padding:5px 9px!important;}.hct-metric-table th{background:#f0ecf5!important;color:#59426f!important;}
.hct-conclusion{font-size:16px;line-height:1.5;font-weight:600;margin:6px 0;color:#443651;}
.st-key-chapter_2 [data-testid="stAlert"]{padding:8px 12px!important;border-radius:9px;}.st-key-chapter_2 [data-testid="stAlert"] p{font-size:12px;line-height:1.6;}
.st-key-chapter_journey{position:relative;z-index:2;padding:8px 14px!important;border:1px solid #dcd3e5;border-radius:10px;background:#fffdf9;box-shadow:0 2px 8px #29213904;}
.hct-journey-copy span{display:block;color:#97839d;font-size:12px;letter-spacing:.1em;line-height:1.6;}
.hct-journey-copy strong{display:block;color:#655174;font-size:14px;font-weight:500;line-height:1.6;}
.st-key-chapter_journey .stButton button{position:relative;z-index:3;pointer-events:auto;background:#f0eaf8;border-color:#ded2ed;color:#604080;min-height:40px;}
.hct-footer{position:relative;margin:0;padding:5px 12px;min-height:28px;display:flex;align-items:center;justify-content:center;border-top:1px solid #e4dfe8;background:#f8f7f5f5;color:#62566c;font-size:12px;z-index:90;}
@media(prefers-reduced-motion:reduce){.hct-motion-media:not(.hct-gif-media){display:none!important;}.hct-reduced-motion-note{display:block;}[data-testid="stTabPanel"]{animation:none!important;}}

@media(max-width:1100px){:root{--hct-sidebar:230px;}.block-container,[data-testid="stMainBlockContainer"]{padding:12px 16px 30px!important;}.hct-hero{width:90%;}.hct-hero h1{font-size:1.8rem!important;}.hct-hero p{font-size:13px;}.hct-kicker{gap:10px;}.hct-kicker span{padding-left:10px;}.st-key-hero_controls{width:90%!important;}[role="tab"]{padding:4px 10px!important;}}
@media(max-width:700px){.hct-footer{left:0;height:auto;min-height:34px;text-align:center;padding:4px 10px;}.st-key-hero_shell{height:auto;min-height:340px;padding:16px!important;}.st-key-hero_controls{position:relative!important;left:auto;right:auto;bottom:auto;width:100%!important;margin-top:20px;}.hct-hero{width:100%;margin-top:0;}.hct-hero h1{font-size:1.65rem!important;}.hct-kicker{display:block;}.hct-kicker span{display:block;margin-top:4px;border:0;padding:0;}.hct-folio{display:none;}.st-key-live_status{top:auto;left:auto;width:100%!important;text-align:left;}[role="tablist"]{justify-content:flex-start!important;overflow-x:auto;}[data-testid="stHorizontalBlock"]{flex-wrap:wrap;}.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2{min-height:0;}[data-testid="stSidebarHeader"],[data-testid="stSidebarCollapseButton"]{display:flex!important;}}
.hct-summary{padding:6px 10px;background:#fffdf7e6;border-left:3px solid #9160bf;border-radius:7px;color:#453653;font-size:14px;line-height:1.5;}
.st-key-chapter_journey{margin-top:0;}
.st-key-chapter_content>[data-testid="stLayoutWrapper"]:has(>.st-key-motion_mount){position:absolute!important;inset:0;pointer-events:none;}
.st-key-chapter_content>[data-testid="stLayoutWrapper"]:has(.st-key-chapter_journey){margin-top:8px!important;flex-shrink:0;}
[data-testid="stWidgetLabel"] p,.stButton button p,.stDownloadButton button p{font-size:14px;}

[data-testid="stElementContainer"]:has(.hct-chart-notes),[data-testid="stElementContainer"]:has(.hct-table-notes){height:auto!important;min-height:max-content!important;flex:0 0 auto!important;}
[class*="st-key-download_"]{min-height:40px;position:relative;flex-shrink:0;}
.st-key-chapter_content [data-testid="stColumn"]>[data-testid="stVerticalBlock"]{height:auto!important;gap:var(--hct-gap);}
.st-key-glossary_content{gap:24px!important;padding:24px;background:#fffdf5ed;border:1px solid var(--hct-line);border-radius:var(--hct-radius);}
.st-key-quality_content{gap:var(--hct-gap)!important;padding-top:16px;}
.st-key-glossary_content [role="tabpanel"]{padding-top:20px!important;}
.st-key-glossary_content [role="tab"]{padding:8px!important;}
.st-key-glossary_content [role="tab"] p{font-size:13px!important;}
[class*="st-key-glossary_step_"]{min-height:190px;padding:20px!important;background:linear-gradient(135deg,#f4edfbe8,#fff9eef2);border-radius:var(--hct-radius);}
.st-key-glossary_hours,.st-key-glossary_slots{min-height:230px;padding:20px!important;border-radius:var(--hct-radius);background:#fffdfa;}
.hct-glossary-slots{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;}
.hct-glossary-slots span{padding:8px;text-align:center;border:1px solid #dfd2ec;border-radius:8px;background:#f0e9f8;color:#62467f;font-weight:600;}
@media(max-width:1100px){.st-key-glossary_content [role="tab"]{white-space:normal;}.st-key-glossary_content [role="tab"] p{font-size:12px!important;}.hct-glossary-slots{grid-template-columns:repeat(3,minmax(0,1fr));}}
.hct-glossary-table,.hct-unscored-list{border:1px solid var(--hct-line);border-radius:var(--hct-radius);background:#fffdfa;overflow:visible;}
.hct-glossary-table table,.hct-unscored-list table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:14px;}
.hct-glossary-table th,.hct-unscored-list th{background:#eee5f6;text-align:left;font-weight:700;}
.hct-glossary-table td,.hct-glossary-table th,.hct-unscored-list td,.hct-unscored-list th{padding:12px;line-height:1.6;vertical-align:top;border-bottom:1px solid #e7deed;overflow-wrap:anywhere;}
.hct-glossary-table th:first-child{width:23%;}.hct-glossary-table th:last-child{width:32%;}
.hct-glossary-table td:first-child{font-weight:600;}.hct-glossary-table tr:nth-child(even),.hct-unscored-list tr:nth-child(even){background:#f8f4fc;}
.hct-unscored-list th:first-child{width:100px;}.hct-unscored-list.long{max-height:360px;overflow:auto;}
.st-key-quality_content h3,.st-key-glossary_content h3{font-size:20px!important;margin:8px 0 0!important;padding:0!important;}
.st-key-chapter_journey{border-radius:var(--hct-radius);padding:16px!important;}
.st-key-transport_bar{position:relative;height:72px;min-height:72px;flex-shrink:0;box-sizing:border-box;padding:12px 16px!important;border:1px solid #ddd2e7;border-radius:var(--hct-radius);background:#fffdf4d9;backdrop-filter:blur(16px);box-shadow:var(--hct-shadow);justify-content:center!important;}
.st-key-transport_clock,.st-key-transport_bar>[data-testid="stLayoutWrapper"]:has(>.st-key-transport_clock){position:absolute!important;inset:0;pointer-events:none;height:0!important;}
.st-key-transport_bar [data-testid="stHorizontalBlock"]{gap:8px!important;align-items:center!important;}
.st-key-transport_bar button{height:44px;min-height:44px;font-weight:600;white-space:nowrap;}
.st-key-transport_bar .st-key-play button{background:#7352a3;color:white;border-color:#7352a3;}
.st-key-transport_bar .st-key-play kbd{display:none!important;}
.st-key-transport_bar .st-key-play [data-has-shortcut]{display:flex!important;justify-content:center;overflow:visible!important;}
.st-key-transport_bar .st-key-play p{white-space:nowrap;overflow:visible!important;text-overflow:clip!important;}
.st-key-transport_bar [data-testid="stSelectSlider"]{padding:6px 8px 0;}
.st-key-transport_bar .react-aria-ComboBox>[role="group"]{height:40px!important;min-height:40px!important;}
.hct-transport-state{font-size:12px;font-weight:600;text-align:center;color:#6c557e;white-space:nowrap;}
.hct-transport-live{display:inline-flex;align-items:center;height:42px;padding:0 18px;border:1px solid #d4e3da;border-radius:24px;background:#eef6f0;color:#3f7053;font-size:14px;font-weight:600;}
.hct-transport-fixed{position:absolute;bottom:2px;left:16px;right:16px;text-align:center;color:#766984;font-size:11.5px;line-height:16px;}
.st-key-transport_bar [data-testid="stElementContainer"]:has(.hct-transport-fixed){position:absolute!important;bottom:2px;left:0;right:0;height:16px!important;pointer-events:none;}
.st-key-transport_bar:has(.hct-transport-fixed) [data-testid="stHorizontalBlock"]{opacity:.55;transform:translateY(-7px);}
@media(max-width:1000px){.st-key-transport_bar{height:auto;min-height:72px;}.st-key-transport_bar [data-testid="stHorizontalBlock"]{flex-wrap:wrap;}.st-key-transport_bar [data-testid="stColumn"]{min-width:52px!important;}}
.st-key-hero_shell>[data-testid="stLayoutWrapper"]:has(>.st-key-hero_mode){position:absolute!important;right:clamp(280px,24%,420px);top:12px;width:280px!important;z-index:5;}
.st-key-hero_mode{min-height:40px!important;}
.st-key-hero_mode button{height:40px!important;min-height:40px!important;border-color:#d5c7e3!important;background:#fffcf7;color:#60457f;}
.st-key-hero_mode button[aria-checked="true"]{background:#7352a3!important;color:#fff!important;font-weight:700;}
.st-key-hero_controls:not(:has(.st-key-live_status)){left:auto!important;width:min(820px,calc(100% - 48px))!important;}
.st-key-transport_live_row{gap:0!important;width:100%;}
.st-key-transport_bar:has(.st-key-transport_live_row){height:auto;min-height:72px;}
.st-key-transport_live_row .hct-transport-live,.hct-collector-badge{height:44px;min-height:44px;box-sizing:border-box;display:flex;align-items:center;justify-content:center;padding:0 10px;font-size:12px;white-space:nowrap;border-radius:12px;}
.st-key-transport_live_row [data-testid="stMarkdownContainer"]:has(.hct-transport-live),.st-key-transport_live_row [data-testid="stMarkdownContainer"]:has(.hct-collector-badge){margin-bottom:0!important;}
.st-key-hero_controls [data-testid="stColumn"]{position:relative;}
.st-key-hero_controls [data-testid="stElementContainer"]:has(.hct-live-date-info){position:absolute!important;right:40px;top:0;height:40px!important;width:18px!important;}
.hct-live-date-info{display:flex;align-items:center;justify-content:center;height:40px;color:#7352a3;cursor:help;font-size:14px;}
.hct-collector-badge{border:1px solid #d9d2e2;background:#f4f0f8;color:#665a75;font-weight:600;}
.hct-collector-badge.running{background:#eff6ef;border-color:#d2e2d5;color:#3e7254;}.hct-collector-badge.error{background:#fff2dd;border-color:#ead7b0;color:#94602c;}
.st-key-transport_live_row [data-testid="stCaptionContainer"] p{font-size:12px;line-height:1.4;margin:0;color:#6b5d73;}
.st-key-transport_bar:has(.hct-transport-fixed):has(.hct-transport-live) [data-testid="stHorizontalBlock"]{opacity:1;}
.hct-live-warning{padding:10px 16px;border:1px solid #ebd8b5;border-radius:var(--hct-radius);background:#fff4df;color:#8d6131;font-size:13px;}
@media(max-width:1100px){.st-key-hero_shell>[data-testid="stLayoutWrapper"]:has(>.st-key-hero_mode){right:24px;}}
@media(max-width:900px){.st-key-hero_shell>[data-testid="stLayoutWrapper"]:has(>.st-key-hero_mode){width:240px!important;}.hct-kicker{max-width:55%;}.st-key-transport_bar:has(.st-key-transport_live_row){height:auto;}}
/* Keep the two original animals at the edges; reserve the quiet centre for text. */
.st-key-hero_shell{height:clamp(300px,21vw,405px)!important;min-height:clamp(300px,21vw,405px)!important;}
.st-key-hero_shell:before{transform:none;background-size:100% auto;background-position:center 22%;background-repeat:no-repeat;}
.st-key-hero_shell:after{background:linear-gradient(90deg,#fff9f210 0%,#fff9f225 19%,#fff9f2c9 38%,#fff9f2d9 50%,#fff9f2c9 62%,#fff9f225 81%,#fff9f210 100%);}
.hct-hero{width:58%;margin:88px auto 0;text-align:center;}
.hct-kicker{justify-content:center;max-width:none;}
.hct-hero h1,.hct-hero p{margin-left:auto!important;margin-right:auto!important;}
.st-key-hero_controls,.st-key-hero_controls:not(:has(.st-key-live_status)){top:14px;bottom:auto;left:24px!important;right:24px!important;width:auto!important;}
.st-key-hero_shell>[data-testid="stLayoutWrapper"]:has(>.st-key-hero_mode){right:24px;top:62px;width:225px!important;}
.hct-hero h1{font-size:clamp(46px,4vw,72px)!important;line-height:1.15!important;}
.hct-hero .hct-brand-tagline{font-size:clamp(22px,1.7vw,30px);}
.st-key-hero_mode{min-height:30px!important;}
.st-key-hero_mode [data-testid="stButtonGroup"]{gap:12px;justify-content:flex-end;}
.st-key-hero_mode button,.st-key-hero_mode button[aria-checked="true"]{height:30px!important;min-height:30px!important;border:0!important;border-radius:18px!important;background:#fffaf0e8!important;color:#534269!important;padding:3px 9px!important;box-shadow:none!important;gap:6px;}
.st-key-hero_mode button:before{content:'';display:block;flex:0 0 12px;width:12px;height:12px;border:1.5px solid #80679e;border-radius:50%;box-sizing:border-box;background:#fffdf9;}
.st-key-hero_mode button[aria-checked="true"]:before{background:#7352a3;box-shadow:inset 0 0 0 2px #fffdf9;}
.st-key-hero_mode button p{font-size:12px!important;white-space:nowrap;}
.st-key-hero_mode button:focus-visible{outline:2px solid #7352a3!important;outline-offset:2px;}
@media(max-width:900px){.hct-hero{width:68%;}.st-key-hero_shell:before{background-size:auto 100%;background-position:center;}.hct-kicker{max-width:none;font-size:10px;}.hct-hero-story{font-size:12px;}}
@media(max-width:700px){.st-key-hero_shell{height:auto!important;min-height:400px!important;}.hct-hero{width:100%;margin-top:100px;}.st-key-hero_shell:after{background:#fff9f2a8;}.st-key-hero_shell>[data-testid="stLayoutWrapper"]:has(>.st-key-hero_mode){right:12px;top:70px;}.st-key-hero_controls,.st-key-hero_controls:not(:has(.st-key-live_status)){position:relative!important;top:auto;left:auto!important;right:auto!important;bottom:auto;width:100%!important;margin-top:16px;}}
</style>"""
