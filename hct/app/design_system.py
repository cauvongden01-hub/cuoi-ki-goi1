"""Compact layout; long tables scroll internally, never clip the page."""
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
</style>"""
