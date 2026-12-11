# 試作71：紙の切り替えの丸い見本の素材を、トップの本物の描画（紙B＝beads.js の滴、紙A＝water.js のにじみ）から撮る。
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。文字のない所（1 画面目の上の余白）に滴・にじみを置いて、3 倍で撮る。
# python -X utf8 tools/swatch71.py <出力フォルダ>
import sys, os
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11']
URL = 'http://127.0.0.1:5210/'
CX, CY = 470, 300   # 撮る所（CSS px、1440×900 の 1 画面目の上の余白）

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    # 紙B：滴を 3 つ（大・中・小）。くっつかないように離して置き、落ちて揺れが収まるまで待つ
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=3)
    pg = ctx.new_page(); pg.goto(URL + '?paper=b'); pg.wait_for_timeout(6500)
    pg.evaluate('window.__beadsObj().clear()'); pg.wait_for_timeout(400)
    pg.screenshot(path=f'{OUT}/b_paper.png', clip={'x': CX - 110, 'y': CY - 110, 'width': 220, 'height': 220})   # 滴を置く前の紙（同じ所）
    pg.evaluate(f'''(() => {{ const B = window.__beadsObj(); B.clear();
      B.add({CX - 22}, {CY - 18}, 34, {{ land: false }}); B.add({CX + 40}, {CY + 34}, 21, {{ land: false }}); B.add({CX + 36}, {CY - 46}, 12, {{ land: false }});
      B.add({CX + 300}, {CY}, 40, {{ land: false }}); }})()''')
    pg.wait_for_timeout(3000)
    pg.screenshot(path=f'{OUT}/b_raw.png', clip={'x': CX - 110, 'y': CY - 110, 'width': 220, 'height': 220})
    pg.screenshot(path=f'{OUT}/b_one.png', clip={'x': CX + 300 - 70, 'y': CY - 70, 'width': 140, 'height': 140})
    ctx.close()
    # 紙A：クリックしたときと同じ 4 滴（main.js の 557〜560 行と同じ大きさ・水・顔料）。入りのにじみ（下）に重ならないよう少し上で。
    #   にじみが広がって乾くまでを連番で（見本で押したときに流す）。0 枚目は滴を落とす前の紙
    AX, AY = 640, 205   # 紙の切り替え（右上）と上のラベルに重ならない所
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=3)
    pg = ctx.new_page(); pg.goto(URL + '?paper=a'); pg.wait_for_timeout(7000)
    clip = {'x': AX - 140, 'y': AY - 135, 'width': 280, 'height': 280}
    pg.screenshot(path=f'{OUT}/a_f0.png', clip=clip)
    pg.evaluate(f'''(() => {{ const w = window.__water, h = innerHeight;
      w.drop({AX}, {AY}, 0.085, 1.3, 0.26); w.drop({AX} + h * 0.06, {AY} + h * 0.03, 0.06, 1.1, 0.2);
      w.drop({AX} - h * 0.05, {AY} + h * 0.05, 0.045, 1.0, 0.18); w.drop({AX} + 20, {AY} - 60, 0.045, 1.0, 0.16); }})()''')
    t0 = 0
    for i, t in enumerate((150, 400, 800, 1400, 2400, 4000, 7000), 1):
        pg.wait_for_timeout(t - t0); t0 = t
        pg.screenshot(path=f'{OUT}/a_f{i}.png', clip=clip)
    ctx.close()
    b.close()
print('ok')
