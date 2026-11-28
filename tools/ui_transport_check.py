"""Headless shared transport QA. Collector is inert; SQLite remains read-only."""
import json
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from playwright.sync_api import sync_playwright
from hct.app.main import CHAPTER_LABELS,SUBTABS,TABS
from hct.app.strings_vi import TEXT


def settled(page):
    page.wait_for_timeout(350)
    page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
    page.mouse.move(5,5);page.wait_for_timeout(350)


def main(port=8524):
    folder=ROOT/'out/ui_check/transport';folder.mkdir(parents=True,exist_ok=True)
    app=folder/'app.py'
    app.write_text('import sys\nfrom pathlib import Path\n'+
        'sys.path.insert(0,'+repr(str(ROOT))+')\n'+
        'from hct.app import main,modes,background,collector_panel\n'+
        'from hct.timeutil import parse_ts\n'+
        'background.STATIC_DIR=Path(__file__).parent/"static"\n'+
        'main.now_vietnam=modes.now_vietnam=lambda:parse_ts("2026-11-23 14:45:30")\n'+
        'class Offline:\n'+
        ' def status(self):return dict(state="Offline QA",reason="Offline QA",can_start=False,can_stop=False,message="")\n'+
        ' def start(self):raise AssertionError("Offline QA")\n'+
        ' def stop(self):raise AssertionError("Offline QA")\n'+
        'collector_panel.Controller=Offline\nmain.main()\n',encoding='utf-8')
    process=subprocess.Popen([sys.executable,'-X','utf8','-m','streamlit','run',str(app),'--server.port',str(port),'--server.headless','true','--server.fileWatcherType','none'],cwd=ROOT,
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0)
    rows=[]
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(channel='msedge',headless=True)
            for width,height in ((1440,900),(1920,1080)):
                page=browser.new_page(viewport={'width':width,'height':height})
                for attempt in range(30):
                    try: page.goto(f'http://localhost:{port}');break
                    except Exception:
                        if attempt==29: raise
                        time.sleep(.3)
                page.locator('.hct-footer').wait_for(timeout=90000);settled(page)
                def photo(name):
                    page.evaluate('document.querySelector("[data-testid=stMain]").scrollTop=0');settled(page)
                    file=f'{width}x{height}_{name}.png';page.screenshot(path=str(folder/file))
                    geometry=page.evaluate('''()=>{
                    const r=s=>document.querySelector(s).getBoundingClientRect(),bar=r('.st-key-transport_bar'),hero=r('.st-key-hero_shell');
                    let tabs=Array.from(document.querySelectorAll('[role=tablist]')).find(e=>e.getBoundingClientRect().height>0),main=document.querySelector('[data-testid=stMain]');
                    return {height:bar.height,width:bar.width,heroWidth:hero.width,left:bar.left-hero.left,gap:bar.top-hero.bottom,tabGap:tabs?tabs.getBoundingClientRect().top-bar.bottom:null,overflow:document.documentElement.scrollWidth>innerWidth+1,scroll:main.scrollHeight-main.clientHeight};}''')
                    errors=page.locator('[data-testid=stException]').all_text_contents()
                    rows.append(dict(file=file,errors=errors,**geometry))
                    assert not errors and not geometry['overflow'] and 64<=geometry['height']<=73 and abs(geometry['left'])<1 and abs(geometry['width']-geometry['heroWidth'])<1 and geometry['tabGap']>=0,rows[-1]
                    if geometry['scroll']>0:
                        page.evaluate('document.querySelector("[data-testid=stMain]").scrollTop=1e7');page.wait_for_timeout(150)
                        page.screenshot(path=str(folder/(file[:-4]+'_bottom.png')))
                        page.evaluate('document.querySelector("[data-testid=stMain]").scrollTop=0')
                for index,chapter in enumerate(TABS):
                    page.get_by_role('button',name=CHAPTER_LABELS[index],exact=True).click();settled(page)
                    for subindex,sub in enumerate(SUBTABS[chapter]):
                        page.get_by_role('tab',name=sub,exact=True).click();settled(page)
                        photo(f'chapter{index+1}_tab{subindex+1}')
                page.get_by_role('button',name=CHAPTER_LABELS[0],exact=True).click();settled(page)
                page.get_by_role('tab',name=SUBTABS[TABS[0]][0],exact=True).click();settled(page)
                page.locator('.st-key-transport_bar input[type=range]').focus();page.keyboard.press('Home');settled(page)
                page.locator('.st-key-transport_bar input[type=range]').evaluate('e=>e.blur()')
                page.keyboard.press('Control+Space');settled(page)
                assert 'Dừng' in page.locator('.st-key-play').inner_text()
                photo('replay_playing')
                page.keyboard.press('Control+Space');settled(page)
                assert 'Phát' in page.locator('.st-key-play').inner_text()
                page.get_by_role('button',name='▶ Phát',exact=True).click();settled(page)
                page.get_by_role('button',name='⏸ Dừng',exact=True).click();settled(page)
                page.locator('.st-key-transport_bar input[type=range]').focus();page.keyboard.press('End');settled(page)
                assert page.get_by_role('button',name='▶ Phát lại từ đầu',exact=True).is_visible()
                photo('replay_end')
                page.get_by_text(TEXT['live_mode'],exact=True).click();settled(page)
                assert page.locator('.st-key-transport_bar input[type=range]').count()==0
                photo('live')
                page.get_by_role('button',name='Tạm dừng cập nhật',exact=True).click();settled(page)
                assert page.get_by_role('button',name='Tiếp tục cập nhật',exact=True).is_visible()
                photo('live_paused')
                page.close()
            browser.close()
    finally:
        process.terminate()
        try: process.wait(timeout=10)
        except subprocess.TimeoutExpired: process.kill();process.wait()
        (folder/'checks.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
        (folder/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Shared transport QA</title><style>body{font:16px Segoe UI;background:#f6f2fb;margin:24px}img{max-width:100%}</style>'+''.join('<h2>'+r['file']+'</h2><img loading="lazy" src="'+r['file']+'">' for r in rows),encoding='utf-8')
    print(f'{len(rows)} headless states passed',flush=True)


if __name__=='__main__': main()
