# 試作62（右上にいつも出る About）の確認 → shots/proto62/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture62.py [parts=pos,hover,dive,count,shot] [sizes=pc1440,sp390] [tag=]
import sys, os, types, glob, shutil, subprocess
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pos']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
TAG = sys.argv[3] if len(sys.argv) > 3 else ''
OUT = os.path.join(here, '..', 'shots', os.environ.get('OUTD', 'proto62'))
os.makedirs(OUT, exist_ok=True)
URL = 'http://127.0.0.1:5210/'
A = '.top-about'


def sheet(d, out, cols, w):
    fs = sorted(glob.glob(d + '/f*.jpg'))
    if not fs: return
    rows = (len(fs) + cols - 1) // cols
    tmp = d + '/_t'; os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(fs): shutil.copy(f, f'{tmp}/t{i:02d}.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/t%02d.jpg', '-vf', f'scale={w}:-2,tile={cols}x{rows}:padding=4:color=0x222222', '-frames:v', '1', out], check=False)
    shutil.rmtree(tmp, ignore_errors=True)


def open_top(p, name, paper='b'):
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL + f'?paper={paper}', wait_until='commit')
    c5.top_ready(page)
    return b, ctx, page, errs


def pos(p, name):
    for paper in ('b', 'a'):
        b, ctx, page, errs = open_top(p, name, paper)
        page.screenshot(path=f'{OUT}/pos_{name}_{paper}_1top{TAG}.jpg', type='jpeg', quality=85)
        page.evaluate('window.__lenis.scrollTo(document.querySelector("#works").getBoundingClientRect().top + scrollY + innerHeight * 0.4, { immediate: true })')
        page.wait_for_timeout(1500)
        page.screenshot(path=f'{OUT}/pos_{name}_{paper}_2mid{TAG}.jpg', type='jpeg', quality=85)
        c5.to_foot(page)
        page.screenshot(path=f'{OUT}/pos_{name}_{paper}_3foot{TAG}.jpg', type='jpeg', quality=85)
        bb = page.locator(A).bounding_box()
        print(name, paper, 'about box', bb, 'errors', errs[:4], flush=True)
        # About のページでの同じ位置
        if paper == 'b':
            page.goto(URL + 'about/', wait_until='commit'); page.wait_for_timeout(5000)
            page.screenshot(path=f'{OUT}/pos_{name}_4about{TAG}.jpg', type='jpeg', quality=85)
        ctx.close(); b.close()


def hover(p, name):
    if c5.SIZES[name][2]: return
    b, ctx, page, errs = open_top(p, name)
    bb = page.locator(A).bounding_box()
    d = f'{OUT}/hover_{name}'
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + '/*.jpg'): os.remove(f)
    clip = {'x': max(0, bb['x'] - 120), 'y': 0, 'width': min(420, 1440 - max(0, bb['x'] - 120)), 'height': 110}
    page.mouse.move(bb['x'] - 200, bb['y'] + 200)
    page.wait_for_timeout(300)
    page.evaluate('gsap.globalTimeline && 0') if False else None
    page.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2)
    for i in range(14):
        page.screenshot(path=f'{d}/f{i:02d}.jpg', type='jpeg', quality=90, clip=clip)
        page.wait_for_timeout(50)
    page.mouse.move(bb['x'] - 200, bb['y'] + 200)
    for i in range(14, 22):
        page.screenshot(path=f'{d}/f{i:02d}.jpg', type='jpeg', quality=90, clip=clip)
        page.wait_for_timeout(60)
    sheet(d, f'{OUT}/hover_{name}.jpg', 6, 420)
    print('hover errors', errs[:4])
    ctx.close(); b.close()


def dive(p, name):
    mobile = c5.SIZES[name][2]
    for paper, where in [w for w in (('b', 'top'), ('b', 'foot'), ('b', 'none'), ('a', 'top')) if not os.environ.get('ONLY') or w[1] == os.environ['ONLY']]:
        b, ctx, page, errs = open_top(p, name, paper)
        if where == 'foot':
            c5.to_foot(page); page.wait_for_timeout(2000)
        if where == 'none':   # 見えている水玉がないとき（水玉なしの短い切り替え）：確認のため、今ある滴を消す
            page.evaluate('window.__lenis.scrollTo(document.querySelector("#record").getBoundingClientRect().top + scrollY, { immediate: true })')
            page.wait_for_timeout(2500)
            page.evaluate('window.__beadsObj() && window.__beadsObj().clear()')
            page.wait_for_timeout(500)
        d = f'{OUT}/dive_{name}_{paper}_{where}'
        os.makedirs(d, exist_ok=True)
        for f in glob.glob(d + '/*.jpg'): os.remove(f)
        if where == 'none':   # 押す直前にも、見えている滴を隠す（スクロールで生まれる滴があるため）
            if not mobile:   # マウスを先に動かす（なでた跡に滴が生まれるので、それも隠してから押す）
                bb = page.locator(A).bounding_box(); page.mouse.move(bb['x'] + 20, bb['y'] + 22, steps=8); page.wait_for_timeout(800)
            page.evaluate('window.__beadsObj().list.forEach((b) => { b.s = 0; b.sv = 0; b.pin = true; })')
        c5.click(page, A, mobile)
        page.wait_for_function('window.__dive && window.__diveOn', timeout=10000)
        D = 2.3 if mobile else 2.5
        xs = [min(1, i * 0.1 / D) for i in range(int(D * 0.75 / 0.1) + 1)] + [0.9, 1.0]
        for i, x in enumerate(xs):
            page.evaluate(f'window.__dive.pin = {x}')
            page.wait_for_timeout(700 if i == 0 else 300)
            page.screenshot(path=f'{d}/f{i:02d}.jpg', type='jpeg', quality=82)
        page.evaluate('window.__dive.pin = null')
        page.wait_for_function("location.pathname === '/about/' && !window.__diveOn", timeout=30000)
        page.wait_for_timeout(2500)
        page.screenshot(path=f'{OUT}/dive_{name}_{paper}_{where}_about.jpg', type='jpeg', quality=82)
        sheet(d, f'{OUT}/dive_{name}_{paper}_{where}.jpg', 10 if mobile else 6, 180 if mobile else 400)
        print('dive', name, paper, where, errs[:4], flush=True)
        ctx.close(); b.close()


COUNT_JS = '''() => { const B = window.__beadsObj && window.__beadsObj(); if (!B) return null;
  const H = innerHeight, W = innerWidth, sy = scrollY; let n = 0, big = 0;
  for (const b of B.list) { const R = b.r * Math.max(b.s, 0); if (b.die || R < 1.5) continue; const y = b.y - sy;
    if (b.x + R < 0 || b.x - R > W || y + R < 0 || y - R > H) continue; n++; if (R >= 30) big++; }
  return [n, big]; }'''


def count(p, name):
    import json
    b, ctx, page, errs = open_top(p, name, 'b')
    out = []
    spots = [('1 Hero', '0'), ('2 About（ひとこと）', 'document.querySelector(".intro").getBoundingClientRect().top + scrollY - innerHeight * 0.15'),
             ('3 Works 1', 'document.querySelector("#works").getBoundingClientRect().top + scrollY + innerHeight * 0.3'),
             ('4 Works 2', 'document.querySelector("#works").getBoundingClientRect().top + scrollY + innerHeight * 1.3'),
             ('5 Works 3', 'document.querySelector("#works").getBoundingClientRect().top + scrollY + innerHeight * 2.3'),
             ('6 Client work', 'document.querySelector("#record").getBoundingClientRect().top + scrollY'),
             ('7 Say hello（下端）', 'document.documentElement.scrollHeight')]
    for label, y in spots:
        page.evaluate(f'window.__lenis.scrollTo({y}, {{ duration: 1.4 }})')
        page.wait_for_timeout(3200)
        c = page.evaluate(COUNT_JS)
        page.screenshot(path=f'{OUT}/count_{name}_{label.split()[0]}.jpg', type='jpeg', quality=70)
        out.append((label, c))
        print(name, label, c, flush=True)
    json.dump(out, open(f'{OUT}/count_{name}.json', 'w', encoding='utf-8'), ensure_ascii=False)
    ctx.close(); b.close()


def shot(p, name):
    # Works の Portfolio の画：トップの 1 画面目（紙B）を 1600×1000 で撮る
    b = p.chromium.launch(headless=True, args=c5.ARGS)
    ctx = b.new_context(viewport={'width': 1600, 'height': 1000})
    ctx.add_init_script(c5.INIT)
    page = ctx.new_page()
    page.goto(URL + '?paper=b', wait_until='commit')
    c5.top_ready(page)
    page.wait_for_timeout(3000)
    page.screenshot(path=f'{OUT}/_portfolio-top_raw.png')
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        for part in PARTS:
            try: globals()[part](p, name)
            except Exception as e: print('fail', part, name, e, flush=True)
