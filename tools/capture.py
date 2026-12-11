# 試作のスクショ・動画・fps を撮る（専用の一時プロファイルのヘッドレス Chromium）
# python -X utf8 tools/capture.py [base_url]
import sys, os, json, time, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto1')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
log = {}


def wheel(page, total, steps=40, wait=35):
    for _ in range(steps):
        page.mouse.wheel(0, total / steps)
        page.wait_for_timeout(wait)


def touch_scroll(page, total, steps=40, wait=30):
    for _ in range(steps):
        page.evaluate(f'window.scrollBy(0, {total / steps})')
        page.wait_for_timeout(wait)


def run(p, name, query, vw, vh, mobile=False, video=False):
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
    page.goto(BASE + query, wait_until='networkidle')
    page.mouse.move(vw * 0.5, vh * 0.5)
    page.wait_for_timeout(600)
    page.screenshot(path=f'{OUT}/{name}_00_open.png')
    page.wait_for_timeout(3200)
    page.screenshot(path=f'{OUT}/{name}_01_hero.png')
    sc = touch_scroll if mobile else wheel
    fpsl = []
    sc(page, vh * 0.9)
    fpsl.append(page.evaluate('window.__fps()'))
    page.wait_for_timeout(700)
    page.screenshot(path=f'{OUT}/{name}_02_scrolling.png')
    sc(page, vh * 0.9)
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{name}_03_intro.png')
    # 章の切り替え（250vh のピン）
    top = page.evaluate("document.querySelector('#flood').offsetTop")
    cur = page.evaluate('scrollY')
    sc(page, top - cur + vh * 0.8, steps=30)
    fpsl.append(page.evaluate('window.__fps()'))
    page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/{name}_04_flood_full.png')
    sc(page, vh * 0.55, steps=20)
    page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/{name}_05_flood_dry.png')
    sc(page, vh * 1.2, steps=30)
    fpsl.append(page.evaluate('window.__fps()'))
    page.wait_for_timeout(1800)
    page.screenshot(path=f'{OUT}/{name}_06_work.png')
    sc(page, vh * 0.8, steps=20)
    page.wait_for_timeout(1800)
    page.screenshot(path=f'{OUT}/{name}_07_work2.png')
    # 止まっているときの fps
    page.wait_for_timeout(1500)
    fpsl.append(page.evaluate('window.__fps()'))
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {'fps_samples': fpsl, 'renderer': gl, 'errors': errs[:10]}
    vpath = page.video.path() if video else None
    ctx.close(); b.close()
    if vpath:
        shutil.move(vpath, f'{OUT}/{name}.webm')


with sync_playwright() as p:
    which = sys.argv[2] if len(sys.argv) > 2 else 'all'
    jobs = [
        ('pc_ai', '?water=ai&paper=warm&fps=1', 1440, 900, False, True),
        ('pc_sumi', '?water=sumi&paper=white&fps=1', 1440, 900, False, True),
        ('sp_ai', '?water=ai&paper=warm&fps=1', 390, 844, True, True),
        ('sp_sumi', '?water=sumi&paper=white&fps=1', 390, 844, True, False),
        ('pc_kanji_ai', '?water=ai&paper=white&hero=kanji', 1440, 900, False, False),
    ]
    for j in jobs:
        if which == 'all' or j[0] in which.split(','):
            run(p, *j)
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
print(json.dumps(log, ensure_ascii=False, indent=1))
