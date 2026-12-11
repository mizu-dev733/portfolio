# 公開前：OGP の画（1200×630、トップの 1 画面目）を撮る → public/og.jpg（専用の一時プロファイルのヘッドレス Chromium）
import sys
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5211/"
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    page = b.new_context(viewport={'width': 1200, 'height': 630}).new_page()
    page.goto(URL, wait_until='load')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(4000)
    page.screenshot(path='public/og.jpg', type='jpeg', quality=88)
    b.close()
