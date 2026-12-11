# 試作 27（紙の切り替え＝紙の見本 2 枚＋試し塗り）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto27/
# python -X utf8 tools/capture27.py [base_url] [quick]
import sys, os, json, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
QUICK = len(sys.argv) > 2
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto27')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}


def watch(page, ms, pre=None, marks=()):
    vals, t = [], 0
    while t < ms:
        page.wait_for_timeout(100); t += 100
        vals.append(page.evaluate('window.__fps()'))
        if pre and t in marks:
            page.screenshot(path=f'{pre}_{t:04d}ms.png')
    return vals


def zoom(page, sel, path, pad=26):
    bb = page.locator(sel).first.bounding_box()
    page.screenshot(path=path, clip={'x': bb['x'] - pad, 'y': bb['y'] - pad, 'width': bb['width'] + pad * 2, 'height': bb['height'] + pad * 2})


def run(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v')
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    if not QUICK:
        kw.update(record_video_dir=vdir, record_video_size={'width': vw if mobile else 1280, 'height': vh if mobile else int(vh * 1280 / vw)})
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?paper=a&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2500)
    log = {}
    pre = f'{OUT}/{name}'
    hs = '.ps-hero'
    # 静止（ページ全体と、見本の拡大）
    page.screenshot(path=f'{pre}_1_still_page.png')
    zoom(page, hs, f'{pre}_1_still_zoom.png')
    log['idle_fps'] = watch(page, 1500)
    page.wait_for_timeout(1500)
    zoom(page, hs, f'{pre}_1_still_zoom_3s.png')
    # ホバー／なでる（紙A の紙片の中を往復）
    if not mobile:
        bb = page.locator(hs + ' [data-paper="a"]').bounding_box()
        for k in range(14):
            x = bb['x'] + 8 + (k % 7) * (bb['width'] - 16) / 6
            page.mouse.move(x, bb['y'] + bb['height'] * (0.35 + 0.3 * (k // 7)), steps=3)
            page.wait_for_timeout(60)
        page.wait_for_timeout(400)
        zoom(page, hs, f'{pre}_2_hover_a.png')
        bb = page.locator(hs + ' [data-paper="b"]').bounding_box()
        for k in range(10):
            page.mouse.move(bb['x'] + bb['width'] * (0.5 + 0.35 * (k % 2)), bb['y'] + bb['height'] * (0.3 + 0.04 * k), steps=3)
            page.wait_for_timeout(60)
        zoom(page, hs, f'{pre}_2_hover_b.png')
        page.wait_for_timeout(600)
    # 押す：A → B（押した瞬間〜切り替え）
    el = page.locator(hs + ' [data-paper="b"]')
    # 下の紙片は、のぞいている端を押す（A は左端、B は右端）
    pos = {'x': 8, 'y': 23} if el is not None and 'data-paper="a"' in str(el) else {'x': 38, 'y': 23}
    if mobile: el.tap(position=pos)
    else: el.click(position=pos)
    page.wait_for_timeout(120)
    zoom(page, hs, f'{pre}_3_press_b_0120ms.png')
    log['a_to_b_fps'] = watch(page, 1700, pre + '_3_ab', (300, 600, 1000, 1500))
    page.wait_for_timeout(1500)
    zoom(page, hs, f'{pre}_4_after_b_zoom.png')
    page.screenshot(path=f'{pre}_4_after_b_page.png')
    log['paper_b'] = page.evaluate("document.documentElement.classList.contains('paper-b')")
    log['pressed_sync'] = page.evaluate("[...document.querySelectorAll('.paper-switch button')].map(b=>b.dataset.paper+':'+b.getAttribute('aria-pressed'))")
    # フッターで B → A
    page.evaluate("window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })")
    page.wait_for_timeout(1500)
    zoom(page, '.ps-foot', f'{pre}_5_foot_b.png')
    page.screenshot(path=f'{pre}_5_foot_page.png')
    el = page.locator('.ps-foot [data-paper="a"]')
    # 下の紙片は、のぞいている端を押す（A は左端、B は右端）
    pos = {'x': 8, 'y': 23} if el is not None and 'data-paper="a"' in str(el) else {'x': 38, 'y': 23}
    if mobile: el.tap(position=pos)
    else: el.click(position=pos)
    log['foot_b_to_a_fps'] = watch(page, 1700, pre + '_6_foot_ba', (300, 1000))
    page.wait_for_timeout(1500)
    zoom(page, '.ps-foot', f'{pre}_6_foot_after_a.png')
    log['paper_b_after'] = page.evaluate("document.documentElement.classList.contains('paper-b')")
    # キーボード：Tab でフォーカス、矢印で切り替え
    page.locator('.ps-foot [data-paper="a"]').focus()
    page.keyboard.press('ArrowRight')
    page.wait_for_timeout(2600)
    log['kbd_paper_b'] = page.evaluate("document.documentElement.classList.contains('paper-b')")
    log['kbd_focus'] = page.evaluate("document.activeElement.dataset.paper")
    log['errors'] = errs
    vpath = None if QUICK else page.video.path()
    ctx.close(); b.close()
    if vpath: shutil.move(vpath, f'{OUT}/{name}_swatch.webm')
    # 動きを減らす設定
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto(BASE + '?paper=a', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2000)
    zoom(page, hs, f'{pre}_7_reduced.png')
    ctx.close(); b.close()
    return log


with sync_playwright() as p:
    res = {}
    for name, (vw, vh, mobile) in SIZES.items():
        res[name] = run(p, name, vw, vh, mobile)
        print(name, json.dumps(res[name], ensure_ascii=False))
    json.dump(res, open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
