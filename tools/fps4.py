# スマホ幅で、ファーストビューの fps を落ち着いてから測る（専用の一時プロファイルのヘッドレス）
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    pg.goto('http://127.0.0.1:5210/', wait_until='networkidle')
    out = []
    for t in range(8):
        pg.wait_for_timeout(1000); out.append(pg.evaluate('window.__fps()'))
    print(out)
    b.close()
