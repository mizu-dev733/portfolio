# 12/14：GA4 の確認（専用の一時プロファイルのヘッドレス Chromium）。
# dist を 127.0.0.1:5293 で配り、mizunokenta.com をそこへ向けて本番と同じホスト名で開く。
# collect への送信は記録だけして 204 で返す（GA に試しのデータを入れない）。localhost では送らないことも確かめる。
# python -m http.server 5293 -d dist を別に立ててから：python tools/ga_check.py
import json, urllib.parse
from playwright.sync_api import sync_playwright
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
        '--host-resolver-rules=MAP mizunokenta.com 127.0.0.1:5293']
hits, gtag = [], []

def on_route(route, req):
    u = urllib.parse.urlparse(req.url); q = dict(urllib.parse.parse_qsl(u.query))
    lines = [l for l in (req.post_data or '').split('\r\n') if l] or ['']
    for l in lines:
        e = {**q, **dict(urllib.parse.parse_qsl(l))}
        hits.append({'en': e.get('en'), 'dl': e.get('dl'), 'dt': e.get('dt')})
    route.fulfill(status=204, body='')

def run(b, base, label):
    hits.clear(); gtag.clear()
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}); page = ctx.new_page()
    page.route('**/g/collect**', on_route)
    page.on('request', lambda r: 'googletagmanager.com/gtag/js' in r.url and gtag.append(r.url))
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    steps = []
    def mark(name):
        page.wait_for_timeout(6000); steps.append((name, len(hits)))
    page.goto(base, wait_until='load')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    mark('top')
    page.hover('.top-about'); page.wait_for_timeout(800); page.click('.top-about')
    page.wait_for_function("location.pathname === '/about/' && document.documentElement.classList.contains('about-page')", timeout=20000)
    mark('top->about (click)')
    page.go_back(); page.wait_for_function("location.pathname === '/'", timeout=20000); mark('back -> top')
    page.go_forward(); page.wait_for_function("location.pathname === '/about/'", timeout=20000); mark('forward -> about')
    page.wait_for_timeout(2000)
    page.hover('.ab-back'); page.wait_for_timeout(800); page.click('.ab-back')
    page.wait_for_function("location.pathname === '/'", timeout=20000); mark('about->top (click)')
    page.wait_for_timeout(15000); steps.append(('(15 秒後まで)', len(hits)))
    page.goto(base + 'about/', wait_until='load'); mark('about direct load')
    page.hover('.ab-back'); page.wait_for_timeout(800); page.click('.ab-back')
    page.wait_for_function("location.pathname === '/'", timeout=20000); mark('about(direct)->top (click)')
    page.wait_for_timeout(15000); steps.append(('(15 秒後まで)', len(hits)))
    print(f'== {label}  gtag.js requests: {len(gtag)}  pageerrors: {errs}')
    prev = 0
    for name, n in steps:
        print(f'  [{name}]'); [print('    ', h) for h in hits[prev:n]]; prev = n
    ctx.close()

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    run(b, 'http://mizunokenta.com/', 'production host')
    run(b, 'http://127.0.0.1:5293/', 'localhost')
    b.close()
