# 試作79（About のフッターの Index に Top を戻す。Top で右上の Portfolio と同じ逆回しでトップへ）→ shots/proto79/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う（capture77.py と同じ読み込み方）。
# python -X utf8 tools/capture79.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto79')
os.makedirs(OUT, exist_ok=True)
TOP = 'http://127.0.0.1:5210/'
URL = 'http://127.0.0.1:5210/about/'


def back(p, name):
    # トップ → About（フッターの About）→ About のフッター → Top で戻る（連番）
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(TOP, wait_until='commit')
    c5.top_ready(page)
    c5.to_foot(page)
    c5.click(page, '.cf-list a[href="/about/"]', mobile)
    c5.about_ready(page)
    page.evaluate('window.__lenis ? window.__lenis.scrollTo(document.documentElement.scrollHeight, { immediate: true }) : scrollTo(0, document.documentElement.scrollHeight)')
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{OUT}/{name}_foot_about.jpg', type='jpeg', quality=85)
    t = page.evaluate("[...document.querySelectorAll('.cf-list a')].map(a => a.textContent.trim() + ' ' + a.getAttribute('href'))")
    print(name, 'foot', t, flush=True)
    page.evaluate('window.__backLog = null')
    c5.click(page, '.cf-list a[href="/"]', mobile)
    for i in range(12):
        page.wait_for_timeout(220)
        page.screenshot(path=f'{OUT}/{name}_back_{i:02d}.jpg', type='jpeg', quality=75)
    c5.back_ready(page)
    page.screenshot(path=f'{OUT}/{name}_back_end.jpg', type='jpeg', quality=80)
    print(name, 'back', page.evaluate('location.pathname + " " + Math.round(scrollY)'), errs[:4], flush=True)
    ctx.close(); b.close()
    # JS なし
    b2 = p.chromium.launch(headless=True, args=c5.ARGS)
    vw, vh, mob = c5.SIZES[name]
    ctx2 = b2.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
    pg = ctx2.new_page(); pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate('scrollTo(0, document.documentElement.scrollHeight)'); pg.wait_for_timeout(500)
    pg.screenshot(path=f'{OUT}/{name}_foot_about_nojs.jpg', type='jpeg', quality=80)
    pg.click('.cf-list a[href="/"]'); pg.wait_for_load_state('load'); pg.wait_for_timeout(800)
    print(name, 'nojs', pg.url, flush=True)
    pg.screenshot(path=f'{OUT}/{name}_nojs_top.jpg', type='jpeg', quality=80)
    ctx2.close(); b2.close()


with sync_playwright() as p:
    for name in SEL:
        try: back(p, name)
        except Exception as e: print('fail', name, e, flush=True)
