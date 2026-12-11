# 試作 22：Works の画の縁（紙A・B）を拡大して比べる。python -X utf8 tools/works22.py <tag>
import sys, os, json
from playwright.sync_api import sync_playwright
TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto22')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
log = {}
with sync_playwright() as p:
    for name, (vw, vh, mob) in SIZES.items():
        for paper in ('a', 'b'):
            b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
            page = ctx.new_page()
            page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(2500)
            top = page.evaluate("document.getElementById('works').getBoundingClientRect().top + scrollY")
            hgt = page.evaluate("document.getElementById('works').offsetHeight")
            res = []
            # 作品 1（止まっている）・1→2 の切り替え中・作品 2（Lab）
            for i, f in enumerate((0.05, 0.3, 0.5, 0.62)):
                y = top + (hgt - vh) * f
                for k in range(12):
                    page.evaluate(f'window.__lenis.scrollTo({y - 300 + 300 * k / 11}, {{ immediate: true }})')
                    page.wait_for_timeout(30)
                page.wait_for_timeout(500 if i != 1 else 120)
                r = page.evaluate("(() => { const r = document.getElementById('works-frame').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
                if paper == 'b' and i in (0, 2):
                    # 画の左右の縁にまたがる滴（縁で切れる所が画の縁と合っているか）
                    page.evaluate("""(r) => { const B = window.__beadsObj(); const R = Math.min(42, r[2] * 0.08);
                      [[r[0], r[1] + r[3] * 0.3], [r[0] + r[2], r[1] + r[3] * 0.62], [r[0] + r[2] * 0.4, r[1]]].forEach(([x, y]) => B.add(x, y + scrollY, R, { land: false })); }""", r)
                    page.wait_for_timeout(400)
                fn = f'{OUT}/works_{TAG}_{name}_{paper}_{i}.png'
                page.screenshot(path=fn, clip={'x': max(0, r[0] - 24), 'y': max(0, r[1] - 24), 'width': min(r[2] + 48, vw - max(0, r[0] - 24)), 'height': min(r[3] + 48, vh - max(0, r[1] - 24))})
                res.append({'rect': r, 'works': page.evaluate('window.__works()'), 'shot': os.path.basename(fn)})
            log[f'{name}_{paper}'] = res
            ctx.close(); b.close()
json.dump(log, open(f'{OUT}/works_{TAG}.json', 'w'), indent=1)
print(json.dumps(log, indent=1)[:1500])
