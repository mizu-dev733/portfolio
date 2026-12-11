# 試作 36（紙B の水滴に景色をはっきり映す）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto36/
# python -X utf8 tools/capture36.py <tag: before|after> [sizes=pc1440,pc1920,sp390] [base_url]
#  1) 紙B・動きなし：FV の見出しの上・Client work の表の上に直径の違う滴を並べる／Say hello の滴
#  2) 紙B・動きあり：fps（FV・表・Say hello）と短い動画（after のみ。ポインタで景色がわずかに回る・スクロール）
#  3) 読み込み時間（1440、?loader、キャッシュなし、3 回）
import sys, os, json, math
from playwright.sync_api import sync_playwright

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'pc1920', 'sp390']
BASE = sys.argv[3] if len(sys.argv) > 3 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto36')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
DIAS = {False: [36, 50, 64, 80, 100, 130, 160, 200], True: [30, 40, 50, 64, 80, 100, 124]}


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def clip(page, path, x, y, w, h, vw, vh):
    x = max(0, x); y = max(0, y); w = min(w, vw - x); h = min(h, vh - y)
    page.screenshot(path=path, clip={'x': x, 'y': y, 'width': w, 'height': h})


def table_drops(page, mobile):
    return page.evaluate("""(dias) => {
      const B = window.__beadsObj(); B.list.filter((b) => !b.pin).forEach((b) => { b.die = true; b.r = 0; });
      const t = document.querySelector('.record-table'); const r = t.getBoundingClientRect();
      const rows = [...t.querySelectorAll('tbody tr')];
      const y = rows[3].getBoundingClientRect().top + rows[3].getBoundingClientRect().height * 0.5;
      const n = dias.length; let x = r.left + 20; const out = [];
      const gap = (r.width - 40 - dias.reduce((a, d) => a + d, 0)) / (n - 1);
      dias.forEach((d, i) => { const yy = y + (i % 2 ? rows[3].getBoundingClientRect().height * 0.9 : 0);
        B.add(x + d / 2, yy + scrollY, d / 2, { land: false }); out.push([x, yy - d / 2, d]); x += d + gap; });
      return { box: [r.left, y - 140, r.width, 360], drops: out };
    }""", DIAS[mobile])


def hero_drops(page, dias, spread=0.88):
    page.evaluate("""([dias, sp]) => { const B = window.__beadsObj(); B.list.filter((b) => !b.pin).forEach((b) => { b.die = true; b.r = 0; });
      const h = document.querySelector('.hero-title').getBoundingClientRect();
      dias.forEach((d, i) => B.add(h.left + h.width * ((1 - sp) / 2 + sp * i / (dias.length - 1)), h.top + h.height * (i % 2 ? 0.3 : 0.72) + scrollY, d / 2, { land: false })); }""", [dias, spread])


def ctx_for(b, vw, vh, mobile, video=None):
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    return b.new_context(**kw)


def shots(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
    ctx = ctx_for(b, vw, vh, mobile); page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?paper=b&motion=off&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2600)
    pre = f'{OUT}/{TAG}_{name}'; log = {}
    page.screenshot(path=f'{pre}_fv.png')
    hero_drops(page, DIAS[mobile])
    page.wait_for_timeout(700)
    hr = page.evaluate("(() => { const h = document.querySelector('.hero-title').getBoundingClientRect(); return [h.left, h.top, h.width, h.height]; })()")
    clip(page, f'{pre}_hero_drops.png', hr[0] - 20, hr[1] - 60, hr[2] + 40, hr[3] + 120, vw, vh)
    log['hero_box'] = hr
    ty = page.evaluate("document.querySelector('.record-table tbody tr:nth-child(4)').getBoundingClientRect().top + scrollY")
    jump(page, ty - vh * 0.4); page.wait_for_timeout(900)
    info = table_drops(page, mobile); page.wait_for_timeout(700)
    bx = info['box']
    clip(page, f'{pre}_table.png', bx[0] - 10, bx[1], bx[2] + 20, bx[3], vw, vh)
    log['table_box'] = [bx[0] - 10, bx[1]]; log['table_drops'] = info['drops']
    ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
    jump(page, ct); page.wait_for_timeout(2600)
    bd = page.evaluate("(() => { const b = window.__bead; const r = document.getElementById('contact-top').getBoundingClientRect(); return [r.left + b.x, r.top + b.y, b.r * b.scale]; })()")
    R = bd[2]
    clip(page, f'{pre}_hello.png', bd[0] - R * 1.9, bd[1] - R * 1.5, R * 3.8, R * 3.0, vw, vh)
    log['hello_d'] = round(R * 2); log['errors'] = errs
    ctx.close(); b.close()
    return log


def motion(p, name, vw, vh, mobile):
    vid = os.path.join(OUT, '_vid') if TAG == 'after' else None
    b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
    ctx = ctx_for(b, vw, vh, mobile, vid); page = ctx.new_page(); log = {}
    page.goto(BASE + '?paper=b&motion=on&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2500)
    hero_drops(page, DIAS[mobile][:5], 0.7)
    # ポインタを滴から離れた下の方でゆっくり動かす（滴は押さず、景色だけわずかに回る）
    for i in range(70):
        page.mouse.move(vw * (0.5 + 0.45 * math.sin(i / 8)), vh * 0.97, steps=2)
        page.wait_for_timeout(50)
    log['fps_hero'] = page.evaluate('window.__fps()')
    ty = page.evaluate("document.querySelector('.record-table tbody tr:nth-child(4)').getBoundingClientRect().top + scrollY") - vh * 0.4
    for k in range(30):
        page.mouse.wheel(0, ty / 30); page.wait_for_timeout(50)
    page.wait_for_timeout(1000)
    table_drops(page, mobile)
    for i in range(50):
        page.mouse.move(vw * (0.5 + 0.45 * math.sin(i / 8)), vh * 0.98, steps=2); page.wait_for_timeout(50)
    log['fps_table'] = page.evaluate('window.__fps()')
    ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
    jump(page, ct); page.wait_for_timeout(1500)
    for i in range(40):
        page.mouse.move(vw * (0.5 + 0.45 * math.sin(i / 8)), vh * 0.06, steps=2); page.wait_for_timeout(50)
    log['fps_sayhello'] = page.evaluate('window.__fps()')
    path = page.video.path() if vid else None
    ctx.close(); b.close()
    if path:
        dst = os.path.join(OUT, f'{TAG}_{name}_motion.webm')
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(path, dst)
    return log


def load(p, name, vw, vh, mobile):
    out = []
    for _ in range(3):
        b = p.chromium.launch(headless=True, args=ARGS)
        ctx = ctx_for(b, vw, vh, mobile); pg = ctx.new_page()
        cdp = ctx.new_cdp_session(pg); cdp.send('Network.enable'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
        pg.goto(BASE + '?paper=b&loader', wait_until='commit')
        pg.wait_for_function('window.__load && window.__load.ready && window.__load.reveal', timeout=60000)
        out.append(pg.evaluate('({ ready: +(window.__load.ready / 1000).toFixed(2), reveal: +(window.__load.reveal / 1000).toFixed(2) })'))
        b.close()
    return out


with sync_playwright() as p:
    log = {}
    for name in SEL:
        vw, vh, mob = SIZES[name]
        log[f'{name}_shots'] = shots(p, name, vw, vh, mob)
        log[f'{name}_motion'] = motion(p, name, vw, vh, mob)
        if name == 'pc1440':
            log[f'{name}_load'] = load(p, name, vw, vh, mob)
    with open(os.path.join(OUT, f'log_{TAG}.json'), 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
    vd = os.path.join(OUT, '_vid')
    if os.path.isdir(vd):
        for f in os.listdir(vd):
            os.remove(os.path.join(vd, f))
        os.rmdir(vd)
print(json.dumps(log, ensure_ascii=False, indent=1))
