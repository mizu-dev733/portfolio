# 試作74（About 01 経歴の本文の差し替え）の確認 → shots/proto74/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture73.py と同じく capture55.py の道具を使う。
# python -X utf8 tools/capture74.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto74')
os.makedirs(OUT, exist_ok=True)
URL = 'http://127.0.0.1:5210/about/'


def run(p, name):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    page.wait_for_timeout(5000)
    page.evaluate("window.__modal.open('career')")
    page.wait_for_timeout(1600)
    page.screenshot(path=f'{OUT}/{name}_career.jpg', type='jpeg', quality=85)
    if mobile:
        page.evaluate("document.querySelector('.ab-dlg-body').scrollTop = 1e5")
        page.wait_for_timeout(400)
        page.screenshot(path=f'{OUT}/{name}_career_end.jpg', type='jpeg', quality=85)
    txt = page.evaluate("document.querySelector('.ab-dlg-body') ? document.querySelector('.ab-dlg-body').innerText : ''")
    print(name, 'has new text', '運用されるものの扱い方' in txt, 'errors', errs[:6], flush=True)
    ctx.close(); b.close()
    # JS なし（About）
    b2 = p.chromium.launch(headless=True, args=c5.ARGS)
    vw, vh, mob = c5.SIZES[name]
    ctx2 = b2.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
    pg = ctx2.new_page(); pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate("document.getElementById('career').scrollIntoView()")
    pg.screenshot(path=f'{OUT}/{name}_nojs_career.jpg', type='jpeg', quality=80)
    ctx2.close(); b2.close()


with sync_playwright() as p:
    for name in SEL:
        try: run(p, name)
        except Exception as e: print('fail', name, e, flush=True)
