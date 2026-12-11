# 12/11：ローディングを必ず見せる。出始め・途中・つながる瞬間・トップを連番で残す（専用の一時プロファイルのヘッドレス Chromium）
# 使い方：python tools/loader81.py [URL]   （ふだんは npm run preview の http://127.0.0.1:5211/）
import sys, json, os, time
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5211/"
OUT = 'shots/loader'
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
# 幅・端末・回線（スマホは 4G くらいに絞る：途中が見えるように）
VIEWS = [
    (360, 740, True, 'slow'), (390, 844, True, 'slow'), (430, 932, True, 'slow'), (1440, 900, False, None),
]
SLOW = {'offline': False, 'latency': 150, 'downloadThroughput': 1.6 * 1024 * 1024 / 8, 'uploadThroughput': 750 * 1024 / 8}
TIMES = [0.25, 0.6, 1.0, 1.4, 1.8, 2.4, 3.2]
errs_all = {}
summary = {}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for w, h, mob, net in VIEWS:
        for paper in (['b', 'a'] if w in (390, 1440) else ['b']):
            tag = f'{w}_{paper}'
            ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mob, has_touch=mob, device_scale_factor=2 if mob else 1)
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e, errs=errs: errs.append('pageerror ' + str(e)))
            page.on('console', lambda m, errs=errs: m.type == 'error' and errs.append('error ' + m.text))
            if net:
                cdp = ctx.new_cdp_session(page)
                cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', SLOW)
            t0 = time.time()
            page.goto(URL + f'?paper={paper}', wait_until='commit')
            # 開いてから、見出しが出て 1.2 秒たつまで撮り続ける（名前は開いてからの実時間）
            i = 0
            while True:
                el = time.time() - t0
                try:
                    page.screenshot(path=f'{OUT}/{tag}_{i:02d}_{el:.2f}s.png')
                except Exception as e:
                    errs.append('shot ' + str(e))
                i += 1
                rv = page.evaluate('window.__load && window.__load.reveal ? performance.now() - window.__load.reveal : -1') if page.url.startswith('http') else -1
                if rv > 1200 or el > 12: break
                page.wait_for_timeout(180)
            page.wait_for_function('window.__load && window.__load.reveal', timeout=30000)
            page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/{tag}_top.png')
            ld = page.evaluate('({ t0: Math.round(__load.t0), ready: __load.ready && Math.round(__load.ready), reveal: Math.round(__load.reveal), timedOut: __load.timedOut, cls: document.documentElement.className })')
            # 同じタブで再読み込み：滴は出さず短く
            page.reload(wait_until='commit')
            page.wait_for_timeout(300)
            page.screenshot(path=f'{OUT}/{tag}_reload_0.30s.png')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=30000)
            ld2 = page.evaluate('({ reveal: Math.round(__load.reveal), cls: document.documentElement.className, bead: !!document.getElementById("loader-bead") })')
            page.wait_for_timeout(1500)
            page.screenshot(path=f'{OUT}/{tag}_reload_top.png')
            summary[tag] = {'first': ld, 'reload': ld2}
            errs_all[tag] = errs
            ctx.close()
    b.close()
print(json.dumps(summary, ensure_ascii=False, indent=1))
print('errs', json.dumps(errs_all, ensure_ascii=False))
