# 試作 14（Client work の表から Period の列を外す・注記を「社名は伏せています。」だけに）のスクショ（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto14/
# python -X utf8 tools/capture14.py [base_url]
import sys, os, json
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto14')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']


def run(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(5000)
    info = page.evaluate("""() => ({ cols: [...document.querySelectorAll('.record-table thead th')].map(e => e.textContent),
      cells: document.querySelectorAll('.record-table tbody tr:first-child > *').length,
      foot: document.querySelector('.record-foot')?.textContent,
      tableW: document.querySelector('.record-table').getBoundingClientRect().width,
      tableR: document.querySelector('.record-table').getBoundingClientRect().right })""")
    top = page.evaluate("document.querySelector('#record').offsetTop")
    page.evaluate(f'window.__lenis.scrollTo({top}, {{ immediate: true }})')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{name}_record_head.png')
    y = page.evaluate("(() => { const e = document.querySelector('.record-more'); return e.getBoundingClientRect().top + scrollY - innerHeight * 0.6; })()")
    page.evaluate(f'window.__lenis.scrollTo({y}, {{ immediate: true }})')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{name}_record_more.png')
    b.close()
    return {'info': info, 'errors': errs}


with sync_playwright() as p:
    log = {'pc1920': run(p, 'pc1920', 1920, 1080, False), 'sp390': run(p, 'sp390', 390, 844, True)}
print(json.dumps(log, ensure_ascii=False, indent=1))
