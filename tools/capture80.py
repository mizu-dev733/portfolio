# 試作80（About の技術の WordPress の括弧書きを外す）→ shots/proto80/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う（capture76.py と同じ読み込み方）。
# python -X utf8 tools/capture80.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto80')
os.makedirs(OUT, exist_ok=True)
TOP = 'http://127.0.0.1:5210/'
URL = 'http://127.0.0.1:5210/about/'


def skills(p, name):
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    page.wait_for_timeout(5000)
    page.locator('.ab-obj[data-sec=skills]').click(force=True)
    page.wait_for_timeout(1400)
    page.screenshot(path=f'{OUT}/{name}_skills.jpg', type='jpeg', quality=88)
    t = page.evaluate("[...document.querySelectorAll('.ab-dlg-body .ab-sk li')].map(li => li.textContent.trim())")
    print(name, 'skills', t, errs[:4], flush=True)
    ctx.close(); b.close()



def nojs(p, name):
    b = p.chromium.launch(headless=True, args=c5.ARGS)
    vw, vh, mob = c5.SIZES[name]
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
    pg = ctx.new_page(); pg.goto(URL); pg.wait_for_timeout(1500)
    pg.evaluate('document.querySelector("#skills").scrollIntoView({block: "center"})'); pg.wait_for_timeout(500)
    pg.screenshot(path=f'{OUT}/{name}_skills_nojs.jpg', type='jpeg', quality=85)
    print(name, 'nojs', pg.evaluate("[...document.querySelectorAll('#skills .ab-sk li')].map(li => li.textContent.trim())"), flush=True)
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        for f in (skills, nojs):
            try: f(p, name)
            except Exception as e: print('fail', f.__name__, name, e, flush=True)
