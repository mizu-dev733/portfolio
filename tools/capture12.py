# 試作 12（ファーストビューを proto 10 の文字＋藍のにじみに戻す・Client work の (90+) と …and more は残す）のスクショ（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto12/
# python -X utf8 tools/capture12.py [base_url]
import sys, os, json
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto12')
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
    page.wait_for_timeout(6500)
    page.screenshot(path=f'{OUT}/{name}_fv.png')
    info = page.evaluate("""() => ({ heroInk: !!document.querySelector('.hero-ink'), pf: !!document.querySelector('.pf'),
      count: document.querySelector('.record-count')?.textContent, more: document.querySelector('.record-more')?.textContent })""")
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
