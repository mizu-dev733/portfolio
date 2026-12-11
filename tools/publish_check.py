# 公開前後の確認（専用の一時プロファイルのヘッドレス Chromium）→ shots/publish/
# python tools/publish_check.py <URL> <接頭辞>   例：python tools/publish_check.py https://mizunokenta.com/ domain
import sys, json
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5211/"
TAG = sys.argv[2] if len(sys.argv) > 2 else 'preview'
OUT = 'shots/publish/'
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
res = {}
def watch(page, errs):
    page.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    page.on('console', lambda m: m.type in ('error', 'warning') and errs.append(m.type + ' ' + m.text))
def weight(page):
    return page.evaluate('''() => { const es = [...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')];
      const t = es.reduce((s, e) => s + (e.transferSize || 0), 0), d = es.reduce((s, e) => s + (e.decodedBodySize || 0), 0);
      return { requests: es.length, transferKB: Math.round(t / 1024), decodedKB: Math.round(d / 1024),
        big: es.filter((e) => e.decodedBodySize > 60000).map((e) => [e.name.replace(location.origin, ''), Math.round(e.transferSize / 1024), Math.round(e.decodedBodySize / 1024)]) }; }''')
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    # 1. トップ（PC・紙B）→ About へ転換 → 戻る → 進む → About の戻り
    errs = []; ctx = b.new_context(viewport={'width': 1440, 'height': 900}); page = ctx.new_page(); watch(page, errs)
    page.goto(URL, wait_until='load')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3000)
    res['first_view_pc'] = weight(page)
    page.screenshot(path=OUT + f'{TAG}_top_pc.png')
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); window.__lenis ? window.__lenis.scrollTo(a.getBoundingClientRect().top + scrollY - innerHeight * 0.6, { immediate: true }) : scrollTo(0, a.getBoundingClientRect().top + scrollY - innerHeight * 0.6); }''')
    page.wait_for_timeout(800)
    r = page.locator('.intro-more').bounding_box()
    page.mouse.move(r['x'] + 20, r['y'] + 8); page.wait_for_timeout(600); page.mouse.click(r['x'] + 20, r['y'] + 8)
    page.wait_for_function("location.pathname === '/about/' && document.documentElement.classList.contains('about-page')", timeout=20000)
    page.wait_for_timeout(3000)
    res['trip'] = page.evaluate("({ path: location.pathname, title: document.title, ogurl: document.querySelector('meta[property=\"og:url\"]').content, nav: performance.getEntriesByType('navigation').length })")
    page.screenshot(path=OUT + f'{TAG}_about_trip.png')
    page.go_back()
    page.wait_for_function("location.pathname === '/' && !document.documentElement.classList.contains('os-trip')", timeout=20000)
    page.wait_for_timeout(1500); page.screenshot(path=OUT + f'{TAG}_back_top.png')
    page.go_forward()
    page.wait_for_function("location.pathname === '/about/'", timeout=20000)
    page.wait_for_timeout(3000)
    page.locator('.ab-back').first.click()
    page.wait_for_function("location.pathname === '/' && !document.documentElement.classList.contains('os-trip')", timeout=20000)
    page.wait_for_timeout(1500); page.screenshot(path=OUT + f'{TAG}_abback_top.png')
    res['errs_trip'] = errs[:12]; ctx.close()
    # 2. 紙A
    errs = []; ctx = b.new_context(viewport={'width': 1440, 'height': 900}); page = ctx.new_page(); watch(page, errs)
    page.goto(URL + '?paper=a', wait_until='load'); page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3000); page.screenshot(path=OUT + f'{TAG}_top_paperA.png')
    page.mouse.wheel(0, 2500); page.wait_for_timeout(2000); page.screenshot(path=OUT + f'{TAG}_paperA_scroll.png')
    res['errs_paperA'] = errs[:12]; ctx.close()
    # 3. About を直接開く（PC）
    errs = []; ctx = b.new_context(viewport={'width': 1440, 'height': 900}); page = ctx.new_page(); watch(page, errs)
    page.goto(URL + 'about/', wait_until='load'); page.wait_for_timeout(4000)
    res['about_direct_pc'] = weight(page); page.screenshot(path=OUT + f'{TAG}_about_direct_pc.png')
    res['errs_about'] = errs[:12]; ctx.close()
    # 4. スマホ幅
    errs = []; ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True); page = ctx.new_page(); watch(page, errs)
    page.goto(URL, wait_until='load'); page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3000); res['first_view_sp'] = weight(page); page.screenshot(path=OUT + f'{TAG}_top_sp.png')
    res['sp_overflow'] = page.evaluate('document.documentElement.scrollWidth - innerWidth')
    page.goto(URL + 'about/', wait_until='load'); page.wait_for_timeout(4000); page.screenshot(path=OUT + f'{TAG}_about_sp.png')
    res['errs_sp'] = errs[:12]; ctx.close()
    # 5. 404・og.jpg・favicon
    ctx = b.new_context(viewport={'width': 1200, 'height': 700}); page = ctx.new_page()
    r = page.goto(URL + 'no-such-page', wait_until='load'); res['404'] = r.status
    page.screenshot(path=OUT + f'{TAG}_404.png')
    for f in ('og.jpg', 'favicon.svg'):
        r = page.request.get(URL + f); res[f] = [r.status, r.headers.get('content-type'), len(r.body())]
    ctx.close(); b.close()
sys.stdout.reconfigure(encoding="utf-8"); print(json.dumps(res, ensure_ascii=False, indent=1))
