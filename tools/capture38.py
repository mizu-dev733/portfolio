# 試作 38（紙A の水彩のにじみを本物らしく）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto38/
# python -X utf8 tools/capture38.py <tag: before|after> [sizes=pc1440,sp390] [parts=lab,video,fps]
#  lab：文字を隠した紙の上で 5 つ（縁の濃さ・乾いて明るく・粒状化・にじみの花・濡れた紙と乾いた紙）を同時に落とし、
#       0.6 / 3.5 / 7.5 / 11 / 20 秒で撮る（にじみの花の澄んだ水は 6.5 秒）（拡大スクショ）。濡れている間と乾いた後の明るさも測る
#  video：ページを開く（ローディング・FV）→ なでる → スクロール → 止まって乾くまでの等速の動画（早回しは ffmpeg で 4 倍）
#  fps：なでる・スクロールの間の fps と、読み込みの時刻
import sys, os, json, shutil, subprocess
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageStat

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
PARTS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['lab', 'video', 'fps']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto38')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
TIMES = [0.6, 3.5, 7.5, 11.0, 20.0]   # 濡れている／乾きかけ／花の直後／しめって乾いていく／乾いた後


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def open_page(p, vw, vh, mobile, video=None, wait=2600):
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    ctx = b.new_context(**kw); page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?paper=a&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    if wait:
        page.wait_for_timeout(wait)
    return b, ctx, page, errs


# 5 つの区画（画面に対する中心 x, y）。PC は横 1 列、スマホは 2 列 × 3 段
CELLS = {
    False: {'edge': (.1, .5), 'gran': (.3, .5), 'bloom': (.5, .5), 'wiw': (.7, .5), 'wod': (.9, .5)},
    True: {'edge': (.27, .2), 'gran': (.73, .2), 'bloom': (.27, .5), 'wiw': (.73, .5), 'wod': (.5, .8)},
}
LAB_JS = """([cells, mobile]) => { (async () => {
  const W = window.__water; const w = innerWidth, h = innerHeight;
  const P = (k) => [cells[k][0] * w, cells[k][1] * h];
  const s = mobile ? .62 : 1;
  const sl = (ms) => new Promise((r) => setTimeout(r, ms));
  // 1 縁が濃くなる：ふつうの藍の 1 滴
  W.drop(...P('edge'), .085 * s, 1.3, .32);
  // 3 粒状化：顔料の多い 1 滴
  W.drop(...P('gran'), .085 * s, 1.3, .7);
  // 4 にじみの花：藍の 1 滴 → 乾きかけに澄んだ水
  W.drop(...P('bloom'), .085 * s, 1.3, .36);
  // 5 濡れた紙（左上）：澄んだ水で濡らしてから藍を落とす／乾いた紙（右下の区画）：乾いた紙にそのまま
  W.drop(...P('wiw'), .1 * s, 1.5, 0);
  await sl(250);
  W.drop(...P('wiw'), .035 * s, .7, .5);
  W.drop(...P('wod'), .035 * s, .7, .5);
  await sl(6250);
  const [bx, by] = P('bloom');
  W.drop(bx + 6, by - 4, .04 * s, 1.1, 0);
})(); }"""


def lab(p, name, vw, vh, mobile):
    b, ctx, page, errs = open_page(p, vw, vh, mobile, wait=4500)
    page.add_style_tag(content='body > *:not(#water){opacity:0 !important} #water{opacity:1 !important}')
    jump(page, vh * 2.2); page.wait_for_timeout(400)
    # 比較のため、跡が時間で薄れる処理は止める（乾いて明るくなる分だけを見る）
    page.evaluate('window.__water.clear(); window.__water.keep = true'); page.wait_for_timeout(300)
    cells = CELLS[mobile]
    page.evaluate(LAB_JS, [cells, mobile])
    t0 = 0.0; log = {'cells': {}}
    cw = vw * (0.19 if not mobile else 0.46); ch = vh * (0.42 if not mobile else 0.28)
    import time
    start = time.time()
    for T in TIMES:
        dt = T - (time.time() - start)
        if dt > 0:
            page.wait_for_timeout(dt * 1000)
        full = f'{OUT}/_full.png'
        page.screenshot(path=full)
        im = Image.open(full).convert('RGB'); sc = im.size[0] / vw
        for k, (cx, cy) in cells.items():
            box = [int((cx * vw - cw / 2) * sc), int((cy * vh - ch / 2) * sc), int((cx * vw + cw / 2) * sc), int((cy * vh + ch / 2) * sc)]
            c = im.crop(box)
            c.save(f'{OUT}/{TAG}_{name}_{k}_{T:g}s.png')
            # 中心の円（半径はセル幅の 1/5）の平均の明るさ
            r = int(cw * sc * 0.18); m = c.crop((c.size[0] // 2 - r, c.size[1] // 2 - r, c.size[0] // 2 + r, c.size[1] // 2 + r))
            log['cells'].setdefault(k, {})[f'{T:g}s'] = [round(v) for v in ImageStat.Stat(m).mean]
        os.remove(full)
    log['errors'] = errs
    ctx.close(); b.close()
    return log


def stroke(page, vw, vh, y0, n=60):
    import math
    for i in range(n):
        t = i / n
        page.mouse.move(vw * (0.12 + 0.76 * t), y0 + vh * 0.12 * math.sin(t * 7), steps=1)
        page.wait_for_timeout(16)


def video(p, name, vw, vh, mobile):
    vid = os.path.join(OUT, '_vid')
    b, ctx, page, errs = open_page(p, vw, vh, mobile, video=vid, wait=0)
    log = {'load': page.evaluate('({...window.__load})')}
    page.wait_for_timeout(4200)                        # ローディングと FV のにじみ
    stroke(page, vw, vh, vh * 0.62)                    # なでる
    page.wait_for_timeout(1500)
    for i in range(40):                                # スクロール
        page.mouse.wheel(0, 45); page.wait_for_timeout(30)
    page.wait_for_timeout(7000)                        # 止まって乾く
    path = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/{TAG}_{name}_flow.webm'; shutil.move(path, dst)
    fast = f'{OUT}/{TAG}_{name}_flow_x4.webm'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', dst, '-filter:v', 'setpts=0.25*PTS', '-an', fast], check=False)
    shutil.rmtree(vid, ignore_errors=True)
    log['errors'] = errs
    return log


def fps(p, name, vw, vh, mobile):
    b, ctx, page, errs = open_page(p, vw, vh, mobile, wait=1500)
    log = {'load': page.evaluate('({...window.__load})')}
    out = []
    for r in range(3):
        stroke(page, vw, vh, vh * 0.6, 40)
        out.append(page.evaluate('window.__fps()'))
        for i in range(30):
            page.mouse.wheel(0, 60); page.wait_for_timeout(16)
        out.append(page.evaluate('window.__fps()'))
    page.wait_for_timeout(8000)
    out.append(page.evaluate('window.__fps()'))
    log['fps'] = out
    log['errors'] = errs
    ctx.close(); b.close()
    return log


with sync_playwright() as p:
    res = {}
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        r = res.setdefault(name, {})
        if 'lab' in PARTS: r['lab'] = lab(p, name, vw, vh, mobile)
        if 'video' in PARTS: r['video'] = video(p, name, vw, vh, mobile)
        if 'fps' in PARTS: r['fps'] = fps(p, name, vw, vh, mobile)
    lp = f'{OUT}/log_{TAG}.json'
    old = json.load(open(lp, encoding='utf-8')) if os.path.exists(lp) else {}
    for k, v in res.items(): old.setdefault(k, {}).update(v)
    json.dump(old, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False)[:3000])
