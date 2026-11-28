"""Headless narrative-frame QA; screenshots never enlarge the viewport."""
import argparse,html,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from hct.app.main import CHAPTER_LABELS,SUBTABS,TABS


def settled(page):
    page.wait_for_timeout(1000)
    page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
    page.wait_for_timeout(300)


GEOMETRY='''()=>{
let main=document.querySelector('[data-testid=stMain]'),hero=document.querySelector('.st-key-hero_shell'),footer=document.querySelector('.hct-footer');
let content=Array.from(document.querySelectorAll('[role=tabpanel],.st-key-chapter_journey')).filter(e=>e.getBoundingClientRect().height>0);
let media=document.querySelector('.hct-motion-media');
let pill=document.querySelector('.hct-source-pill').getBoundingClientRect(),date=document.querySelector('.st-key-session_day .react-aria-ComboBox>[role=group]').getBoundingClientRect(),refresh=document.querySelector('.st-key-refresh button').getBoundingClientRect();
let mode=document.querySelector('.st-key-hero_mode').getBoundingClientRect(),updated=document.querySelector('.st-key-live_status').getBoundingClientRect(),controls=[pill,date,refresh,mode,updated];
return {scroll:main.scrollHeight-main.clientHeight,scrollTop:main.scrollTop,hero:hero.getBoundingClientRect().height,
 fontFamily:getComputedStyle(document.body).fontFamily,fontLoaded:Array.from(document.fonts).some(f=>f.family.replaceAll('"','').replaceAll("'",'')==='Be Vietnam Pro'&&f.status==='loaded'),
 controlsAligned:Math.max(...controls.map(r=>r.top))-Math.min(...controls.map(r=>r.top))<=1&&Math.max(...controls.map(r=>r.height))-Math.min(...controls.map(r=>r.height))<=1,
 contentBottom:Math.max(0,...content.map(e=>e.getBoundingClientRect().bottom)),footer:footer.getBoundingClientRect().top,
 horizontal:document.documentElement.scrollWidth>innerWidth+1,mediaHeight:media?.getBoundingClientRect().height||0,
 mediaLoaded:media?(media.tagName==='IMG'?media.naturalWidth>0:media.readyState>=2):false,
 notes:Array.from(document.querySelectorAll('.hct-chart-notes')).filter(e=>e.getBoundingClientRect().height>0).map(e=>e.innerText)};}'''


def capture(url,phase,days,only_sub=None):
    folder=Path('out/ui_check/chapters')/phase;folder.mkdir(parents=True,exist_ok=True)
    checks=json.loads((folder/'checks.json').read_text(encoding='utf-8')) if only_sub and (folder/'checks.json').exists() else []
    timings=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for width,height in ((1440,900),(1920,1080)):
            page=browser.new_page(viewport={'width':width,'height':height})
            page.goto(url);page.locator('.hct-footer').wait_for(timeout=90000);settled(page)
            for day in days:
                date=page.locator('.st-key-session_day [role=combobox]')
                date.click();page.get_by_role('option',name=day+' · '+('train' if day<='2026-11-19' else 'test'),exact=True).click();settled(page)
                for motion in (True,False):
                    toggle=page.get_by_role('switch',name='Nền động')
                    if toggle.is_checked()!=motion: page.get_by_text('Nền động',exact=True).click();settled(page)
                    for i,chapter in enumerate(TABS):
                        if only_sub and not set(SUBTABS[chapter]).intersection(only_sub): continue
                        page.get_by_role('button',name=CHAPTER_LABELS[i],exact=True).click();settled(page)
                        page.locator(f'.st-key-chapter_{i}').wait_for(state='visible',timeout=90000)
                        for j,sub in enumerate(SUBTABS[chapter]):
                            if only_sub and sub not in only_sub: continue
                            start=time.perf_counter()
                            page.get_by_role('tab',name=sub,exact=True).click();settled(page)
                            assert page.get_by_role('tab',name=sub,exact=True).get_attribute('aria-selected')=='true'
                            timings.append(time.perf_counter()-start)
                            page.mouse.move(5,5);page.evaluate('document.fonts.ready')
                            file=f'{width}x{height}_{day}_{i+1}_{j+1}_{"motion" if motion else "static"}.png'
                            page.screenshot(path=str(folder/file),full_page=False)
                            row=dict(file=file,chapter=chapter,sub=sub,width=width,height=height,motion=motion,**page.evaluate(GEOMETRY),errors=page.locator('[data-testid=stException]').all_text_contents())
                            checks=[old for old in checks if old['file']!=file]+[row]
                            (folder/'checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
                            print(json.dumps(row,ensure_ascii=True),flush=True)
            page.close()
        browser.close()
    gallery=['<!doctype html><meta charset="utf-8"><title>HCT narrative QA</title><style>body{font:16px Segoe UI;background:#f6f2fb;color:#39284f;margin:24px}img{max-width:100%;border-radius:12px}</style><h1>HCT · Ba chương và tab con</h1>']
    for row in checks:
        gallery.append('<h2>'+html.escape(row['chapter']+' / '+row['sub']+' · '+row['file'])+'</h2><a href="'+row['file']+'"><img loading="lazy" src="'+row['file']+'"></a>')
    (folder/'index.html').write_text('\n'.join(gallery),encoding='utf-8')
    (folder/'timings.json').write_text(json.dumps({'tab_settle_seconds':timings,'max':max(timings),'includes_wait_seconds':1.3},indent=2),encoding='utf-8')
    failures=[r for r in checks if r['scroll']>1 or r['scrollTop']>1 or r['horizontal'] or r['errors'] or not r.get('fontLoaded',False) or not r.get('controlsAligned',False) or r['contentBottom']>r['footer']+1 or not 240<=r['hero']<=285 or not all('Cách đọc:' in n and 'Cho thấy:' in n for n in r['notes'])]
    assert not failures,failures
    return checks


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://localhost:8510');parser.add_argument('--phase',default='after');parser.add_argument('--days',nargs='+',default=['2026-11-17','2026-11-23'])
    parser.add_argument('--only-sub',nargs='+',help='Recheck selected panels and merge with the existing phase matrix')
    args=parser.parse_args();capture(args.url,args.phase,args.days,args.only_sub)
