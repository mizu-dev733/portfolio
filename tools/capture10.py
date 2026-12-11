# 試作 10（Contact の Index に外部リンク「Lab ↗」を追加）のスクショ（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto10/
# python -X utf8 tools/capture10.py [base_url]
import sys, os, json
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto10')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']


def run(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1,
                        is_mobile=mobile, has_touch=mobile)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(3000)
    ctop = page.evaluate("document.querySelector('#contact').offsetTop")
    page.evaluate(f'window.__lenis.scrollTo({ctop}, {{ immediate: true }})')
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{OUT}/{name}_contact.png')
    # フッターまで下げた画（Index が見える位置）
    page.evaluate('window.__lenis.scrollTo(document.documentElement.scrollHeight, { immediate: true })')
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{name}_contact_foot.png')
    links = page.evaluate("[...document.querySelectorAll('#contact .cf-3 a')].map(a=>({t:a.textContent.trim(),h:a.getAttribute('href'),tg:a.target,rel:a.rel}))")
    b.close()
    return {'links': links, 'errors': errs}


with sync_playwright() as p:
    log = {'pc1920': run(p, 'pc1920', 1920, 1080, False), 'sp': run(p, 'sp', 390, 844, True)}
print(json.dumps(log, ensure_ascii=False, indent=1))
