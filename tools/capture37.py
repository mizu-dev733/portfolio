# 試作 37（大きい滴の窓の映り込み・滴の結合）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto37/
# python -X utf8 tools/capture37.py <tag: before|after> [sizes=pc1440,pc1920,sp390] [parts=big,merge,fps]
#  big：紙B・動きなし。表と FV の見出しの上に大きい滴（直径 110〜300px）、Say hello の滴。景色を左右に振った 2 枚も
#  merge：紙B・動きあり。大きい滴へ小さい滴が転がって当たる／同じくらいの 2 滴が寄ってくっつく。等速の動画とスロー（0.12 倍）の動画、スローのコマ並べ
#  fps：紙B・動きあり。FV・表・Say hello と、結合を続けている間
import sys, os, json, math
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'pc1920', 'sp390']
PARTS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['big', 'merge', 'fps']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto37')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
BIG = {False: [120, 170, 250], True: [110, 150]}


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def clip(page, path, x, y, w, h, vw, vh):
    x = max(0, x); y = max(0, y); w = min(w, vw - x); h = min(h, vh - y)
    page.screenshot(path=path, clip={'x': x, 'y': y, 'width': w, 'height': h})


def ctx_for(b, vw, vh, mobile, video=None):
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    return b.new_context(**kw)


def open_page(p, vw, vh, mobile, motion, video=None):
    b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
    ctx = ctx_for(b, vw, vh, mobile, video); page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + f'?paper=b&motion={motion}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2600)
    return b, ctx, page, errs


def clear(page):
    page.evaluate("(() => { const B = window.__beadsObj(); B.list.filter((b) => !b.pin).forEach((b) => { b.die = true; b.r = 0; }); })()")


def big_table(page, mobile):
    clear(page)
    return page.evaluate("""(dias) => {
      const B = window.__beadsObj();
      const t = document.querySelector('.record-table'); const r = t.getBoundingClientRect();
      const y = r.top + 170; const n = dias.length; let x = r.left + 10; const out = [];
      const gap = Math.max(30, (r.width - 20 - dias.reduce((a, d) => a + d, 0)) / Math.max(1, n - 1));
      dias.forEach((d) => { B.add(x + d / 2, y + scrollY, d / 2, { land: false }); out.push([x, y - d / 2, d]); x += d + gap; });
      return { box: [r.left, y - 170, r.width, 340], drops: out };
    }""", BIG[mobile])


def shots(p, name, vw, vh, mobile):
    b, ctx, page, errs = open_page(p, vw, vh, mobile, 'off')
    pre = f'{OUT}/{TAG}_{name}'; log = {}
    ty = page.evaluate("document.querySelector('.record-table').getBoundingClientRect().top + scrollY")
    jump(page, ty - vh * 0.15); page.wait_for_timeout(900)
    info = big_table(page, mobile); page.wait_for_timeout(700)
    bx = info['box']
    clip(page, f'{pre}_big.png', bx[0] - 10, bx[1], bx[2] + 20, bx[3], vw, vh)
    log['big_box'] = [bx[0] - 10, bx[1]]; log['big_drops'] = info['drops']
    # 景色を左右に振る（ポインタの位置。動きなしでは回らないので、回した値を直接入れる）
    for k, vx in (('L', -0.11), ('R', 0.11)):
        page.evaluate(f"(() => {{ const B = window.__beadsObj(); B.still = false; B.view.px = {0.5 + vx / 0.22}; B.view.x = {vx}; B.view.t = 0; }})()")
        page.wait_for_timeout(1800)
        clip(page, f'{pre}_big_{k}.png', bx[0] - 10, bx[1], bx[2] + 20, bx[3], vw, vh)
    page.evaluate("(() => { const B = window.__beadsObj(); B.still = true; })()")
    ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
    jump(page, ct); page.wait_for_timeout(2600)
    bd = page.evaluate("(() => { const b = window.__bead; const r = document.getElementById('contact-top').getBoundingClientRect(); return [r.left + b.x, r.top + b.y, b.r * b.scale]; })()")
    R = bd[2]
    clip(page, f'{pre}_hello.png', bd[0] - R * 1.9, bd[1] - R * 1.5, R * 3.8, R * 3.0, vw, vh)
    log['hello_d'] = round(R * 2); log['errors'] = errs
    ctx.close(); b.close()
    return log


MERGE_JS = """([mobile, kind, slow]) => {
  const B = window.__beadsObj();
  B.list.filter((b) => !b.pin).forEach((b) => { b.die = true; b.r = 0; });
  if (slow !== 1 && !B.__wrap) { const s = B.step.bind(B); B.step = (dt, ...a) => s(dt * (window.__slow || 1), ...a); B.__wrap = 1; }
  window.__slow = slow;
  const t = document.querySelector('.record-table').getBoundingClientRect();
  const cx = t.left + t.width * (mobile ? .55 : .5), cy = t.top + 170 + scrollY;
  const k = mobile ? .62 : 1;
  if (kind === 'big') {   // 大きい滴へ小さい滴が転がって当たる
    B.add(cx, cy, 80 * k, { land: false });
    B.add(cx - 80 * k - 120 * k, cy - 14 * k, 26 * k, { land: false, vx: 520 * k });
  } else {                 // 同じくらいの 2 滴が寄ってくっつく
    B.add(cx - 75 * k, cy, 40 * k, { land: false, vx: 170 * k });
    B.add(cx + 75 * k, cy + 10 * k, 34 * k, { land: false, vx: -170 * k });
  }
  return [cx, cy - scrollY, 220 * k];
}"""


def merge(p, name, vw, vh, mobile):
    log = {}
    for mode, slow in (('normal', 1), ('slow', 0.12)):
        vid = os.path.join(OUT, '_vid')
        b, ctx, page, errs = open_page(p, vw, vh, mobile, 'on', vid)
        ty = page.evaluate("document.querySelector('.record-table').getBoundingClientRect().top + scrollY")
        jump(page, ty - vh * 0.15); page.wait_for_timeout(1500)
        for kind in ('big', 'pair'):
            c = page.evaluate(MERGE_JS, [mobile, kind, slow])
            if mode == 'slow':
                # コマ並べ：スローの間、一定の間隔で撮る（シミュレーションでは 1 コマ約 18ms）
                frames = []
                for i in range(35):
                    fp = f'{OUT}/_f{i:02d}.png'
                    clip(page, fp, c[0] - c[2], c[1] - c[2] * 0.62, c[2] * 2, c[2] * 1.24, vw, vh)
                    frames.append(fp); page.wait_for_timeout(150)
                ims = [Image.open(f).convert('RGB') for f in frames]
                w, h = ims[0].size; cols = 7
                sc = 0.5 if mobile else 0.62
                tw, th = int(w * sc), int(h * sc)
                S = Image.new('RGB', (tw * cols + 4 * (cols - 1), (th + 18) * math.ceil(len(ims) / cols)), (255, 255, 255))
                dr = ImageDraw.Draw(S)
                for i, im in enumerate(ims):
                    x = (i % cols) * (tw + 4); y = (i // cols) * (th + 18)
                    S.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 16)); dr.text((x + 2, y + 2), f'{i}', fill=(200, 0, 0))
                S.save(f'{OUT}/{TAG}_{name}_merge_{kind}_strip.png')
                for f in frames:
                    os.remove(f)
            else:
                page.wait_for_timeout(2200)
        page.wait_for_timeout(600)
        path = page.video.path()
        log[mode] = errs
        ctx.close(); b.close()
        dst = os.path.join(OUT, f'{TAG}_{name}_merge_{mode}.webm')
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(path, dst)
    return log


def fps(p, name, vw, vh, mobile):
    b, ctx, page, errs = open_page(p, vw, vh, mobile, 'on')
    log = {}
    for i in range(50):
        page.mouse.move(vw * (0.5 + 0.45 * math.sin(i / 8)), vh * 0.97, steps=2); page.wait_for_timeout(50)
    log['fps_hero'] = page.evaluate('window.__fps()')
    ty = page.evaluate("document.querySelector('.record-table').getBoundingClientRect().top + scrollY")
    jump(page, ty - vh * 0.15); page.wait_for_timeout(1200)
    big_table(page, mobile)
    for i in range(50):
        page.mouse.move(vw * (0.5 + 0.45 * math.sin(i / 8)), vh * 0.98, steps=2); page.wait_for_timeout(50)
    log['fps_big'] = page.evaluate('window.__fps()')
    vals = []
    for r in range(4):
        page.evaluate(MERGE_JS, [mobile, 'big' if r % 2 == 0 else 'pair', 1])
        for i in range(12):
            page.wait_for_timeout(100)
            vals.append(page.evaluate('window.__fps()'))
    log['fps_merge_min'] = min(vals[3:]); log['fps_merge_avg'] = round(sum(vals[3:]) / len(vals[3:]))
    ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
    jump(page, ct); page.wait_for_timeout(1500)
    for i in range(40):
        page.mouse.move(vw * (0.5 + 0.45 * math.sin(i / 8)), vh * 0.06, steps=2); page.wait_for_timeout(50)
    log['fps_sayhello'] = page.evaluate('window.__fps()')
    log['errors'] = errs
    ctx.close(); b.close()
    return log


with sync_playwright() as p:
    lp = os.path.join(OUT, f'log_{TAG}.json')
    log = json.load(open(lp, encoding='utf-8')) if os.path.exists(lp) else {}
    for name in SEL:
        vw, vh, mob = SIZES[name]
        if 'big' in PARTS:
            log[f'{name}_shots'] = shots(p, name, vw, vh, mob)
        if 'merge' in PARTS:
            log[f'{name}_merge'] = merge(p, name, vw, vh, mob)
        if 'fps' in PARTS:
            log[f'{name}_fps'] = fps(p, name, vw, vh, mob)
    with open(lp, 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
    vd = os.path.join(OUT, '_vid')
    if os.path.isdir(vd):
        for f in os.listdir(vd):
            os.remove(os.path.join(vd, f))
        os.rmdir(vd)
print(json.dumps(log, ensure_ascii=False, indent=1))
