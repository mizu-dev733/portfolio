# 12/14：GA4 あり・なし（gtag.js を止める）で、トップの立ち上がりを実機の時間で比べる（専用の一時プロファイルのヘッドレス Chromium）。
# dist を 127.0.0.1:5293 で配ってから：python tools/ga_perf.py
# reveal＝ページが現れた時刻、room＝部屋（three.js）の用意、LT＝0〜10 秒の長いタスクの合計と 50ms 超の合計（TBT 相当）
import statistics
from playwright.sync_api import sync_playwright
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
        '--host-resolver-rules=MAP mizunokenta.com 127.0.0.1:5293']
INIT = '''window.__lt = []; new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__lt.push([e.startTime, e.duration]))).observe({ type: 'longtask', buffered: true });'''

def once(b, ga, vp, cpu):
    ctx = b.new_context(viewport=vp); page = ctx.new_page(); page.add_init_script(INIT)
    page.route('**/g/collect**', lambda r: r.fulfill(status=204, body=''))
    if not ga: page.route('**googletagmanager.com/**', lambda r: r.abort())
    if cpu > 1: ctx.new_cdp_session(page).send('Emulation.setCPUThrottlingRate', {'rate': cpu})
    page.goto('http://mizunokenta.com/', wait_until='load')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=90000)
    reveal = page.evaluate('performance.now()')
    page.wait_for_timeout(10000)
    r = page.evaluate('''() => { const lt = window.__lt.filter((x) => x[0] < 10000);
      return { lt: lt.reduce((s, x) => s + x[1], 0), tbt: lt.reduce((s, x) => s + Math.max(0, x[1] - 50), 0),
        gtag: !!performance.getEntriesByType('resource').find((e) => e.name.includes('googletagmanager')) }; }''')
    ctx.close()
    return reveal, r['tbt'], r['gtag']

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for label, vp, cpu in [('PC 1440', {'width': 1440, 'height': 900}, 1), ('SP 390 (CPU 4x)', {'width': 390, 'height': 844}, 4)]:
        res = {False: [], True: []}
        for ga in (False, True) * 4:
            res[ga].append(once(b, ga, vp, cpu))
        for ga in (False, True):
            rv = [x[0] for x in res[ga]]; tb = [x[1] for x in res[ga]]
            print(f'{label}  GA {"あり" if ga else "なし"}  gtag={res[ga][0][2]}  reveal 中央値 {statistics.median(rv):.0f}ms {[round(x) for x in rv]}  TBT相当(0-10s) 中央値 {statistics.median(tb):.0f}ms {[round(x) for x in tb]}')
    b.close()
