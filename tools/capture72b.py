# 試作72：右のモニター（トップへ戻る）の見え方の確認 → shots/proto72/。PC：乗せる前・乗せた所（札のカーソル「← Back to Top」と画面の光）、スマホ：ラベル。
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture70.py と同じ読み込み方。
# python -X utf8 tools/capture72b.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto72')
os.makedirs(OUT, exist_ok=True)
URL = 'http://127.0.0.1:5210/about/'


def run(p, name):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    page.wait_for_timeout(6500)
    r = page.evaluate("(() => { const b = document.querySelector('.ab-obj[data-sec=top]').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, b.width, b.height]; })()")
    print(name, 'top at', [round(v) for v in r], flush=True)
    clip = {'x': max(0, r[0] - 330), 'y': max(0, r[1] - 200), 'width': 660, 'height': 400}
    if mobile:
        clip = {'x': 0, 'y': max(0, r[1] - 220), 'width': c5.SIZES[name][0], 'height': 360}
        page.screenshot(path=f'{OUT}/{name}_back_label.jpg', type='jpeg', quality=88, clip=clip)
    else:
        page.mouse.move(r[0] - 120, r[1] + 260); page.wait_for_timeout(600)
        page.screenshot(path=f'{OUT}/{name}_back_before.jpg', type='jpeg', quality=88, clip=clip)
        page.mouse.move(r[0] + 30, r[1] + 10); page.wait_for_timeout(500)
        page.mouse.move(r[0] + 40, r[1] + 14); page.wait_for_timeout(900)
        page.screenshot(path=f'{OUT}/{name}_back_hover.jpg', type='jpeg', quality=88, clip=clip)
        page.screenshot(path=f'{OUT}/{name}_back_hover_full.jpg', type='jpeg', quality=85)
    print(name, 'errors', errs[:6], flush=True)
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        try: run(p, name)
        except Exception as e: print('fail', name, e, flush=True)
