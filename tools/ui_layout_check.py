"""Headless layout QA at fixed viewports; long pages captured in scroll segments."""
import argparse,html,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from hct.app.main import CHAPTER_LABELS,SUBTABS,TABS,GLOSSARY
from hct.app.glossary import GLOSSARY_TABS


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
                    for i,chapter in enumerate((*TABS,GLOSSARY)):
                        if only_sub and not set(SUBTABS.get(chapter,GLOSSARY_TABS)).intersection(only_sub): continue
                        page.get_by_role('button',name=('ⓘ '+GLOSSARY if i==3 else CHAPTER_LABELS[i]),exact=True).click();settled(page)
                        page.locator('.st-key-glossary_content' if i==3 else f'.st-key-chapter_{i}').wait_for(state='visible',timeout=90000)
                        for j,sub in enumerate(SUBTABS.get(chapter,GLOSSARY_TABS)):
                            if only_sub and sub not in only_sub: continue
                            start=time.perf_counter()
                            page.get_by_role('tab',name=sub,exact=True).click();settled(page)
                            assert page.get_by_role('tab',name=sub,exact=True).get_attribute('aria-selected')=='true'
                            timings.append(time.perf_counter()-start)
                            page.mouse.move(5,5);page.wait_for_timeout(400);page.evaluate('document.fonts.ready');page.evaluate('document.querySelector("[data-testid=stMain]").scrollTop=0')
                            file=f'{width}x{height}_{day}_{i+1}_{j+1}_{"motion" if motion else "static"}.png'
                            for stale in folder.glob(Path(file).stem+'_scroll*.png'): stale.unlink()
                            page.screenshot(path=str(folder/file),full_page=False)
                            extent=page.evaluate('document.querySelector("[data-testid=stMain]").scrollHeight-innerHeight')
                            for offset in range(height-120,max(0,int(extent))+height-120,height-120):
                                page.evaluate('(n)=>document.querySelector("[data-testid=stMain]").scrollTop=n',offset)
                                page.wait_for_timeout(150)
                                page.screenshot(path=str(folder/(file[:-4]+f'_scroll{offset}.png')),full_page=False)
                            page.evaluate('document.querySelector("[data-testid=stMain]").scrollTop=0')
                            row=dict(file=file,chapter=chapter,sub=sub,width=width,height=height,motion=motion,**page.evaluate(GEOMETRY),errors=page.locator('[data-testid=stException]').all_text_contents())
                            checks=[old for old in checks if old['file']!=file]+[row]
                            (folder/'checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
                            print(json.dumps(row,ensure_ascii=True),flush=True)
            page.close()
        browser.close()
    gallery=['<!doctype html><meta charset="utf-8"><title>HCT narrative QA</title><style>body{font:16px Segoe UI;background:#f6f2fb;color:#39284f;margin:24px}img{max-width:100%;border-radius:12px}</style><h1>HCT · Ba chương và tab con</h1>']
    for row in checks:
        gallery.append('<h2>'+html.escape(row['chapter']+' / '+row['sub']+' · '+row['file'])+'</h2><a href="'+row['file']+'"><img loading="lazy" src="'+row['file']+'"></a>')
        for segment in sorted(folder.glob(Path(row['file']).stem+'_scroll*.png')):
            gallery.append('<img loading="lazy" src="'+segment.name+'">')
    (folder/'index.html').write_text('\n'.join(gallery),encoding='utf-8')
    (folder/'timings.json').write_text(json.dumps({'tab_settle_seconds':timings,'max':max(timings),'includes_wait_seconds':1.3},indent=2),encoding='utf-8')
    failures=[r for r in checks if r['horizontal'] or r['errors'] or not r.get('fontLoaded',False) or not r.get('controlsAligned',False) or not 200<=r['hero']<=285 or not all('Cách đọc:' in n and 'Cho thấy:' in n for n in r['notes'])]
    assert not failures,failures
    return checks


def audit_geometry(url,phase,days):
    """Check actual note/button rectangles, including content below the fold."""
    rows=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for width,height in ((1440,900),(1920,1080)):
            page=browser.new_page(viewport={'width':width,'height':height})
            page.goto(url);page.locator('.hct-footer').wait_for(timeout=90000);settled(page)
            for day in days:
                page.locator('.st-key-session_day [role=combobox]').click()
                page.get_by_role('option',name=day+' · '+('train' if day<='2026-11-19' else 'test'),exact=True).click();settled(page)
                for i,chapter in enumerate((*TABS,GLOSSARY)):
                    page.get_by_role('button',name=('ⓘ '+GLOSSARY if i==3 else CHAPTER_LABELS[i]),exact=True).click();settled(page)
                    for sub in SUBTABS.get(chapter,GLOSSARY_TABS):
                        page.get_by_role('tab',name=sub,exact=True).click();settled(page)
                        result=page.evaluate('''()=>{
                          const rect=e=>e.getBoundingClientRect(),visible=e=>rect(e).height>0;
                          const notes=Array.from(document.querySelectorAll('.hct-table-notes,.hct-chart-notes')).filter(visible);
                          const buttons=Array.from(document.querySelectorAll('.stDownloadButton button')).filter(e=>visible(e)&&e.innerText.includes('CSV'));
                          const overlaps=[];
                          for(const b of buttons)for(const n of notes){let x=rect(b),y=rect(n);if(Math.min(x.right,y.right)-Math.max(x.left,y.left)>1&&Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>1)overlaps.push(b.innerText);}
                          const journey=document.querySelector('.st-key-chapter_journey'),chapter=Array.from(document.querySelectorAll('.st-key-chapter_0,.st-key-chapter_1,.st-key-chapter_2,.st-key-glossary_content')).find(visible);
                          return {overlaps,csv:buttons.length,noteHeights:notes.map(n=>rect(n).height),noteFonts:notes.map(n=>getComputedStyle(n).fontSize),journeyGap:rect(journey).top-rect(chapter).bottom};
                        }''')
                        rows.append(dict(width=width,day=day,chapter=chapter,sub=sub,**result))
            page.close()
        browser.close()
    folder=Path('out/ui_check/chapters')/phase;folder.mkdir(parents=True,exist_ok=True)
    (folder/'geometry.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    assert all(not row['overlaps'] and all(font=='12.5px' for font in row['noteFonts']) and 15<=row['journeyGap']<=25 for row in rows),rows
    print(f'{len(rows)} geometry checks passed',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://localhost:8510');parser.add_argument('--phase',default='after');parser.add_argument('--days',nargs='+',default=['2026-11-17','2026-11-23'])
    parser.add_argument('--only-sub',nargs='+',help='Recheck selected panels and merge with the existing phase matrix')
    parser.add_argument('--audit-only',action='store_true')
    args=parser.parse_args()
    if args.audit_only: audit_geometry(args.url,args.phase,args.days)
    else: capture(args.url,args.phase,args.days,args.only_sub)
