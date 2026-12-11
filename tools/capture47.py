# 試作 47（「こっち側」の部屋を Blender で作った 360 度画像に差し替え）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto47/
# python -X utf8 tools/capture47.py [sizes=pc1440,sp390] [parts=about,trip,drops]
#  about：About を直接開いた 1 画面目・読む所
#  trip ：トップ（紙A・紙B）→ More about me → About → 戻る の動画（等速と 1/3 の遅回し）。tools/capture45.py の trip と同じ道
#  drops：紙B・動きなし。表の上に小さい滴（逆さまの部屋が映る）と大きい滴（窓が映る）を置いて、拡大（2 倍）
import sys, os, json
from playwright.sync_api import sync_playwright
from PIL import Image

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
PARTS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['about', 'trip', 'drops']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto47')
os.makedirs(OUT, exist_ok=True)
ns = {'__file__': __file__}
src45 = open(os.path.join(os.path.dirname(__file__), 'capture45.py'), encoding='utf-8').read().split('with sync_playwright() as p:')[0]
exec(src45.replace("'proto45'", "'proto47'"), ns)
SIZES = ns['SIZES']
DROPS = {False: [22, 34, 48, 130, 220], True: [20, 30, 44, 120]}


def about(p, name, vw, vh, mobile):
    b, ctx, page, errs = ns['ctx_for'](p, vw, vh, mobile, dsf=1)
    page.goto(BASE + 'about/?debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
    page.wait_for_timeout(3500)
    page.screenshot(path=f'{OUT}/about_{name}_fv.png')
    page.evaluate('window.__lenis ? window.__lenis.scrollTo(innerHeight * 1.05, { immediate: true }) : scrollTo(0, innerHeight * 1.05)')
    page.wait_for_timeout(1800)
    page.screenshot(path=f'{OUT}/about_{name}_intro.png')
    ns['log'][f'about_{name}'] = {'errors': errs[:5]}
    ctx.close(); b.close()


def drops(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ns['ARGS'])
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + '?paper=b&motion=off&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3000)
    ty = page.evaluate("document.querySelector('.record-table').getBoundingClientRect().top + scrollY")
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({ty - vh * 0.15}, {{ immediate: true }}) : scrollTo(0, {ty - vh * 0.15})')
    page.wait_for_timeout(900)
    page.evaluate("(() => { const B = window.__beadsObj(); B.list.filter((b) => !b.pin).forEach((b) => { b.die = true; b.r = 0; }); })()")
    box = page.evaluate("""(dias) => {
      const B = window.__beadsObj();
      const t = document.querySelector('.record-table'); const r = t.getBoundingClientRect();
      const y = r.top + 170; let x = r.left + 16; const gap = Math.max(16, (r.width - 32 - dias.reduce((a, d) => a + d, 0)) / Math.max(1, dias.length - 1));
      dias.forEach((d) => { B.add(x + d / 2, y + scrollY, d / 2, { land: false }); x += d + gap; });
      return [r.left, y - 140, r.width, 280];
    }""", DROPS[mobile])
    page.wait_for_timeout(900)
    x, y, w, h = max(0, box[0]), max(0, box[1]), min(box[2], vw - max(0, box[0])), min(box[3], vh - max(0, box[1]))
    path = f'{OUT}/drops_{name}.png'
    page.screenshot(path=path, clip={'x': x, 'y': y, 'width': w, 'height': h})
    im = Image.open(path)
    k = 2 if not mobile else 1   # スマホは dsf 2 で撮っているので、そのまま 2 倍
    im.resize((im.width * k, im.height * k), Image.LANCZOS).save(f'{OUT}/drops_{name}_x2.png')
    ns['log'][f'drops_{name}'] = {'errors': errs[:5]}
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        if 'about' in PARTS:
            about(p, name, vw, vh, mobile)
        if 'drops' in PARTS:
            drops(p, name, vw, vh, mobile)
        if 'trip' in PARTS:
            for paper in ('a', 'b'):
                ns['trip'](p, name, vw, vh, mobile, paper)
            ns['trip'](p, name, vw, vh, mobile, 'b', slow=3)
        print(name, json.dumps({k: v for k, v in ns['log'].items() if name in k}, ensure_ascii=False))
json.dump(ns['log'], open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
