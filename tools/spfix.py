# 試作81：実機のスマホで見つかった 3 つ（About の目印・Say hello の改行・Works の画の見切れ）の確認（専用の一時プロファイルのヘッドレス Chromium）→ shots/sp-fix/
# python tools/spfix.py <URL> <接頭辞>
import sys, json
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5210/"
TAG = sys.argv[2] if len(sys.argv) > 2 else 'after'
OUT = 'shots/sp-fix/'
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
OBJS = '''() => [...document.querySelectorAll('.ab-obj')].map(b => { const r = b.getBoundingClientRect(); const cx = r.x + r.width/2, cy = r.y + r.height/2;
  const el = document.elementFromPoint(cx, cy);
  return { sec: b.dataset.sec, edge: b.classList.contains('is-edge'), x: Math.round(cx), y: Math.round(cy), w: Math.round(r.width), hit: !!(el && el.closest('.ab-obj') === b) }; })'''
SCROLL = '''(sel) => { const a = document.querySelector(sel); const y = a.getBoundingClientRect().top + scrollY; window.__lenis ? window.__lenis.scrollTo(y, { immediate: true }) : scrollTo(0, y); }'''
SIZES = [(390, 844, True), (360, 780, True), (430, 932, True), (1440, 900, False)]
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for w, h, m in SIZES:
        opt = dict(viewport={'width': w, 'height': h}, device_scale_factor=2 if m else 1, is_mobile=m, has_touch=m)
        ctx = b.new_context(**opt); page = ctx.new_page()
        # 1. About の目印：5 つの位置・当たり、タップでモーダル（章）が開くか
        page.goto(URL + 'about/', wait_until='load'); page.wait_for_timeout(5000)
        res[f'about_{w}'] = page.evaluate(OBJS)
        page.screenshot(path=OUT + f'{TAG}_about_{w}.png')
        taps = {}
        for sec in ('intro', 'career', 'skills', 'values'):
            loc = page.locator(f'.ab-obj[data-sec="{sec}"]')
            (loc.tap if m else loc.click)()
            page.wait_for_timeout(1200)
            taps[sec] = page.evaluate("document.documentElement.classList.contains('ab-dlg-open')")
            if sec in ('career', 'values'): page.screenshot(path=OUT + f'{TAG}_about_{w}_open_{sec}.png')
            page.keyboard.press('Escape'); page.wait_for_timeout(1200)
        res[f'about_{w}_taps'] = taps
        # 2. トップ：Works（1 作品目）と Say hello
        page.goto(URL, wait_until='load'); page.wait_for_function('window.__load && window.__load.reveal', timeout=60000); page.wait_for_timeout(2000)
        for i in range(3):
            page.evaluate(f'''() => {{ const s = document.querySelector('.works'); const y = s.getBoundingClientRect().top + scrollY + {i} * 1.3 * innerHeight + innerHeight * 0.2; window.__lenis ? window.__lenis.scrollTo(y, {{ immediate: true }}) : scrollTo(0, y); }}''')
            page.wait_for_timeout(2200)
            page.screenshot(path=OUT + f'{TAG}_works{i+1}_{w}.png')
        res[f'works_{w}'] = page.evaluate("(() => { const f = document.querySelector('#works-frame').getBoundingClientRect(); return [Math.round(f.width), Math.round(f.height)]; })()")
        page.evaluate(SCROLL, '.contact'); page.wait_for_timeout(2500)
        res[f'hello_{w}'] = page.evaluate('''() => { const e = document.querySelector('#contact-word'); const rg = document.createRange(); rg.selectNodeContents(e);
          const rs = [...rg.getClientRects()]; const lines = new Set(rs.map(r => Math.round(r.top))).size; const t = rg.getBoundingClientRect();
          return { lines, fs: getComputedStyle(e).fontSize, left: Math.round(t.left), right: Math.round(t.right), w: innerWidth, bead: window.__bead && [Math.round(window.__bead.tx), Math.round(window.__bead.ty), Math.round(window.__bead.r)] }; }''')
        page.screenshot(path=OUT + f'{TAG}_hello_{w}.png')
        res[f'overflow_{w}'] = page.evaluate('document.documentElement.scrollWidth - innerWidth')
        ctx.close()
    b.close()
sys.stdout.reconfigure(encoding="utf-8"); print(json.dumps(res, ensure_ascii=False))
