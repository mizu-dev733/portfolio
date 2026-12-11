# 紙の見比べ：rosca.jp/about と試作 4 のファーストビューを並べる（専用の一時プロファイルのヘッドレス）
import os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageStat
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto4')
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900})
    pg.goto('https://rosca.jp/about/', wait_until='networkidle', timeout=60000); pg.wait_for_timeout(3000)
    pg.screenshot(path=f'{OUT}/_rosca_full.png')
    pg.goto('http://127.0.0.1:5210/?loader', wait_until='networkidle'); pg.wait_for_timeout(6500)
    pg.screenshot(path=f'{OUT}/pc_02_hero.png')
    b.close()
r = Image.open(f'{OUT}/_rosca_full.png').convert('RGB'); o = Image.open(f'{OUT}/pc_02_hero.png').convert('RGB')
rc = r.crop((900, 500, 1300, 800)); oc = o.crop((900, 150, 1300, 450))
for n, c in (('rosca', rc), ('proto4', oc)):
    s = ImageStat.Stat(c); print(n, [round(x, 1) for x in s.mean], [round(x, 2) for x in s.stddev])
W = 1440
out = Image.new('RGB', (W * 2 + 20, 900 + 40 + 600 + 40), 'white'); d = ImageDraw.Draw(out)
out.paste(r, (0, 40)); out.paste(o, (W + 20, 40))
out.paste(rc.resize((800, 600), Image.NEAREST), (0, 980)); out.paste(oc.resize((800, 600), Image.NEAREST), (W + 20, 980))
d.text((10, 10), 'rosca.jp/about (1440)', fill='black'); d.text((W + 30, 10), 'proto 4 hero (1440)', fill='black')
d.text((10, 950), 'crop 400x300, x2', fill='black'); d.text((W + 30, 950), 'crop 400x300, x2', fill='black')
out.save(f'{OUT}/paper_vs_rosca.png')
