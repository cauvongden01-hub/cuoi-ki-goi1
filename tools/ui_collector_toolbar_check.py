"""Headless collector presentation using an inert status double, never real keys."""
import json
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from playwright.sync_api import sync_playwright
from hct.app.strings_vi import TEXT


def settle(page):
    page.wait_for_timeout(400)
    page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
    page.evaluate('document.activeElement?.blur()');page.mouse.move(5,5);page.wait_for_timeout(400)


def check(port=8528):
    folder=ROOT/'out/ui_check/collector_toolbar';folder.mkdir(parents=True,exist_ok=True)
    app=folder/'app.py'
    code='''import sys
from pathlib import Path
sys.path.insert(0,ROOT_PLACEHOLDER)
import streamlit as st
from hct.app import main,modes,background,collector_panel
from hct.app.collector_control import MISSING,OUTSIDE,EXTERNAL,FAILURE
from hct.timeutil import parse_ts
background.STATIC_DIR=Path(__file__).parent/'static'
case=st.query_params.get('qa','stopped')
main.now_vietnam=modes.now_vietnam=lambda:parse_ts('2026-11-28 '+('15:01:00' if case=='outside' else '10:00:00'))
class Fake:
 def status(self):
  state=st.session_state.get('qa_state',case)
  reasons={'outside':OUTSIDE,'missing':MISSING,'external':EXTERNAL}
  return dict(state='Đang chạy' if state in ('running','external') else 'Lỗi' if state=='error' else 'Đã dừng',
   reason=reasons.get(state),can_start=state in ('stopped','error'),can_stop=state=='running',message=FAILURE if state=='error' else '')
 def start(self): st.session_state['qa_state']='running'
 def stop(self): st.session_state['qa_state']='stopped'
collector_panel.Controller=Fake
main.main()
'''.replace('ROOT_PLACEHOLDER',repr(str(ROOT)))
    app.write_text(code,encoding='utf-8')
    process=subprocess.Popen([sys.executable,'-X','utf8','-m','streamlit','run',str(app),'--server.port',str(port),'--server.headless','true','--server.fileWatcherType','none'],cwd=ROOT,
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0)
    rows=[]
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(channel='msedge',headless=True)
            for width,height in ((1440,900),(1920,1080)):
                for case in ('replay','stopped','running','outside','missing','external','error'):
                    page=browser.new_page(viewport={'width':width,'height':height})
                    for attempt in range(30):
                        try: page.goto(f'http://localhost:{port}/?qa='+case);break
                        except Exception:
                            if attempt==29: raise
                            time.sleep(.3)
                    page.locator('.hct-footer').wait_for(timeout=90000);settle(page)
                    if case!='replay':
                        page.get_by_role('radio',name=TEXT['live_mode'],exact=True).click();settle(page)
                    geometry=page.evaluate('''()=>{
                     const r=e=>e.getBoundingClientRect(),hero=document.querySelector('.st-key-hero_shell'),mode=document.querySelector('.st-key-hero_mode'),date=document.querySelector('.st-key-session_day');
                     let live=document.querySelector('.hct-transport-live'),badge=document.querySelector('.hct-collector-badge'),start=document.querySelector('.st-key-collector_start button'),stop=document.querySelector('.st-key-collector_stop button'),pause=document.querySelector('.st-key-live_pause button');
                     let controls=[live,badge,start,stop,pause].filter(Boolean).map(r);
                     return {modeSeparate:r(mode).bottom<r(date).top,insideHero:r(mode).right<=r(hero).right,live:!!live,
                      aligned:!controls.length||Math.max(...controls.map(x=>x.y))-Math.min(...controls.map(x=>x.y))<1,
                      equalHeight:!controls.length||Math.max(...controls.map(x=>x.height))-Math.min(...controls.map(x=>x.height))<1,
                      buttonsFit:[start,stop,pause].filter(Boolean).every(e=>e.querySelector('p').scrollWidth<=e.clientWidth),
                      sidebarControls:document.querySelectorAll('[data-testid=stSidebar] .st-key-collector_start,[data-testid=stSidebar] .st-key-collector_stop').length,
                      liveCopies:Array.from(document.querySelectorAll('[role=status]')).filter(e=>e.textContent.includes('Trực tiếp, cập nhật lúc')).length,
                      overflow:document.documentElement.scrollWidth>innerWidth+1};}''')
                    errors=page.locator('[data-testid=stException]').all_text_contents()
                    file=f'{width}x{height}_{case}.png'
                    page.screenshot(path=str(folder/file))
                    row=dict(file=file,case=case,errors=errors,**geometry);rows.append(row);print(json.dumps(row),flush=True)
                    assert not errors and not geometry['overflow'] and geometry['modeSeparate'] and geometry['insideHero'] and geometry['aligned'] and geometry['equalHeight'] and geometry['buttonsFit'] and not geometry['sidebarControls'],row
                    if case=='replay':
                        assert not geometry['live'] and page.locator('.st-key-collector_start').count()==0
                    else:
                        assert geometry['liveCopies']==1
                        start=page.get_by_role('button',name='Bật',exact=True);stop=page.get_by_role('button',name='Tắt',exact=True)
                        assert not(start.is_enabled() and stop.is_enabled())
                        assert start.is_enabled()==(case in ('stopped','error')) and stop.is_enabled()==(case=='running')
                        assert page.locator('.hct-live-date-info').is_visible()
                        assert page.locator('.hct-live-date-info').get_attribute('title')=='Chế độ Trực tiếp luôn xem hôm nay'
                    if case=='stopped':
                        start.click();settle(page)
                        assert page.get_by_role('button',name='Tắt',exact=True).is_enabled()
                        page.get_by_role('button',name='Tắt',exact=True).click();settle(page)
                        assert page.get_by_role('button',name='Bật',exact=True).is_enabled()
                    page.close()
            browser.close()
    finally:
        process.terminate()
        try: process.wait(timeout=10)
        except subprocess.TimeoutExpired: process.kill();process.wait()
        (folder/'checks.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
        (folder/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Collector toolbar QA</title><style>body{font:16px Segoe UI;background:#f6f2fb;margin:24px}img{max-width:100%}</style>'+''.join('<h2>'+r['file']+'</h2><img loading="lazy" src="'+r['file']+'">' for r in rows),encoding='utf-8')
    print(f'{len(rows)} headless states passed',flush=True)


if __name__=='__main__': check()
