# 試作 21（Say hello の滴を beads.js のほかの滴と同じ作りに）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto21/
# python -X utf8 tools/capture21.py [base_url]
#  1) 紙B：動画（ローディング → FV → Say hello で左右に動かす／スマホは触らずに転がる）とスクショ
#  2) 紙B：動画なしで fps（FV・Say hello）
#  3) 紙A：FV と Say hello（変わっていないことの確認）
#  4) 読み込み時間（1440、紙A・B 3 回ずつ）
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto21')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}


def ctx_for(b, vw, vh, mobile, vdir=None):
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    if vdir:
        kw.update(record_video_dir=vdir, record_video_size={'width': vw if mobile else 1280, 'height': vh if mobile else int(vh * 1280 / vw)})
    return b.new_context(**kw)


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def glide(page, y0, y1, steps=40, ms=30):
    for i in range(steps + 1):
        jump(page, y0 + (y1 - y0) * i / steps)
        page.wait_for_timeout(ms)


def hello_info(page):
    # Say hello の滴：直径（px）と、逆さまに映す割合（beads.js と同じ式：1 − smoothstep(25, 80, 半径)）
    return page.evaluate("""(() => { const b = window.__bead; const R = b.r * b.scale;
      const t = Math.min(1, Math.max(0, (R - 25) / 55)); const flat = t * t * (3 - 2 * t);
      return { d: Math.round(R * 2), invert: +(1 - flat).toFixed(2) }; })()""")


def run(p, name, vw, vh, mobile, video, paper='b'):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v_' + name + paper) if video else None
    ctx = ctx_for(b, vw, vh, mobile, vdir)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    log = {}
    page.goto(BASE + f'?paper={paper}&debug&loader', wait_until='commit')
    pre = f'{OUT}/{name}_{paper}'
    shot = video or paper == 'a'
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    log['reveal_s'] = round(page.evaluate('window.__load.reveal') / 1000, 2)
    log['ready_s'] = round(page.evaluate('window.__load.ready') / 1000, 2)
    page.wait_for_timeout(2600)
    log['fps_hero'] = page.evaluate('window.__fps()')
    if shot: page.screenshot(path=f'{pre}_hero.png')
    log['bead_d_hero'] = page.evaluate('window.__beadsD ? window.__beadsD() : []')
    ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
    glide(page, 0, ct - vh, 30, 20)
    glide(page, ct - vh, ct, 30, 30)
    page.wait_for_timeout(2600)
    if shot: page.screenshot(path=f'{pre}_sayhello.png')
    if paper == 'b': log['hello'] = hello_info(page)
    if not mobile:
        r = page.evaluate("(() => { const r = document.getElementById('contact-top').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        for i, x in enumerate((0.5, 0.2, 0.85, 0.5)):
            page.mouse.move(r[0] + r[2] * x, r[1] + r[3] * 0.56, steps=20)
            page.wait_for_timeout(450)
            if shot and i == 2: page.screenshot(path=f'{pre}_sayhello_moved.png')
        page.mouse.move(5, 5, steps=5)
        page.wait_for_timeout(800)
    else:
        page.wait_for_timeout(1500)
        if shot: page.screenshot(path=f'{pre}_sayhello_moved.png')   # 触らなくても転がる
        page.wait_for_timeout(2500)
        if shot: page.screenshot(path=f'{pre}_sayhello_moved2.png')
    log['fps_sayhello'] = page.evaluate('window.__fps()')
    log['errors'] = errs
    ctx.close()
    if video:
        vids = glob.glob(os.path.join(vdir, '*.webm'))
        if vids:
            shutil.move(vids[0], os.path.join(OUT, f'{name}_{paper}_hero_sayhello.webm'))
        shutil.rmtree(vdir, ignore_errors=True)
    b.close()
    return log


def load_times(p):
    res = {}
    for paper in ('b', 'a'):
        arr = []
        for _ in range(3):
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = ctx_for(b, 1440, 900, False)
            page = ctx.new_page()
            page.goto(BASE + f'?paper={paper}&debug&loader', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            arr.append([round(page.evaluate('window.__load.ready') / 1000, 2), round(page.evaluate('window.__load.reveal') / 1000, 2)])
            ctx.close(); b.close()
        res[paper] = arr   # [準備完了, ページが出る] 秒
    return res


with sync_playwright() as p:
    log = {}
    for name, (vw, vh, mob) in SIZES.items():
        log[f'{name}_b_video'] = run(p, name, vw, vh, mob, True)
        log[f'{name}_b'] = run(p, name, vw, vh, mob, False)
        log[f'{name}_a'] = run(p, name, vw, vh, mob, False, 'a')
    log['load_1440'] = load_times(p)
    with open(os.path.join(OUT, 'log.json'), 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
