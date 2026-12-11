# お問い合わせだけ素早く確認（専用の一時プロファイルのヘッドレス）
import sys, os
from playwright.sync_api import sync_playwright
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto4')
vw, vh, mob = (390, 844, True) if (len(sys.argv) > 1 and sys.argv[1] == 'sp') else (1440, 900, False)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11'])
    pg = b.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=3 if mob else 1, is_mobile=mob, has_touch=mob)
    pg.goto('http://127.0.0.1:5210/', wait_until='networkidle'); pg.wait_for_timeout(2500)
    y = pg.evaluate("document.querySelector('#contact').offsetTop")
    pg.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{immediate:true}}) : scrollTo(0,{y})'); pg.wait_for_timeout(3500)
    pg.screenshot(path=f'{OUT}/_q_contact.png')
    print(pg.evaluate('window.__beads()'))
    b.close()
