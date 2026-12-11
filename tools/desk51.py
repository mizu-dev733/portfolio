# 試作51：机の上の紙に載せる「さっきまで見ていたトップのページ」の画を作る
# 専用の一時プロファイルのヘッドレス Chromium で、トップ（紙A・紙B × PC 1440・スマホ 390、動きなし）を
# 画面の高さの半分ずつ下へずらしながら撮り、縮めて public/desk/<a|b>-<pc|sp>-<nn>.webp に。
# About では、トップで押したときのスクロールにいちばん近い 1 枚だけを読み、押した所に滴（紙A はにじみ・紙B は玉）を描き足す（src/desk-page.js）。
# 枚数と大きさは src/desk-tiles.js に書き出す。
# python -X utf8 tools/desk51.py
import os, io, json
from playwright.sync_api import sync_playwright
from PIL import Image

BASE = 'http://127.0.0.1:5210/'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public', 'desk')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
DEV = {'pc': (1440, 900, False, 720, 1), 'sp': (390, 844, True, 390, 2)}   # vw, vh, mobile, 画の幅, dsf
meta = {}
with sync_playwright() as p:
    for dev, (vw, vh, mobile, tw, dsf) in DEV.items():
        for paper in ('a', 'b'):
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page()
            page.goto(BASE + f'?paper={paper}&motion=off', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(3500)
            H = page.evaluate('document.documentElement.scrollHeight')
            step = vh // 2
            n = (H - vh) // step + 2
            for i in range(n):
                y = min(i * step, H - vh)
                page.evaluate(f'scrollTo(0, {y})')
                page.wait_for_timeout(700)
                im = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
                im = im.resize((tw, round(tw * vh / vw)), Image.LANCZOS)
                path = os.path.join(OUT, f'{paper}-{dev}-{i:02d}.webp')
                assert not os.path.exists(path), path
                im.save(path, 'WEBP', quality=74, method=6)
            meta.setdefault(dev, {}).update({'vw': vw, 'vh': vh, 'step': step, 'w': tw, 'h': round(tw * vh / vw), f'n_{paper}': n})
            print(dev, paper, 'H', H, 'tiles', n)
            ctx.close(); b.close()
js = os.path.join(HERE, '..', 'src', 'desk-tiles.js')
with open(js, 'w', encoding='utf-8') as f:
    f.write('// tools/desk51.py が書き出す：机の紙に載せるトップのページの画（public/desk/）。step＝撮った間隔（画面の高さの半分、CSS px）\n')
    f.write('export const DESK_TILES = ' + json.dumps(meta) + ';\n')
print(json.dumps(meta))
