"""Fixed-viewport screenshots and scroll/cutoff checks. No Computer Use."""
import argparse,json,html
from pathlib import Path
from playwright.sync_api import sync_playwright

SCREENS={'Thị trường':['Tổng quan','Danh sách mã','Chưa chấm điểm'],
 'Một mã':['Diễn biến','So sánh mã','Các lần cảnh báo'],
 'Kiểm chứng':['Kết quả chính','So sánh cặp','Độ nhạy trọng số','Giới hạn'],
 'Dữ liệu & giải thích':[None]}


def settled(page):
    page.wait_for_timeout(1000)
    page.wait_for_function('()=>document.querySelector("[data-testid=stApp]")?.getAttribute("data-test-script-state")==="notRunning"',timeout=90000)
    page.wait_for_timeout(300)


def capture(url,phase):
    folder=Path('out/ui_check/tabs')/phase; folder.mkdir(parents=True,exist_ok=True)
    checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for width,height in ((1440,900),(1920,1080)):
            page=browser.new_page(viewport={'width':width,'height':height})
            page.goto(url); page.get_by_role('tab',name='Thị trường',exact=True).wait_for(timeout=90000); settled(page)
            for i,(main,subs) in enumerate(SCREENS.items()):
                page.get_by_role('tab',name=main,exact=True).click(); settled(page)
                for j,sub in enumerate(subs):
                    if sub: page.get_by_role('tab',name=sub,exact=True).click(); settled(page)
                    page.evaluate('document.fonts.ready'); page.mouse.move(5,5)
                    file=f'{width}x{height}_{i+1}_{j+1}.png'
                    page.screenshot(path=str(folder/file),full_page=False)
                    geometry=page.evaluate('''()=>{
                      let main=document.querySelector('[data-testid=stMain]');
                      let active=Array.from(document.querySelectorAll('[role=tabpanel]')).filter(e=>e.getBoundingClientRect().height>0);
                      let leaf=active.filter(e=>!Array.from(e.querySelectorAll('[role=tabpanel]')).some(c=>c.getBoundingClientRect().height>0));
                      let content=leaf.flatMap(e=>Array.from(e.querySelectorAll('[data-testid=stElementContainer],.hct-chart-notes'))).filter(e=>e.getBoundingClientRect().height>0);
                      return {scroll:main.scrollHeight-main.clientHeight,scrollTop:main.scrollTop,header:document.querySelector('.st-key-app_header').getBoundingClientRect().height,
                        contentBottom:Math.max(0,...content.map(e=>e.getBoundingClientRect().bottom)),footer:document.querySelector('.hct-footer').getBoundingClientRect().top,
                        horizontal:document.documentElement.scrollWidth>innerWidth+1,
                        notes:Array.from(document.querySelectorAll('.hct-chart-notes')).map(e=>e.getBoundingClientRect().height).filter(h=>h>0)};}''')
                    row=dict(file=file,main=main,sub=sub,width=width,height=height,**geometry,
                        errors=page.locator('[data-testid=stException]').all_text_contents())
                    checks.append(row)
                    (folder/'checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
                    print(json.dumps(row,ensure_ascii=True),flush=True)
            page.close()
        browser.close()
    gallery=['<!doctype html><meta charset="utf-8"><title>HCT tabs QA</title><style>body{font:16px Segoe UI;background:#f6f2fb;color:#39284f;margin:24px}img{max-width:100%;border-radius:12px}</style><h1>HCT · Kiểm tra từng màn hình</h1>']
    for row in checks:
        gallery.append('<h2>'+html.escape(row['main']+' / '+str(row['sub'] or '')+' · '+str(row['width']))+'</h2><a href="'+row['file']+'"><img loading="lazy" src="'+row['file']+'"></a>')
    (folder/'index.html').write_text('\n'.join(gallery),encoding='utf-8')
    failures=[r for r in checks if r['scroll']>1 or r['scrollTop']>1 or r['header']>120
        or r['contentBottom']>r['footer']+1 or r['horizontal'] or r['errors'] or any(h>42 for h in r['notes'])]
    assert not failures,failures
    return checks


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--url',default='http://localhost:8510'); parser.add_argument('--phase',default='after')
    args=parser.parse_args(); capture(args.url,args.phase)
