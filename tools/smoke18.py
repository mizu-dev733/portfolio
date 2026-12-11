# 試作 18 の手早い確認（紙B のファーストビュー・なでる・ページ移動の途中）
# python -X utf8 tools/smoke18.py [w h mobile] → shots/proto18/_smoke_*.png
import sys, os
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto18')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
vw, vh, mob = (int(sys.argv[1]), int(sys.argv[2]), sys.argv[3] == '1') if len(sys.argv) > 3 else (1440, 900, False)
tag = f'_smoke_{vw}'
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?paper=b&debug&loader', wait_until='commit')
    page.wait_for_timeout(950)
    page.screenshot(path=f'{OUT}/{tag}_load.png')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3000)
    page.screenshot(path=f'{OUT}/{tag}_hero.png')
    if not mob:
        for i in range(40):
            page.mouse.move(300 + i * 22, 300 + (i % 7) * 12)
            page.wait_for_timeout(16)
        page.wait_for_timeout(800)
        page.screenshot(path=f'{OUT}/{tag}_stroke.png')
    # ページ移動（フッターの Works）
    page.evaluate("window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })")
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{tag}_contact.png')
    page.evaluate("document.querySelector('.cf-list a[href=\"#hero\"]').click()")
    for t in (200, 200, 250, 200, 200, 200, 200, 200):
        page.wait_for_timeout(t)
        page.screenshot(path=f'{OUT}/{tag}_wipe_{t}_{len(os.listdir(OUT))}.png')
    print('fps', page.evaluate('window.__fps()'), 'errs', errs)
    b.close()
