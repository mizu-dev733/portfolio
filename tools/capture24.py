# 試作 24（Say hello のあたりでなでた塗りの色）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto24/
# python -X utf8 tools/capture24.py <tag: before|after> [base_url] [sizes]
#  紙A・紙B それぞれ、紹介文のあたり（ほかの場所）と Say hello のあたりで同じ線をなでて撮る。線の中の色を測る。fps も。
import sys, os, json
from playwright.sync_api import sync_playwright

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto24')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
if len(sys.argv) > 3: SIZES = {k: v for k, v in SIZES.items() if k in sys.argv[3].split(',')}


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def stroke(page, vw, vh, y0):
    # 左から右へ、ゆるい波でなでる（同じ線を両方の場所で）
    import math
    xs = [vw * (0.12 + 0.76 * i / 80) for i in range(81)]
    page.mouse.move(xs[0], y0)
    for i, x in enumerate(xs):
        page.mouse.move(x, y0 + math.sin(i / 8) * vh * 0.04)
        page.wait_for_timeout(16)
    return [vw * 0.12, y0 - vh * 0.06, vw * 0.76, vh * 0.12]


def measure(page, path, box):
    # 線のあたりの紙の部分（紙色から離れた画素）の平均色
    from PIL import Image
    im = Image.open(path).convert('RGB')
    s = im.width / page.viewport_size['width']
    x0, y0, w, h = [int(v * s) for v in box]
    px = [im.getpixel((x, y)) for x in range(x0, x0 + w, 3) for y in range(max(0, y0), min(im.height, y0 + h), 3)]
    base = (246, 244, 238)
    # 文字（暗い）を除き、紙より少し暗い所だけ
    sel = [p for p in px if 120 < sum(p) / 3 < sum(base) / 3 - 4]
    if not sel: return None
    m = [sum(c[i] for c in sel) / len(sel) for i in range(3)]
    mx, mn = max(m), min(m)
    sat = (mx - mn) / mx if mx else 0
    return {'rgb': [round(v) for v in m], 'sat': round(sat, 3), 'n': len(sel), 'blue_minus_red': round(m[2] - m[0], 1)}


def run(p, name, vw, vh, mobile, paper):
    b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2600)
    log = {}
    pre = f'{OUT}/{TAG}_{name}_{paper}'
    # ほかの場所：FV の下の紹介文（.intro）
    y = page.evaluate("document.querySelector('.intro').getBoundingClientRect().top + scrollY - innerHeight * 0.2")
    jump(page, y); page.wait_for_timeout(1500)
    box = stroke(page, vw, vh, vh * 0.55)
    page.wait_for_timeout(500)
    page.screenshot(path=f'{pre}_other.png')
    log['other'] = measure(page, f'{pre}_other.png', box)
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{pre}_other_dry.png')
    log['other_dry'] = measure(page, f'{pre}_other_dry.png', box)
    # Say hello
    y = page.evaluate("document.querySelector('#contact').getBoundingClientRect().top + scrollY")
    jump(page, y); page.wait_for_timeout(3500)
    page.screenshot(path=f'{pre}_hello_before_stroke.png')
    yy = page.evaluate("(() => { const r = document.getElementById('contact-word').getBoundingClientRect(); return r.top - r.height * 0.15; })()")
    box = stroke(page, vw, vh, max(vh * 0.12, yy))
    page.wait_for_timeout(500)
    page.screenshot(path=f'{pre}_hello.png')
    log['hello'] = measure(page, f'{pre}_hello.png', box)
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{pre}_hello_dry.png')
    log['hello_dry'] = measure(page, f'{pre}_hello_dry.png', box)
    # fps：Say hello でなでながら
    page.mouse.move(vw * 0.2, vh * 0.3)
    for i in range(60): page.mouse.move(vw * (0.2 + 0.6 * i / 60), vh * 0.3 + (i % 10) * 3); page.wait_for_timeout(16)
    page.wait_for_timeout(600)
    log['fps_hello'] = page.evaluate('window.__fps()')
    log['errors'] = errs
    ctx.close(); b.close()
    return log


if __name__ == '__main__':
    res = {}
    with sync_playwright() as p:
        for name, (vw, vh, mobile) in SIZES.items():
            for paper in ('a', 'b'):
                res[f'{name}_{paper}'] = run(p, name, vw, vh, mobile, paper)
                print(name, paper, json.dumps(res[f'{name}_{paper}'], ensure_ascii=False))
    with open(f'{OUT}/log_{TAG}.json', 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
