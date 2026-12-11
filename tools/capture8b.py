# 試作 8（Client work：見出し＋説明を左に sticky）のスクショ。専用の一時プロファイルのヘッドレス Chromium → shots/proto8/
# python -X utf8 tools/capture8b.py [base_url]
import sys, os
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto8')
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    for name, vw, vh, mobile in [('pc1920', 1920, 1080, False), ('sp', 390, 844, True)]:
        b = p.chromium.launch(headless=True, args=['--enable-unsafe-swiftshader'])
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(3000)
        r = page.evaluate("(()=>{const e=document.querySelector('#record');return [e.offsetTop,e.offsetHeight]})()")
        for tag, y in [('a_top', r[0]), ('b_mid', r[0] + r[1] * 0.45), ('c_end', r[0] + r[1] - vh * 0.75)]:
            page.evaluate(f'window.__lenis.scrollTo({y}, {{ immediate: true, force: true }})')
            page.wait_for_timeout(1200)
            page.screenshot(path=f'{OUT}/record_{name}_{tag}.png')
        ctx.close(); b.close()
