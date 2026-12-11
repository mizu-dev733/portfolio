# 12/11：ローディングを変えたあとの、転換・戻る・進むの確認（smoke54 と同じ流れ。preview）
import sys, json
from playwright.sync_api import sync_playwright
URL = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:5211/"
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
paper = sys.argv[1] if len(sys.argv) > 1 else 'a'
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    page = b.new_context(viewport={'width': 1440, 'height': 900}).new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    page.on('console', lambda m: m.type in ('error', 'warning') and errs.append(m.type + ' ' + m.text))
    page.goto(URL + f'?paper={paper}', wait_until='load')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(1500)
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); window.__lenis.scrollTo(a.getBoundingClientRect().top + scrollY - innerHeight * 0.6, { immediate: true }); }''')
    page.wait_for_timeout(600)
    r = page.locator('.intro-more').bounding_box()
    page.mouse.move(r['x'] + 20, r['y'] + 8); page.wait_for_timeout(500)
    page.mouse.click(r['x'] + 20, r['y'] + 8)
    page.wait_for_function("location.pathname === '/about/' && document.documentElement.classList.contains('about-page')", timeout=15000)
    page.wait_for_timeout(2500)
    st = page.evaluate("({ title: document.title, og: document.querySelector('meta[property=\"og:title\"]').content, cls: document.documentElement.className, y: scrollY, trip: window.__load && window.__load.tripLog, nav: performance.getEntriesByType('navigation').length })")
    print('about', json.dumps(st, ensure_ascii=False))
    page.screenshot(path=f'shots/loader/smoke_{paper}_about.png')
    page.go_back()
    page.wait_for_function("location.pathname === '/' && window.__backLog && window.__backLog.fps && !document.documentElement.classList.contains('os-trip')", timeout=15000)
    page.wait_for_timeout(1200)
    st = page.evaluate("({ title: document.title, cls: document.documentElement.className, y: Math.round(scrollY), back: window.__backLog && { fps: window.__backLog.fps, worst: Math.round(window.__backLog.worst) } })")
    print('top', json.dumps(st, ensure_ascii=False))
    page.screenshot(path=f'shots/loader/smoke_{paper}_top.png')
    page.go_forward()
    page.wait_for_function("location.pathname === '/about/'", timeout=15000)
    page.wait_for_timeout(2500)
    page.screenshot(path=f'shots/loader/smoke_{paper}_fwd.png')
    page.locator('.ab-back').click()
    page.wait_for_function("location.pathname === '/' && window.__backLog && window.__backLog.fps && !document.documentElement.classList.contains('os-trip')", timeout=15000)
    page.wait_for_timeout(800)
    print('hist', page.evaluate('history.length'))
    print('errs', errs[:12])
    b.close()
# About の直開き（トップを通らない）→ トップへ戻る
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for vw, vh, mob in [(390, 844, True), (1440, 900, False)]:
        page = b.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, has_touch=mob).new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
        page.on('console', lambda m: m.type == 'error' and errs.append(m.type + ' ' + m.text))
        page.goto(URL + f'about/?paper={paper}', wait_until='load')
        page.wait_for_timeout(3500)
        page.screenshot(path=f'shots/loader/smoke_{paper}_about_direct_{vw}.png')
        page.locator('.ab-back').click()
        page.wait_for_function("location.pathname === '/'", timeout=15000)
        page.wait_for_timeout(3000)
        st = page.evaluate("({ cls: document.documentElement.className, loader: !!document.getElementById('loader'), seen: sessionStorage.getItem('pf-seen') })")
        print('about_direct', vw, json.dumps(st), 'errs', errs[:6])
        page.screenshot(path=f'shots/loader/smoke_{paper}_about_direct_{vw}_back.png')
    b.close()
