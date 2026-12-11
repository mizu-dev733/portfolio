# 試作 39（紙の切り替えの円の中の試し塗りを、ページの表現＝試作36〜38 に合わせる）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto39/
# python -X utf8 tools/capture39.py <tag: before|after> [sizes=pc1440,sp390] [parts=zoom,video,fps]
#  zoom：ファーストビュー右上（スマホは左下）の円 2 つを 0.8 / 2.5 / 5 / 9 秒で拡大。なでた後・押した瞬間も。
#        ページの表現の見本として、紙A は見出しのにじみ、紙B は見出しの滴の所も切り出す
#  video：円の所を 8 秒（なでる・押すを含む）
#  fps：待機中（何もしない 3 秒×3）の fps
import sys, os, json, shutil
from playwright.sync_api import sync_playwright

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
PARTS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['zoom', 'video', 'fps']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto39')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
HS = '.ps-hero .ps-pair'


def open_page(p, vw, vh, mobile, paper='a', video=None):
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=3, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    ctx = b.new_context(**kw); page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    return b, ctx, page, errs


def zoom(page, path, sel=HS, pad=8):
    bb = page.locator(sel).first.bounding_box()
    page.screenshot(path=path, clip={'x': bb['x'] - pad, 'y': bb['y'] - pad, 'width': bb['width'] + pad * 2, 'height': bb['height'] + pad * 2})


def stroke(page, sel):
    bb = page.locator(sel).bounding_box()
    for k in range(12):
        x = bb['x'] + 6 + (k % 6) * (bb['width'] - 12) / 5
        page.mouse.move(x, bb['y'] + bb['height'] * (0.38 + 0.24 * (k // 6)), steps=3)
        page.wait_for_timeout(50)


def zooms(p, name, vw, vh, mobile):
    log = {}
    for paper in ('a', 'b'):
        b, ctx, page, errs = open_page(p, vw, vh, mobile, paper)
        t0 = 0
        for t in (0.8, 2.5, 5.0, 9.0):
            page.wait_for_timeout(int((t - t0) * 1000)); t0 = t
            zoom(page, f'{OUT}/{TAG}_{name}_{paper}_sw_{t:.1f}s.png')
        # ページの表現の見本（同じ画面の見出しの所）
        page.screenshot(path=f'{OUT}/{TAG}_{name}_{paper}_page.png')
        if not mobile:
            stroke(page, HS + ' [data-paper="a"]'); page.wait_for_timeout(500)
            zoom(page, f'{OUT}/{TAG}_{name}_{paper}_sw_stroke_a.png')
            stroke(page, HS + ' [data-paper="b"]'); page.wait_for_timeout(200)
            zoom(page, f'{OUT}/{TAG}_{name}_{paper}_sw_stroke_b.png')
            page.mouse.move(5, 5)
        log[paper] = {'errors': errs}
        ctx.close(); b.close()
    return log


def video(p, name, vw, vh, mobile):
    vid = os.path.join(OUT, '_v'); shutil.rmtree(vid, ignore_errors=True)
    b, ctx, page, errs = open_page(p, vw, vh, mobile, 'a', video=vid)
    page.wait_for_timeout(5000)
    if not mobile:
        stroke(page, HS + ' [data-paper="a"]'); page.wait_for_timeout(600)
        stroke(page, HS + ' [data-paper="b"]'); page.wait_for_timeout(1500)
    page.locator(HS + ' [data-paper="b"]').click() if not mobile else page.locator(HS + ' [data-paper="b"]').tap()
    page.wait_for_timeout(6000)
    path = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/{TAG}_{name}_video.webm'; shutil.move(path, dst); shutil.rmtree(vid, ignore_errors=True)
    return {'errors': errs}


def fps(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    out = {}
    for paper in ('a', 'b'):
        page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(4000)
        v = []
        for i in range(3):
            page.wait_for_timeout(3000); v.append(page.evaluate('window.__fps()'))
        out[paper] = v
    ctx.close(); b.close()
    return {'idle_fps': out, 'errors': errs}


with sync_playwright() as p:
    res = {}
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        r = res.setdefault(name, {})
        if 'zoom' in PARTS: r['zoom'] = zooms(p, name, vw, vh, mobile)
        if 'video' in PARTS: r['video'] = video(p, name, vw, vh, mobile)
        if 'fps' in PARTS: r['fps'] = fps(p, name, vw, vh, mobile)
    lp = f'{OUT}/log_{TAG}.json'
    old = json.load(open(lp, encoding='utf-8')) if os.path.exists(lp) else {}
    for k, v in res.items(): old.setdefault(k, {}).update(v)
    json.dump(old, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False)[:3000])
