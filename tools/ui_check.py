"""Optional visual QA: Python Playwright, installed Edge, no Computer Use.

Start Streamlit on port 8510, then run --phase before / --phase after.
67% is emulated with the equivalent CSS viewport and device-pixel ratio.
This tool never writes market data or application settings.
"""
import argparse
import html
import json
from pathlib import Path
import re
import sqlite3

from playwright.sync_api import sync_playwright


def settled(page):
    # Widgets can briefly report idle before their websocket rerun begins.
    page.wait_for_timeout(1500)
    page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
    page.wait_for_timeout(500)


def capture(phase, url, out, chapters=(1,2,3)):
    out=Path(out)/phase
    out.mkdir(parents=True,exist_ok=True)
    previous=json.loads((out/'checks.json').read_text(encoding='utf-8')) if (out/'checks.json').exists() else []
    checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for width in (1440,1920):
            for zoom in (1,.67):
                context=browser.new_context(viewport={'width':round(width/zoom),'height':round(1000/zoom)},device_scale_factor=zoom)
                page=context.new_page()
                page.goto(url,wait_until='domcontentloaded')
                page.locator('.st-key-session_day [role="combobox"]').wait_for(timeout=90000)
                for day in ('2026-11-17','2026-11-23'):
                    with sqlite3.connect(Path('data/hct.db').resolve().as_uri()+'?mode=ro',uri=True) as conn:
                        symbols=[row[0] for row in conn.execute('SELECT symbol,MAX(s) AS score FROM scores WHERE trading_date=? AND s IS NOT NULL GROUP BY symbol ORDER BY score DESC,symbol LIMIT 3',(day,))]
                    picker=page.locator('.st-key-session_day [role="combobox"]')
                    if day not in picker.input_value():
                        for attempt in range(3):
                            picker.click()
                            option=page.get_by_role('option',name=re.compile('^'+day))
                            try:
                                option.click(timeout=5000)
                                break
                            except Exception:
                                page.keyboard.press('Escape')
                                page.wait_for_timeout(1000)
                        settled(page)
                    if day not in picker.input_value():
                        raise RuntimeError('Date selection did not settle: '+day)
                        page.mouse.move(5,5)
                    for chapter in range(3):
                        if chapter+1 not in chapters:
                            continue
                        page.set_viewport_size({'width':round(width/zoom),'height':round(1000/zoom)})
                        page.locator(f'.st-key-nav_{chapter} button').click()
                        page.get_by_role('tab').nth(chapter).wait_for()
                        page.wait_for_function('(i)=>document.querySelectorAll("[role=tab]")[i]?.getAttribute("aria-selected")==="true"',arg=chapter)
                        page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
                        settled(page)
                        if chapter==1 and symbols:
                            symbol_picker=page.locator('.st-key-detail_symbol [role="combobox"]')
                            if symbol_picker.input_value()!=symbols[0]:
                                symbol_picker.fill(symbols[0])
                                page.get_by_role('option',name=symbols[0],exact=True).click()
                                page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
                            compare=page.locator('.st-key-compare_symbols')
                            clear=compare.get_by_role('button',name=re.compile('Clear'))
                            if clear.count():
                                clear.first.click()
                                page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
                            for symbol in symbols:
                                compare.get_by_role('combobox').fill(symbol)
                                page.get_by_role('option',name=symbol,exact=True).click()
                            page.keyboard.press('Escape')
                            page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
                        # Include the data tables normally inside closed expanders.
                        panel=page.get_by_role('tabpanel').nth(chapter)
                        for expander in panel.locator('[data-testid="stExpander"] details').all():
                            title=expander.locator('summary').inner_text()
                            if any(word in title for word in ('Chưa chấm','Thử nghiệm','Chất lượng','theo phía')) and not expander.evaluate('(el)=>el.open'):
                                expander.locator('summary').click()
                        page.evaluate('document.fonts.ready')
                        height=page.locator('[data-testid="stMain"]').evaluate('(el)=>el.scrollHeight')
                        page.set_viewport_size({'width':round(width/zoom),'height':max(round(1000/zoom),height+100)})
                        page.wait_for_timeout(1200)
                        for _ in range(4):
                            metrics=page.locator('[data-testid="stMain"]').evaluate('(el)=>({scroll:el.scrollHeight,client:el.clientHeight})')
                            if metrics['scroll']<=metrics['client']+2:
                                break
                            page.set_viewport_size({'width':round(width/zoom),'height':metrics['scroll']+100})
                            page.wait_for_timeout(500)
                        settled(page)
                        page.mouse.move(5,5)
                        if day not in picker.input_value():
                            raise RuntimeError('Date changed during rendering: '+day)
                        page.wait_for_function('(i)=>!document.querySelectorAll("[role=tabpanel]")[i]?.querySelector("[data-stale=true]")',arg=chapter,timeout=90000)
                        filename=f'{day}_chapter{chapter+1}_{width}_{round(zoom*100)}.png'
                        page.screenshot(path=str(out/filename),full_page=True,animations='disabled')
                        checks.append({'image':filename,'width':width,'zoom':zoom,
                            'chapter':chapter+1,'date':day,
                            'horizontal_overflow':page.evaluate('document.documentElement.scrollWidth>innerWidth+2'),
                            'errors':page.locator('[data-testid="stException"]').all_text_contents(),
                            'hero_controls':page.locator('.hct-source-pill,.st-key-hero_controls [data-testid="stAlert"],.st-key-session_day .react-aria-ComboBox>[role="group"],.st-key-refresh button').evaluate_all('(els)=>els.map(e=>({x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y,w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height}))'),
                            'fonts':page.evaluate('Array.from(document.fonts).filter(f=>f.family.includes("Vietnam")).map(f=>({family:f.family,status:f.status}))')})
                context.close()
        browser.close()
    merged={item['image']:item for item in previous}
    merged.update({item['image']:item for item in checks})
    (out/'checks.json').write_text(json.dumps(list(merged.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    gallery=['<!doctype html><meta charset="utf-8"><title>HCT UI review</title>',
             '<style>body{font:16px Segoe UI,sans-serif;background:#f6f2fb;color:#332145;margin:24px}section{margin:24px 0}main{display:grid;grid-template-columns:1fr 1fr;gap:16px}img{width:100%;border-radius:16px}a{color:#6c3fd1}</style>',
             '<h1>HCT Analytics · Trước / Sau</h1><p>Bấm ảnh để mở kích thước gốc. 67%: viewport/DPR tương đương.</p>']
    for name in sorted({p.name for folder in ('before','after') for p in (out.parent/folder).glob('*.png')}):
        gallery.append('<section><h2>'+html.escape(name)+'</h2><main>')
        for folder,label in (('before','Trước'),('after','Sau')):
            relative=folder+'/'+name
            gallery.append(f'<div><h3>{label}</h3><a href="{html.escape(relative)}"><img loading="lazy" src="{html.escape(relative)}"></a></div>')
        gallery.append('</main></section>')
    (out.parent/'index.html').write_text('\n'.join(gallery),encoding='utf-8')
    print(f'{phase}: {len(checks)} screenshots captured; {len(merged)} stored; exceptions={sum(bool(c["errors"]) for c in checks)}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--phase',required=True)
    parser.add_argument('--url',default='http://localhost:8510')
    parser.add_argument('--out',default='out/ui_check')
    parser.add_argument('--chapters',type=int,nargs='+',choices=[1,2,3],default=[1,2,3])
    args=parser.parse_args()
    capture(args.phase,args.url,args.out,args.chapters)
