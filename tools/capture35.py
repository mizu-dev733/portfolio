# 試作 35：外部リンクの矢印（Kenta Mizuno・Lab・View）と Works の Tech の表記を拡大して撮る → shots/proto35/<tag>_*.png
# python -X utf8 tools/capture35.py <tag>   （before / after）
import sys, os, json
from playwright.sync_api import sync_playwright
TAG = sys.argv[1]
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto35')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
BOX = "(q) => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }"
res = {}

def go(page, q, off=0):
    y = page.evaluate(f"document.querySelector('{q}').getBoundingClientRect().top + scrollY - {off}")
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')
    page.wait_for_timeout(1400)

def shot(page, q, name, pad=10):
    x, y, w, h = page.evaluate(BOX, q)
    page.screenshot(path=f'{OUT}/{TAG}_{name}.png', clip={'x': x - pad, 'y': y - pad, 'width': w + pad * 2, 'height': h + pad * 2})

with sync_playwright() as p:
    for (vw, vh, sc) in ((1920, 1080, 3), (390, 844, 3)):
        for paper in ('a', 'b'):
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=sc)
            page = ctx.new_page()
            page.goto(BASE + f'?paper={paper}', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(1500)
            sz = f'{vw}_{paper}'
            # フッター：名前と Index の Lab
            go(page, '#contact', -vh * 0.0)
            go(page, '.contact-foot', vh * 0.4)
            shot(page, '.cf-name', f'{sz}_name')
            shot(page, '.cf-list', f'{sz}_index')
            # Works：作品ごとの Tech と View（3 つ）
            wt = page.evaluate("document.getElementById('works').getBoundingClientRect().top + scrollY")
            wh = page.evaluate("document.getElementById('works').offsetHeight - innerHeight")
            for k in range(3):
                y = wt + wh * (k / 2) + (2 if k == 0 else 0)
                page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')
                page.wait_for_timeout(2600)
                shot(page, '#works-meta', f'{sz}_meta{k}', 12)
            # View ボタン（マウスのときだけ。PC）
            if vw > 800:
                page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({wt + 2}, {{ immediate: true }}) : scrollTo(0, {wt + 2})')
                page.wait_for_timeout(2200)
                hr = page.evaluate(BOX, '#wf-hit')
                page.mouse.move(hr[0] + hr[2] * 0.3, hr[1] + hr[3] * 0.5, steps=8)
                page.mouse.move(hr[0] + hr[2] * 0.5, hr[1] + hr[3] * 0.5, steps=12)
                page.wait_for_timeout(1800)
                shot(page, '#wf-cursor', f'{sz}_viewbtn', 12)
            res[sz] = page.evaluate("""(() => { const o = {}; document.querySelectorAll('.arr').forEach((e, i) => { const r = e.getBoundingClientRect(); const c = getComputedStyle(e);
              o[i] = { w: +r.width.toFixed(2), sw: c.strokeWidth, fs: getComputedStyle(e.parentElement).fontSize }; }); return o; })()""")
            ctx.close(); b.close()
json.dump(res, open(f'{OUT}/{TAG}.json', 'w'), indent=1)
print(json.dumps(res))
