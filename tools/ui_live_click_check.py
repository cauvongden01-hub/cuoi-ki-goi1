"""Real mouse regression: transparent Streamlit header must not block mode radio.

Uses an empty temporary DB and an inert collector double. Never opens dotenv,
launches a real collector, or reads the user's DB. Requires dev-only Playwright.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from hct.db import init_db
from hct.app.strings_vi import TEXT
from playwright.sync_api import sync_playwright


def check(port=8515):
    out=ROOT/'out/ui_check/live_click';out.mkdir(parents=True,exist_ok=True)
    checks=[]
    with tempfile.TemporaryDirectory(prefix='hct-click-') as temp:
        folder=Path(temp);db=init_db(folder/'empty.db');(folder/'static').mkdir()
        app=folder/'app.py'
        app.write_text('import sys,os\nfrom pathlib import Path\n'
            +'sys.path.insert(0,'+repr(str(ROOT))+')\n'
            +'os.environ["HCT_DB"]='+repr(str(db))+'\n'
            +'from hct.app import collector_panel,theme,background\n'
            +'theme.STATIC_DIR=background.STATIC_DIR=Path(__file__).parent/"static"\n'
            +'class Disabled:\n'
            +' def status(self): return dict(state="Offline QA",reason="Offline QA",can_start=False,can_stop=False,message="")\n'
            +' def start(self): raise AssertionError("Collector disabled in QA")\n'
            +' def stop(self): raise AssertionError("Collector disabled in QA")\n'
            +'collector_panel.Controller=Disabled\n'
            +'from hct.app.main import main\nmain()\n',encoding='utf-8')
        process=subprocess.Popen([sys.executable,'-X','utf8','-m','streamlit','run',str(app),
            '--server.port',str(port),'--server.headless','true'],cwd=ROOT,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0)
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(channel='msedge',headless=True)
                try:
                    for width,height in ((1440,900),(1920,1080)):
                        page=browser.new_page(viewport={'width':width,'height':height})
                        for attempt in range(30):
                            if process.poll() is not None: raise RuntimeError('QA server exited')
                            try:
                                page.goto(f'http://localhost:{port}');break
                            except Exception:
                                if attempt==29: raise
                                time.sleep(.3)
                        page.locator('.hct-footer').wait_for(timeout=60000)
                        page.evaluate('document.fonts.ready')
                        # No force=True: an overlay must fail this test.
                        page.get_by_text(TEXT['live_mode'],exact=True).click(timeout=5000)
                        page.locator('.st-key-collector_start').wait_for(timeout=30000)
                        page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"')
                        page.wait_for_timeout(400)
                        assert page.get_by_role('radio',name=TEXT['live_mode'],exact=True).get_attribute('aria-checked')=='true'
                        assert page.locator('.st-key-session_day [role=combobox]').is_disabled()
                        health=page.locator('.hct-transport-live').bounding_box()
                        message=page.locator('[data-testid=stAlert]:visible').filter(has_text=TEXT['live_empty']).bounding_box()
                        assert message['y']>=health['y']+health['height']-1, 'Live status lines overlap'
                        page.screenshot(path=str(out/f'after_{width}_live.png'),full_page=True)
                        page.get_by_text(TEXT['replay_mode'],exact=True).click(timeout=5000)
                        page.locator('.st-key-collector_start').wait_for(state='detached',timeout=30000)
                        page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"')
                        page.wait_for_timeout(400)
                        assert page.get_by_role('radio',name=TEXT['replay_mode'],exact=True).get_attribute('aria-checked')=='true'
                        assert not page.locator('[data-testid=stException]').count()
                        checks.append(dict(width=width,height=height,live_click=True,replay_click=True))
                        page.screenshot(path=str(out/f'after_{width}_replay.png'),full_page=True)
                        page.close()
                finally:
                    browser.close()
        finally:
            process.terminate()
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired: process.kill();process.wait(timeout=5)
    (out/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print(json.dumps(checks))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8515)
    check(parser.parse_args().port)
