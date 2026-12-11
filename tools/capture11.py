# 試作 11（「Portfolio」だけ墨の線の端がにじむ文字に・Client work の件数と …and more）のスクショ・動画・fps（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto11/
# python -X utf8 tools/capture11.py [base_url]
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto11')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']


def run(p, name, vw, vh, mobile, video=False):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v_' + name)
    opts = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1,
                is_mobile=mobile, has_touch=mobile)
    if video:
        opts['record_video_dir'] = vdir
        opts['record_video_size'] = {'width': vw, 'height': vh} if not mobile else {'width': vw, 'height': vh}
    ctx = b.new_context(**opts)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?debug', wait_until='networkidle')
    page.wait_for_timeout(6500)
    page.screenshot(path=f'{OUT}/{name}_fv.png')
    # 「Portfolio」の拡大（にじみの確認用）
    bx = page.evaluate("(() => { const r = document.querySelector('.ink-base .pf').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    page.screenshot(path=f'{OUT}/{name}_fv_portfolio.png', clip={'x': max(0, bx[0] - 30), 'y': max(0, bx[1] - 30), 'width': min(vw - max(0, bx[0] - 30), bx[2] + 60), 'height': bx[3] + 60})
    fps = []
    for _ in range(6):
        page.wait_for_timeout(1000)
        fps.append(page.evaluate('window.__fps()'))
    info = page.evaluate("""() => ({
      gl: document.querySelector('.hero-title').classList.contains('gl'),
      h1: document.querySelector('h1').getAttribute('aria-label'),
      terminals: window.__heroInk ? window.__heroInk.tn : 0,
    })""")
    ctx.close()
    if video:
        vids = glob.glob(os.path.join(vdir, '*.webm'))
        if vids:
            shutil.move(vids[0], f'{OUT}/{name}_loading.webm')
        shutil.rmtree(vdir, ignore_errors=True)
    b.close()
    return {'fps': fps, 'info': info, 'errors': errs}


def reduced(p):
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{OUT}/pc1440_fv_reduced.png')
    b.close()


def nogl(p):
    b = p.chromium.launch(headless=True, args=ARGS + ['--disable-webgl', '--disable-webgl2'])
    ctx = b.new_context(viewport={'width': 1440, 'height': 900})
    page = ctx.new_page()
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(3000)
    page.screenshot(path=f'{OUT}/pc1440_fv_nowebgl.png')
    b.close()


def record(p, name, vw, vh, mobile):
    # Client work：見出しの件数と、表の下の「…and more」
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    page = ctx.new_page()
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(2500)
    top = page.evaluate("document.querySelector('#record').offsetTop")
    page.evaluate(f'window.__lenis.scrollTo({top}, {{ immediate: true }})')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{name}_record_head.png')
    y = page.evaluate("(() => { const e = document.querySelector('.record-more'); return e.getBoundingClientRect().top + scrollY - innerHeight * 0.6; })()")
    page.evaluate(f'window.__lenis.scrollTo({y}, {{ immediate: true }})')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{name}_record_more.png')
    b.close()


with sync_playwright() as p:
    if len(sys.argv) > 2 and sys.argv[2] == 'record':
        record(p, 'pc1920', 1920, 1080, False); record(p, 'sp390', 390, 844, True); sys.exit()
    log = {
        'pc1920': run(p, 'pc1920', 1920, 1080, False),
        'pc1440': run(p, 'pc1440', 1440, 900, False),
        'sp390': run(p, 'sp390', 390, 844, True),
    }
    reduced(p)
    nogl(p)
json.dump(log, open(f'{OUT}/fps.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
