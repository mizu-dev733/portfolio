# 試作 17（紙 A／B の切り替え・紙B のはじかれた水滴）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto17/
# python -X utf8 tools/capture17.py [base_url] [quick]
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
QUICK = len(sys.argv) > 2 and sys.argv[2] == 'quick'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto17')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
if QUICK:
    SIZES = {'pc1440': SIZES['pc1440'], 'sp390': SIZES['sp390']}


def scroll_to(page, sel, off=0):
    top = page.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top + scrollY")
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({top + off}, {{ immediate: true }}) : scrollTo(0, {top + off})')


def run(p, name, vw, vh, mobile, paper, video):
    b = p.chromium.launch(headless=True, args=ARGS)
    tag = f'{name}_{paper}'
    vdir = os.path.join(OUT, '_v_' + tag)
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=vdir, record_video_size={'width': vw if mobile else 1280, 'height': vh if mobile else int(vh * 1280 / vw)})
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    log = {'reveal_s': round(page.evaluate('window.__load.reveal') / 1000, 2)}
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{OUT}/{tag}_hero.png')
    scroll_to(page, '#works')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{tag}_works.png')
    # Say hello：少し手前から流して、見えてきたら落ちる
    scroll_to(page, '#contact', -vh * 0.6)
    page.wait_for_timeout(600)
    scroll_to(page, '#contact')
    page.wait_for_timeout(3200)
    page.screenshot(path=f'{OUT}/{tag}_contact.png')
    # 水滴を左右に動かす（PC はポインタ、スマホは触らずに転がる）
    if paper == 'b' and not mobile:
        r = page.evaluate("(() => { const r = document.getElementById('contact-top').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        cy = r[1] + r[3] * 0.54
        for x in (0.5, 0.2, 0.85, 0.5, 0.3):
            page.mouse.move(r[0] + r[2] * x, cy + 20, steps=25)
            page.wait_for_timeout(500)
        page.mouse.move(r[0] + r[2] * 0.62, cy - 10, steps=10)
        page.wait_for_timeout(250)
        page.screenshot(path=f'{OUT}/{tag}_contact_moved.png')
        page.wait_for_timeout(1200)
    elif paper == 'b':
        page.wait_for_timeout(3000)
        page.screenshot(path=f'{OUT}/{tag}_contact_moved.png')
    log['fps_contact'] = page.evaluate('window.__fps()')
    page.wait_for_timeout(1500)
    log['fps_contact2'] = page.evaluate('window.__fps()')
    # 紙だけを近くで（右下のフッターの空き）
    page.screenshot(path=f'{OUT}/{tag}_foot.png', clip={'x': vw * 0.4, 'y': vh * 0.6, 'width': vw * 0.6 if not mobile else vw * 0.6, 'height': vh * 0.4})
    log['errors'] = errs
    ctx.close()
    if video:
        vids = glob.glob(os.path.join(vdir, '*.webm'))
        if vids:
            shutil.move(vids[0], os.path.join(OUT, f'{tag}_drop.webm'))
        shutil.rmtree(vdir, ignore_errors=True)
    b.close()
    return log


with sync_playwright() as p:
    log = {}
    for name, (vw, vh, mob) in SIZES.items():
        for paper in ('a', 'b'):
            log[f'{name}_{paper}'] = run(p, name, vw, vh, mob, paper, video=(paper == 'b' and not QUICK))
print(json.dumps(log, ensure_ascii=False, indent=1))
