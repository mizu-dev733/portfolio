# 試作 22（小さい滴がちゃんと逆さまに映るように）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto22/
# python -X utf8 tools/capture22.py <tag: before|after> [base_url]
#  1) 紙B・動きなし：Client work の表に直径の違う滴を並べて拡大／FV の滴／Say hello の滴
#  2) 紙B・動きあり：fps（FV・表・Say hello）
#  3) 紙A：FV（変わっていないことの確認、after のみ）
import sys, os, json
from playwright.sync_api import sync_playwright

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto22')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
if len(sys.argv) > 3: SIZES = {k: v for k, v in SIZES.items() if k in sys.argv[3].split(',')}
DIAS = {False: [40, 56, 72, 90, 110, 130, 160, 200], True: [36, 50, 64, 80, 100, 124]}


def ctx_for(b, vw, vh, mobile):
    return b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)


def jump(page, y):
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')


def clip(page, path, x, y, w, h, vw, vh):
    x = max(0, x); y = max(0, y); w = min(w, vw - x); h = min(h, vh - y)
    page.screenshot(path=path, clip={'x': x, 'y': y, 'width': w, 'height': h})


def table_drops(page, mobile):
    # 表の行の上に、左から直径の小さい順に滴を置く（ページの座標）
    return page.evaluate("""(dias) => {
      const B = window.__beadsObj(); B.list.filter((b) => !b.pin).forEach((b) => { b.die = true; b.r = 0; });
      const t = document.querySelector('.record-table'); const r = t.getBoundingClientRect();
      const rows = [...t.querySelectorAll('tbody tr')];
      const y = rows[3].getBoundingClientRect().top + rows[3].getBoundingClientRect().height * 0.5;
      const n = dias.length; let x = r.left + 30; const out = [];
      const gap = (r.width - 60 - dias.reduce((a, d) => a + d, 0)) / (n - 1);
      dias.forEach((d, i) => { const yy = y + (i % 2 ? rows[3].getBoundingClientRect().height * 0.9 : 0);
        B.add(x + d / 2, yy + scrollY, d / 2, { land: false }); out.push([x, yy - d / 2, d]); x += d + gap; });
      return { box: [r.left, y - 140, r.width, 360], drops: out };
    }""", DIAS[mobile])


def run(p, name, vw, vh, mobile, paper='b', motion='off'):
    b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
    ctx = ctx_for(b, vw, vh, mobile)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    log = {}
    page.goto(BASE + f'?paper={paper}&motion={motion}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2600)
    pre = f'{OUT}/{TAG}_{name}_{paper}'
    if motion == 'off':
        page.screenshot(path=f'{pre}_hero.png')
        if paper == 'a':
            ctx.close(); b.close(); return {'errors': errs}
        # FV：見出しの上の滴（並べ直して、どの大きさでも見えるように）
        page.evaluate("""(dias) => { const B = window.__beadsObj(); B.list.forEach((b) => { b.die = true; b.r = 0; });
          const h = document.querySelector('.hero-title').getBoundingClientRect();
          dias.forEach((d, i) => B.add(h.left + h.width * (0.06 + 0.88 * i / (dias.length - 1)), h.top + h.height * (i % 2 ? 0.3 : 0.72) + scrollY, d / 2, { land: false })); }""", DIAS[mobile])
        page.wait_for_timeout(700)
        hr = page.evaluate("(() => { const h = document.querySelector('.hero-title').getBoundingClientRect(); return [h.left, h.top, h.width, h.height]; })()")
        clip(page, f'{pre}_hero_drops.png', hr[0] - 20, hr[1] - 60, hr[2] + 40, hr[3] + 120, vw, vh)
        # Client work の表
        ty = page.evaluate("document.querySelector('.record-table tbody tr:nth-child(4)').getBoundingClientRect().top + scrollY")
        jump(page, ty - vh * 0.4)
        page.wait_for_timeout(900)
        info = table_drops(page, mobile)
        page.wait_for_timeout(700)
        bx = info['box']
        clip(page, f'{pre}_table.png', bx[0] - 10, bx[1], bx[2] + 20, bx[3], vw, vh)
        log['table_drops'] = info['drops']
        # Say hello
        ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
        jump(page, ct)
        page.wait_for_timeout(2600)
        bd = page.evaluate("(() => { const b = window.__bead; const r = document.getElementById('contact-top').getBoundingClientRect(); return [r.left + b.x, r.top + b.y, b.r * b.scale]; })()")
        R = bd[2]
        clip(page, f'{pre}_hello.png', bd[0] - R * 1.9, bd[1] - R * 1.5, R * 3.8, R * 3.0, vw, vh)
        log['hello_d'] = round(R * 2)
    else:
        page.wait_for_timeout(1500)
        log['fps_hero'] = page.evaluate('window.__fps()')
        ty = page.evaluate("document.querySelector('.record-table').getBoundingClientRect().top + scrollY")
        jump(page, ty - vh * 0.2)
        page.wait_for_timeout(600)
        table_drops(page, mobile)
        # 表の上でなでて、滴を増やしながら測る
        for i in range(40):
            page.mouse.move(vw * (0.3 + 0.4 * (i % 10) / 10), vh * (0.3 + 0.03 * (i // 10)), steps=3)
            page.wait_for_timeout(40)
        page.wait_for_timeout(1200)
        log['fps_table'] = page.evaluate('window.__fps()')
        log['drops_table'] = len(page.evaluate('window.__beadsD()'))
        ct = page.evaluate("document.getElementById('contact').getBoundingClientRect().top + scrollY")
        jump(page, ct)
        page.wait_for_timeout(3000)
        log['fps_sayhello'] = page.evaluate('window.__fps()')
    log['errors'] = errs
    ctx.close(); b.close()
    return log


with sync_playwright() as p:
    log = {}
    for name, (vw, vh, mob) in SIZES.items():
        log[f'{name}_b_shots'] = run(p, name, vw, vh, mob)
        log[f'{name}_b_fps'] = run(p, name, vw, vh, mob, motion='on')
        if TAG == 'after':
            log[f'{name}_a'] = run(p, name, vw, vh, mob, 'a')
    with open(os.path.join(OUT, f'log_{TAG}' + ('_' + sys.argv[3] if len(sys.argv) > 3 else '') + '.json'), 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
