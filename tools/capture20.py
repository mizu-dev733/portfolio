# 試作 20（紙B の水滴をもっとリアルに：HDRI の映り込み・いびつな形・紙が透ける）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto18/
# python -X utf8 tools/capture20.py [base_url]
#  1) 紙B：通しの動画（ローディング → FV → なでる → Works → Say hello → ページ移動）とスクショ
#  2) 紙A：ファーストビューと Works と Say hello（変わっていないことの確認）
#  3) fps（動画なし）：FV・なでる・Works の切り替え・ページ移動・Say hello
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto20')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}


def ctx_for(b, vw, vh, mobile, vdir=None):
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    if vdir:
        kw.update(record_video_dir=vdir, record_video_size={'width': vw if mobile else 1280, 'height': vh if mobile else int(vh * 1280 / vw)})
    return b.new_context(**kw)


def top_of(page, sel):
    return page.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top + scrollY")


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def glide(page, y0, y1, steps=40, ms=30):
    for i in range(steps + 1):
        jump(page, y0 + (y1 - y0) * i / steps)
        page.wait_for_timeout(ms)


def stroke(page, vw, vh, n=60):
    # なでる：ゆるい S 字に横切って、最後は滴の近くを押して転がす
    import math
    for i in range(n):
        t = i / (n - 1)
        x = vw * (0.12 + 0.76 * t)
        y = vh * (0.42 + 0.18 * math.sin(t * 6.2))
        page.mouse.move(x, y)
        page.wait_for_timeout(16)


def fps_mid(page, ms):
    page.wait_for_timeout(ms)
    return page.evaluate('window.__fps()')


def run_b(p, name, vw, vh, mobile, video, paper='b'):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v_' + name) if video else None
    ctx = ctx_for(b, vw, vh, mobile, vdir)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    log = {}
    page.goto(BASE + f'?paper={paper}&debug&loader', wait_until='commit')
    pre = f'{OUT}/{name}_{paper}'
    shot = video or paper == 'a'
    if shot:
        page.wait_for_timeout(700); page.screenshot(path=f'{pre}_load1_falling.png')
        page.wait_for_timeout(450); page.screenshot(path=f'{pre}_load2_bead.png')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    log['reveal_s'] = round(page.evaluate('window.__load.reveal') / 1000, 2)
    log['ready_s'] = round(page.evaluate('window.__load.ready') / 1000, 2)
    log['fps_hero'] = fps_mid(page, 2600)
    if shot: page.screenshot(path=f'{pre}_hero.png')
    log['bead_d'] = page.evaluate('window.__beadsD ? window.__beadsD() : []')
    # なでる
    stroke(page, vw, vh)
    log['fps_stroke'] = page.evaluate('window.__fps()')
    page.wait_for_timeout(900)
    if shot: page.screenshot(path=f'{pre}_stroke.png')
    # 2 回目：今ある滴を押して転がす
    for i in range(30):
        page.mouse.move(vw * (0.2 + 0.6 * i / 29), vh * 0.62)
        page.wait_for_timeout(16)
    page.wait_for_timeout(700)
    if shot: page.screenshot(path=f'{pre}_stroke2_roll.png')
    # Works（作品の切り替えの途中）
    wt = top_of(page, '#works')
    glide(page, 0, wt, 25, 30)
    page.wait_for_timeout(500)
    h = page.evaluate("document.getElementById('works').offsetHeight") - vh
    glide(page, wt, wt + h * 0.32, 30, 30)
    log['fps_works'] = page.evaluate('window.__fps()')
    if shot: page.screenshot(path=f'{pre}_works_switch.png')
    glide(page, wt + h * 0.32, wt + h * 0.5, 20, 30)
    page.wait_for_timeout(900)
    if shot: page.screenshot(path=f'{pre}_works.png')
    log['bead_d_works'] = page.evaluate('window.__beadsD ? window.__beadsD() : []')
    if not mobile:
        # 作品の画の上にマウス：「View ↗」の大きさ（紙A・紙B）
        hr = page.evaluate("(() => { const r = document.getElementById('wf-hit').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        page.mouse.move(hr[0] + hr[2] * 0.3, hr[1] + hr[3] * 0.5, steps=8)
        page.mouse.move(hr[0] + hr[2] * 0.5, hr[1] + hr[3] * 0.5, steps=12)
        page.wait_for_timeout(1200)
        log['view'] = page.evaluate("(() => { const e = document.getElementById('wf-cursor'); const r = e.getBoundingClientRect(); const c = getComputedStyle(e); return { font: c.fontSize, scale: c.scale, w: Math.round(r.width), h: Math.round(r.height) }; })()")
        if shot: page.screenshot(path=f'{pre}_works_hover.png')
        page.mouse.move(5, vh * 0.5, steps=6)
    # Say hello
    ct = top_of(page, '#contact')
    glide(page, ct - vh, ct, 30, 30)
    page.wait_for_timeout(2600)
    if shot: page.screenshot(path=f'{pre}_sayhello.png')
    if not mobile:
        r = page.evaluate("(() => { const r = document.getElementById('contact-top').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        for x in (0.5, 0.25, 0.8, 0.5):
            page.mouse.move(r[0] + r[2] * x, r[1] + r[3] * 0.56, steps=20)
            page.wait_for_timeout(400)
    else:
        page.wait_for_timeout(1500)
    log['fps_sayhello'] = page.evaluate('window.__fps()')
    if shot: page.screenshot(path=f'{pre}_sayhello_moved.png')
    # ページ移動（フッターの Top）：水の膜が覆って、はじかれて引く
    page.mouse.move(5, 5)
    page.evaluate("document.querySelector('.cf-list a[href=\"#hero\"]').click()")
    shots = [(330, 'wipe1_cover'), (300, 'wipe2_full'), (380, 'wipe3_beads'), (250, 'wipe4_beads_small'), (500, 'wipe5_done')]
    fl = []
    for ms, tag in shots:
        page.wait_for_timeout(ms)
        fl.append(page.evaluate('window.__fps()'))
        if shot and paper == 'b': page.screenshot(path=f'{pre}_{tag}.png')
    log['fps_wipe'] = min(fl[1:4])
    page.wait_for_timeout(1200)
    log['errors'] = errs
    ctx.close()
    if video:
        vids = glob.glob(os.path.join(vdir, '*.webm'))
        if vids:
            shutil.move(vids[0], os.path.join(OUT, f'{name}_b_all.webm'))
        shutil.rmtree(vdir, ignore_errors=True)
    b.close()
    return log


def run_a(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = ctx_for(b, vw, vh, mobile)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + '?paper=a&debug&loader', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    log = {'reveal_s': round(page.evaluate('window.__load.reveal') / 1000, 2), 'ready_s': round(page.evaluate('window.__load.ready') / 1000, 2)}
    page.wait_for_timeout(3000)
    page.screenshot(path=f'{OUT}/{name}_a_hero.png')
    log['fps_hero'] = page.evaluate('window.__fps()')
    log['beads_canvas'] = page.evaluate("!!document.querySelector('canvas.beads')")
    log['errors'] = errs
    ctx.close(); b.close()
    return log


with sync_playwright() as p:
    log = {}
    for name, (vw, vh, mob) in SIZES.items():
        log[f'{name}_b_video'] = run_b(p, name, vw, vh, mob, True)
        log[f'{name}_b'] = run_b(p, name, vw, vh, mob, False)   # 動画なしで fps を測り直す
        log[f'{name}_a'] = run_b(p, name, vw, vh, mob, False, 'a')
    with open(os.path.join(OUT, 'log.json'), 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
