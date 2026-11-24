"""Optional headless Edge/Playwright QA for hero and real journey buttons."""
import argparse
import html
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def settled(page):
    page.wait_for_timeout(1700)
    page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
    page.wait_for_timeout(300)


def capture(phase,url):
    folder=Path('out/ui_check/hero_journey')/phase
    folder.mkdir(parents=True,exist_ok=True)
    results=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for width in (1440,1920):
            page=browser.new_page(viewport={'width':width,'height':1500})
            page.goto(url)
            page.locator('.st-key-session_day [role=combobox]').wait_for(timeout=90000)
            settled(page)
            day=page.locator('.st-key-session_day [role=combobox]').input_value()
            if phase=='after':
                slider=page.locator('.st-key-market_controls').get_by_role('slider')
                slider.press('Home')
                settled(page)
                actual=page.locator('[data-hero-count]').all_text_contents()
                metrics=page.locator('.st-key-market_metrics [data-testid=stMetricValue]').all_text_contents()
                assert actual==[metrics[i] for i in (0,1,3)],(actual,metrics)
                assert '09:45' in page.locator('.hct-hero small').inner_text()
                slider.press('End')
                settled(page)
                # A real body-cell mouse event, then journey, must keep that code.
                canvas=page.locator('.st-key-market_card canvas').first
                canvas.scroll_into_view_if_needed()
                box=canvas.bounding_box()
                page.mouse.click(box['x']+75,box['y']+57)
                settled(page)
                assert page.get_by_role('tab').nth(1).get_attribute('aria-selected')=='true'
                picker=page.locator('.st-key-detail_symbol [role=combobox]')
                selected_symbol=picker.input_value()
                picker.fill('')
                options=page.get_by_role('option')
                for option in options.all():
                    if option.inner_text()!=selected_symbol:
                        option.click()
                        break
                settled(page)
                page.locator('.st-key-nav_0 button').click()
                settled(page)
            for chapter in (0,1):
                page.locator(f'.st-key-nav_{chapter} button').click()
                settled(page)
                page.evaluate('document.fonts.ready')
                hero=page.locator('.st-key-hero_shell')
                hero.screenshot(path=str(folder/f'hero_chapter{chapter+1}_{width}.png'))
                card=page.locator(f'.st-key-journey_{chapter+1}')
                card.screenshot(path=str(folder/f'journey_chapter{chapter+1}_{width}.png'))
                button=page.locator(f'.st-key-continue_{chapter+1} button')
                button.scroll_into_view_if_needed()
                hit=button.evaluate('(el)=>{let r=el.getBoundingClientRect();let top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {clickable:el.contains(top),tag:top?.tagName,classes:top?.className}}')
                symbol=selected_symbol if phase=='after' and chapter==0 else page.locator('.st-key-detail_symbol [role=combobox]').input_value()
                error=None
                try:
                    button.click(timeout=7000)
                    settled(page)
                except Exception as exc:
                    error=str(exc).splitlines()[0]
                changed=page.get_by_role('tab').nth(chapter+1).get_attribute('aria-selected')=='true'
                kept_day=page.locator('.st-key-session_day [role=combobox]').input_value()==day
                kept_symbol=page.locator('.st-key-detail_symbol [role=combobox]').input_value()==symbol
                geometry=hero.bounding_box()
                controls=page.locator('.hct-source-pill,.st-key-hero_controls [data-testid=stAlert],.st-key-session_day .react-aria-ComboBox>[role=group],.st-key-refresh button').evaluate_all('(els)=>els.map(e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}})')
                results.append(dict(width=width,chapter=chapter+1,day=day,hit=hit,changed=changed,
                    kept_day=kept_day,kept_symbol=kept_symbol,error=error,hero=geometry,controls=controls,
                    errors=page.locator('[data-testid=stException]').all_text_contents()))
                if phase=='after':
                    assert changed and kept_day and kept_symbol and hit['clickable'],results[-1]
                    assert geometry['height']>=240
                    assert len(controls)==3 and all(r['h']==48 for r in controls)
                    assert max(r['y'] for r in controls)-min(r['y'] for r in controls)<1
                    assert not page.locator('.st-key-hero_controls [data-testid=stAlert]').count()
            page.close()
        browser.close()
    (folder/'checks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    gallery=['<!doctype html><meta charset="utf-8"><title>Hero and journey QA</title>',
        '<style>body{font:16px Segoe UI,sans-serif;background:#f6f2fb;color:#332145;margin:24px}main{display:grid;grid-template-columns:1fr 1fr;gap:16px}img{width:100%;border-radius:16px}</style>',
        '<h1>Hero / Tiếp tục hành trình · Trước / Sau</h1>']
    names=sorted({f.name for phase in ('before','after') for f in (folder.parent/phase).glob('*.png')})
    for name in names:
        gallery.append('<h2>'+html.escape(name)+'</h2><main>')
        for phase in ('before','after'):
            url=phase+'/'+name
            gallery.append(f'<div><h3>{phase}</h3><a href="{url}"><img src="{url}"></a></div>')
        gallery.append('</main>')
    (folder.parent/'index.html').write_text('\n'.join(gallery),encoding='utf-8')
    print(json.dumps(results,ensure_ascii=True,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--phase',choices=['before','after'],required=True)
    parser.add_argument('--url',default='http://localhost:8510')
    args=parser.parse_args()
    capture(args.phase,args.url)
