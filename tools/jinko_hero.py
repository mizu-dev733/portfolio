# 「人口のかたち」のレキシス図（年×年齢の濃淡）を Works の全画面用に撮る（専用の一時プロファイルのヘッドレス）
import os, sys
from playwright.sync_api import sync_playwright
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), '..', 'public', 'works')
TMP = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto4', '_jinko')
Y = int(sys.argv[1]) if len(sys.argv) > 1 else 22080
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11'])
    pg = b.new_page(viewport={'width': 1600, 'height': 900}, device_scale_factor=2)
    pg.goto('https://jinko-no-katachi.iegoto.workers.dev/', wait_until='networkidle', timeout=60000)
    pg.wait_for_timeout(2000)
    pg.evaluate('window.scrollTo(0, 21000)'); pg.wait_for_timeout(1500)
    for _ in range(int(sys.argv[2]) if len(sys.argv) > 2 else 1):
        pg.mouse.wheel(0, 540); pg.wait_for_timeout(900)
    pg.wait_for_timeout(1500)
    pg.screenshot(path=f'{TMP}/lexis_full.png')
    b.close()
im = Image.open(f'{TMP}/lexis_full.png').convert('RGB')
# 図の中だけ（軸と注記を外す）。1950–2025 年あたりの濃い斜めの帯
c = im.crop((600 * 2, 128 * 2, 1206 * 2, 808 * 2))
c.save(f'{OUT}/jinko-lexis.jpg', quality=88)
print(c.size)
