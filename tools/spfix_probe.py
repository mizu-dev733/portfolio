# スマホの About の目印・Say hello・Works の画像を調べる（専用の一時プロファイルのヘッドレス Chromium）→ shots/sp-fix/
# python tools/spfix_probe.py <URL> <接頭辞>
import sys, json
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5210/"
TAG = sys.argv[2] if len(sys.argv) > 2 else 'before'
OUT = 'shots/sp-fix/'
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
PROBE = '''() => [...document.querySelectorAll('.ab-obj')].map(b => { const r = b.getBoundingClientRect(); const cx = r.x + r.width/2, cy = r.y + r.height/2;
  const el = document.elementFromPoint(cx, cy); const d = b.querySelector('.ab-obj-dot').getBoundingClientRect();
  const el2 = document.elementFromPoint(d.x + 3, d.y + 3);
  return { sec: b.dataset.sec, edge: b.classList.contains('is-edge'), x: Math.round(cx), y: Math.round(cy), w: Math.round(r.width), h: Math.round(r.height),
    hit: el ? (el.closest('.ab-obj') === b ? 'ok' : (el.className && el.className.baseVal !== undefined ? el.tagName : el.tagName + '.' + el.className)) : null,
    dotHit: el2 ? (el2.closest('.ab-obj') === b ? 'ok' : el2.tagName + '.' + el2.className) : null }; })'''
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for w, h in ((390, 844), (360, 780), (430, 932)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True); page = ctx.new_page()
        page.goto(URL + 'about/', wait_until='load'); page.wait_for_timeout(5000)
        res[f'about_{w}'] = page.evaluate(PROBE)
        res[f'about_{w}_ov'] = page.evaluate("[getComputedStyle(document.querySelector('.ab-objs')).opacity, document.querySelector('.ab-objs').className]")
        page.screenshot(path=OUT + f'{TAG}_about_{w}.png')
        page.goto(URL, wait_until='load'); page.wait_for_function('window.__load && window.__load.reveal', timeout=60000); page.wait_for_timeout(2500)
        page.screenshot(path=OUT + f'{TAG}_top_{w}.png')
        ctx.close()
    b.close()
sys.stdout.reconfigure(encoding="utf-8"); print(json.dumps(res, ensure_ascii=False))
