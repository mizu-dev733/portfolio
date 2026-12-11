# 試作 13（Works の大きな画を今の作品へのリンクに・マウスで「View ↗」が付いてくる）の確認（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto13/
# python -X utf8 tools/capture13.py [base_url]
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto13')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
HIT = "(() => { const a = document.getElementById('wf-hit'); return { href: a.href, label: a.getAttribute('aria-label'), view: document.getElementById('work-link').href, shown: window.__works().shown, s: +window.__works().s.toFixed(3) }; })()"


def to_work(page, k, n=3):
    top = page.evaluate("document.querySelector('#works').offsetTop")
    h = page.evaluate("document.querySelector('#works').offsetHeight - innerHeight")
    y = top + h * k / (n - 1)
    page.evaluate(f'window.__lenis.scrollTo({y}, {{ immediate: true }})')
    page.wait_for_timeout(2200)


def run(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v_' + name)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir, record_video_size={'width': min(vw, 1280), 'height': int(vh * min(vw, 1280) / vw)})
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?loader', wait_until='networkidle')
    page.wait_for_timeout(5000)
    log = {}
    to_work(page, 0)
    r = page.evaluate("(() => { const r = document.getElementById('wf-hit').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    cx, cy = r[0] + r[2] * 0.62, r[1] + r[3] * 0.45
    log['top_at_center'] = page.evaluate(f"document.elementFromPoint({cx}, {cy}).id")
    log['work0'] = page.evaluate(HIT)
    if not mobile:
        page.mouse.move(cx - 200, cy + 60)
        page.mouse.move(cx, cy, steps=25)
        page.wait_for_timeout(900)
        log['cursor'] = page.evaluate("getComputedStyle(document.getElementById('wf-hit')).cursor")
        page.screenshot(path=f'{OUT}/{name}_hover.png')
        page.mouse.move(cx + 160, cy + 80, steps=30)
        page.wait_for_timeout(200)
        page.screenshot(path=f'{OUT}/{name}_hover_follow.png')
        # リンクの上でホイール → Lenis でスクロールが進むか（切り替えの途中へ）
        y0 = page.evaluate('scrollY')
        for _ in range(8):
            page.mouse.wheel(0, 120); page.wait_for_timeout(60)
        page.wait_for_timeout(1500)
        log['wheel_on_link'] = [y0, page.evaluate('scrollY')]
        log['mid'] = page.evaluate(HIT)
        page.screenshot(path=f'{OUT}/{name}_wheel_mid.png')
        page.mouse.move(10, 10, steps=10)
        # キーボード：VIEW の前の画のリンクにフォーカス
        to_work(page, 1)
        page.evaluate("document.getElementById('wf-hit').focus({ preventScroll: true })")
        page.keyboard.press('Shift+Tab'); page.keyboard.press('Tab')
        page.wait_for_timeout(800)
        log['focus'] = page.evaluate("document.activeElement.id + ' ' + document.activeElement.matches(':focus-visible')")
        log['work1'] = page.evaluate(HIT)
        page.screenshot(path=f'{OUT}/{name}_focus.png')
        with ctx.expect_page() as pop:
            page.keyboard.press('Enter')
        log['enter_opened'] = pop.value.url
        pop.value.close()
    else:
        page.screenshot(path=f'{OUT}/{name}_work1.png')
        y0 = page.evaluate('scrollY')
        page.touchscreen.tap(cx, cy) if False else None
        with ctx.expect_page() as pop:
            page.tap('#wf-hit', position={'x': r[2] * 0.5, 'y': r[3] * 0.5})
        log['tap_opened'] = pop.value.url
        pop.value.close()
        to_work(page, 2)
        log['work2'] = page.evaluate(HIT)
        page.screenshot(path=f'{OUT}/{name}_work3.png')
    page.wait_for_timeout(500)
    vid = page.video.path()
    ctx.close(); b.close()
    shutil.move(vid, f'{OUT}/{name}_hover.webm'); shutil.rmtree(vdir, ignore_errors=True)
    log['errors'] = errs
    return log


with sync_playwright() as p:
    log = {'pc1920': run(p, 'pc1920', 1920, 1080, False), 'sp390': run(p, 'sp390', 390, 844, True)}
print(json.dumps(log, ensure_ascii=False, indent=1))
