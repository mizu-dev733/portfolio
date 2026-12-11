# 試作 2 のスクショ・動画・fps（専用の一時プロファイルのヘッドレス Chromium）
# python -X utf8 tools/capture2.py [base_url] [pc,sp]
import sys, os, json, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto2')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
log = {}


def scroll_to(page, y, steps=40, wait=30, mobile=False):
    # Lenis があればその慣性で（実際のホイールと同じ動き）、なければ少しずつ
    dur = steps * wait / 1000
    has = page.evaluate('!!window.__lenis')
    if has:
        page.evaluate(f'window.__lenis.scrollTo({y}, {{ duration: {dur}, easing: (t) => 1 - Math.pow(1 - t, 3) }})')
        page.wait_for_timeout(int(dur * 1000) + 60)
        return
    cur = page.evaluate('scrollY')
    d = (y - cur) / steps
    for _ in range(steps):
        page.evaluate(f'window.scrollBy(0, {d})')
        page.wait_for_timeout(wait)


def run(p, name, vw, vh, mobile=False, video=False):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v')
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=3 if mobile else 1,
                        is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir if video else None,
                        record_video_size={'width': vw, 'height': vh} if video else None)
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + '?fps=1', wait_until='networkidle')
    page.mouse.move(vw * 0.5, vh * 0.5)
    page.wait_for_timeout(700)
    page.screenshot(path=f'{OUT}/{name}_01_hero_open.png')
    page.wait_for_timeout(4200)
    page.screenshot(path=f'{OUT}/{name}_02_hero.png')
    fps = {}
    fps['hero_idle'] = page.evaluate('window.__fps()')
    scroll_to(page, vh * 1.1, mobile=mobile)
    fps['scroll'] = page.evaluate('window.__fps()')
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{name}_03_about.png')
    top = page.evaluate("document.querySelector('#works').offsetTop")
    seg = page.evaluate("innerHeight*1.3")
    scroll_to(page, top + 2, mobile=mobile)
    page.wait_for_timeout(1800)
    page.screenshot(path=f'{OUT}/{name}_04_work1.png')
    # 1 → 2（途中を数枚）
    tgt = top + seg * 0.5
    scroll_to(page, tgt, steps=25, wait=30, mobile=mobile)
    for k, w in enumerate([200, 450, 700]):
        page.wait_for_timeout(w if k == 0 else w - [200, 450, 700][k - 1])
        page.screenshot(path=f'{OUT}/{name}_05_trans_{k}.png')
    fps['transition'] = page.evaluate('window.__fps()')
    scroll_to(page, top + seg * 1.0, steps=20, mobile=mobile)
    page.wait_for_timeout(2200)
    page.screenshot(path=f'{OUT}/{name}_06_work2.png')
    scroll_to(page, top + seg * 1.5, steps=25, mobile=mobile)
    page.wait_for_timeout(500)
    page.screenshot(path=f'{OUT}/{name}_07_trans2.png')
    scroll_to(page, top + seg * 2.0, steps=20, mobile=mobile)
    page.wait_for_timeout(2000)
    page.screenshot(path=f'{OUT}/{name}_08_work3.png')
    scroll_to(page, top + seg * 3.0, steps=40, mobile=mobile)
    page.wait_for_timeout(2200)
    page.screenshot(path=f'{OUT}/{name}_09_work4.png')
    # お問い合わせ＋フッター
    ctop = page.evaluate("document.querySelector('#contact').offsetTop")
    scroll_to(page, ctop, steps=30, mobile=mobile)
    page.wait_for_timeout(500)
    page.screenshot(path=f'{OUT}/{name}_10_contact_land.png')
    page.wait_for_timeout(2200)
    page.screenshot(path=f'{OUT}/{name}_11_contact.png')
    fps['contact'] = page.evaluate('window.__fps()')
    if not mobile:
        # ポインタで揺らす
        for i in range(24):
            page.mouse.move(vw * (0.35 + 0.012 * i), vh * (0.3 + 0.004 * i))
            page.wait_for_timeout(16)
        page.wait_for_timeout(150)
        page.screenshot(path=f'{OUT}/{name}_12_contact_pointer.png')
        page.wait_for_timeout(1200)
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {'fps': fps, 'renderer': gl, 'errors': errs[:10]}
    vpath = page.video.path() if video else None
    ctx.close(); b.close()
    if vpath:
        shutil.move(vpath, f'{OUT}/{name}.webm')


with sync_playwright() as p:
    which = sys.argv[2] if len(sys.argv) > 2 else 'pc,sp'
    jobs = [('pc', 1440, 900, False, True), ('sp', 390, 844, True, True)]
    for j in jobs:
        if j[0] in which.split(','):
            run(p, *j)
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
print(json.dumps(log, ensure_ascii=False, indent=1))
