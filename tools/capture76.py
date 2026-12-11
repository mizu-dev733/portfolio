# 試作76（03 大切にしていること の (1)(2)(3) を差し替え）の確認 → shots/proto76/。03 のモーダル（PC・スマホ、下まで送った所も）と JS なし
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う（capture72.py と同じ読み込み方）。
# python -X utf8 tools/capture76.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto76')
os.makedirs(OUT, exist_ok=True)
URL = 'http://127.0.0.1:5210/about/'


def run(p, name):
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    page.wait_for_timeout(5000)
    page.locator('.ab-obj[data-sec=values]').click(force=True)
    page.wait_for_timeout(1400)
    page.screenshot(path=f'{OUT}/{name}_values.jpg', type='jpeg', quality=88)
    m = page.evaluate("(() => { const r = document.querySelector('.ab-dlg-in').getBoundingClientRect(); const b = document.querySelector('.ab-dlg-body'); return [r.width, r.height, b.scrollHeight, b.clientHeight]; })()")
    print(name, 'panel w,h / body scrollH,clientH', [round(v) for v in m], flush=True)
    page.evaluate("(() => { const b = document.querySelector('.ab-dlg-body'); b.scrollTop = b.scrollHeight; })()")
    page.wait_for_timeout(700)
    page.screenshot(path=f'{OUT}/{name}_values_bottom.jpg', type='jpeg', quality=88)
    lk = page.evaluate("(() => { const a = document.querySelectorAll('.ab-dlg-body .ab-vals li'); return [a.length, [...a].map(li => !!li.querySelector('.ab-lnk')), (a[2]?.querySelector('.ab-lnk')||{}).target]; })()")
    print(name, 'items / link per item / target', lk, flush=True)
    print(name, 'errors', errs[:6], flush=True)
    ctx.close(); b.close()
    b2 = p.chromium.launch(headless=True, args=c5.ARGS)
    vw, vh, mob = c5.SIZES[name]
    ctx2 = b2.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
    pg = ctx2.new_page(); pg.goto(URL); pg.wait_for_timeout(1500)
    pg.screenshot(path=f'{OUT}/{name}_nojs.jpg', type='jpeg', quality=70, full_page=True)
    y = pg.evaluate("document.querySelector('#values').getBoundingClientRect().top + scrollY")
    pg.screenshot(path=f'{OUT}/{name}_nojs_values.jpg', type='jpeg', quality=85, clip={'x': 0, 'y': max(0, y - 40), 'width': vw, 'height': min(vh, 900)}, full_page=True)
    ctx2.close(); b2.close()


with sync_playwright() as p:
    for name in SEL:
        try: run(p, name)
        except Exception as e: print('fail', name, e, flush=True)
