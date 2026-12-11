# 試作 33：「View ↗」ボタンの拡大（紙A・紙B）→ shots/proto33/view_<tag>_<paper>.png と測定
# python -X utf8 tools/view21.py <tag>
import sys, os, json
from playwright.sync_api import sync_playwright
TAG = sys.argv[1]
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto33')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
MEASURE = """(() => {
  const e = document.getElementById('wf-cursor'); const r = e.getBoundingClientRect();
  const c = getComputedStyle(e);
  // ボタンの中の白い画素（文字と矢印）の上下左右を、スクショ側で測るために箱だけ返す
  return { x: r.left, y: r.top, w: r.width, h: r.height, font: c.fontSize, pad: c.padding };
})()"""
res = {}
with sync_playwright() as p:
    for paper in ('a', 'b'):
        b = p.chromium.launch(headless=True, args=ARGS)
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=4)
        page = ctx.new_page()
        page.goto(BASE + f'?paper={paper}&loader', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(1500)
        wt = page.evaluate("document.getElementById('works').getBoundingClientRect().top + scrollY")
        page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({wt}, {{ immediate: true }}) : scrollTo(0, {wt})')
        page.wait_for_timeout(1200)
        hr = page.evaluate("(() => { const r = document.getElementById('wf-hit').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        page.mouse.move(hr[0] + hr[2] * 0.3, hr[1] + hr[3] * 0.5, steps=8)
        page.mouse.move(hr[0] + hr[2] * 0.5, hr[1] + hr[3] * 0.5, steps=12)
        page.wait_for_timeout(1800)
        m = page.evaluate(MEASURE)
        pad = 14
        path = f'{OUT}/view_{TAG}_{paper}.png'
        page.screenshot(path=path, clip={'x': m['x'] - pad, 'y': m['y'] - pad, 'width': m['w'] + pad * 2, 'height': m['h'] + pad * 2})
        # 白い画素（文字と矢印）の外接箱 → 上下左右の見た目の余白
        from PIL import Image
        im = Image.open(path).convert('RGB'); W, H = im.size; k = 4
        px = im.load(); xs = []; ys = []
        x0, y0, x1, y1 = int(pad * k), int(pad * k), int((pad + m['w']) * k), int((pad + m['h']) * k)
        for y in range(y0, y1):
            for x in range(x0, x1):
                # ボタン（両端が丸い形）の 3px 内側だけを見る
                cx, cy = x / k - pad, y / k - pad; rr = m['h'] / 2
                ex = max(rr - cx, 0, cx - (m['w'] - rr))
                if ex * ex + (cy - rr) ** 2 > (rr - 3) ** 2: continue
                r_, g_, b_ = px[x, y]
                if r_ > 180 and g_ > 180 and b_ > 180: xs.append(x); ys.append(y)
        bx0, bx1, by0, by1 = min(xs) / k - pad, max(xs) / k - pad, min(ys) / k - pad, max(ys) / k - pad
        m['ink'] = {'left': round(bx0, 1), 'right': round(m['w'] - bx1, 1), 'top': round(by0, 1), 'bottom': round(m['h'] - by1, 1)}
        res[paper] = m
        ctx.close(); b.close()
json.dump(res, open(f'{OUT}/view_{TAG}.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
