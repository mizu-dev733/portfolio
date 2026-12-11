# 試作 16 と 17 の読み込み比較（vite build → 静的サーバー、専用の一時プロファイルのヘッドレス Chromium）
# python -X utf8 tools/loadcmp17.py <p16 の dist> <p17 の dist>
import sys, json, threading, functools, http.server, socketserver, statistics
from playwright.sync_api import sync_playwright
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SLOW = {'offline': False, 'latency': 563, 'downloadThroughput': 1.44 * 1024 * 1024 / 8, 'uploadThroughput': 675 * 1024 / 8}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(d, port):
    h = functools.partial(Quiet, directory=d)
    s = socketserver.ThreadingTCPServer(('127.0.0.1', port), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def measure(p, url, net, mobile, q=''):
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': 390, 'height': 844} if mobile else {'width': 1920, 'height': 1080}, is_mobile=mobile, has_touch=mobile, device_scale_factor=2 if mobile else 1)
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg)
    cdp.send('Network.enable')
    cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
    if net == 'slow':
        cdp.send('Network.emulateNetworkConditions', SLOW)
    pg.goto(url + '?loader' + q, wait_until='commit')
    pg.wait_for_function('window.__load && window.__load.ready && window.__load.reveal', timeout=60000)
    r = pg.evaluate('({ ready: window.__load.ready / 1000, reveal: window.__load.reveal / 1000 })')
    b.close()
    return r


socketserver.TCPServer.allow_reuse_address = True
serve(sys.argv[1], 5291)
serve(sys.argv[2], 5292)
out = {}
with sync_playwright() as p:
    for net in ('normal', 'slow'):
        for mobile in (False, True):
            for name, url, q in (('p16', 'http://127.0.0.1:5291/', ''), ('p17_a', 'http://127.0.0.1:5292/', '&paper=a'), ('p17_b', 'http://127.0.0.1:5292/', '&paper=b')):
                rs = [measure(p, url, net, mobile, q) for _ in range(3)]
                key = f"{'sp390' if mobile else 'pc1920'}_{net}_{name}"
                out[key] = {k: round(statistics.median(r[k] for r in rs), 2) for k in ('ready', 'reveal')}
print(json.dumps(out, indent=1))
