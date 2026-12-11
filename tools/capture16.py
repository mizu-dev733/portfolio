# 試作 16（ローディングを実際の読み込みに合わせる）の確認：通常と遅い回線の、PC 1920・スマホ 390 のローディング動画と待ち時間
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto16/
# python -X utf8 tools/capture16.py [base_url]   （本番に近いよう vite build → vite preview の 5211 で見る）
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5211/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto16')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
# 遅い回線：Chrome DevTools の「Fast 3G」相当（下り 1.44 Mbps・遅延 563 ms）
NETS = {
    'normal': None,
    # とても遅い回線：「Slow 3G」相当（下り 400 kbps・遅延 2000 ms）。上限（10 秒）を超えたときの出し方を見る
    'veryslow': {'offline': False, 'latency': 2000, 'downloadThroughput': 400 * 1024 / 8, 'uploadThroughput': 400 * 1024 / 8},
    'slow': {'offline': False, 'latency': 563, 'downloadThroughput': 1.44 * 1024 * 1024 / 8, 'uploadThroughput': 675 * 1024 / 8},
}
LOG = """(() => { const L = window.__load || {}; const nav = performance.timing.navigationStart;
  return { js_start: L.t0 && +(L.t0 / 1000).toFixed(2), ready: L.ready && +(L.ready / 1000).toFixed(2), reveal: L.reveal && +(L.reveal / 1000).toFixed(2),
    timed_out: !!L.timedOut, imgs_at_reveal: L.imgs, fonts_at_reveal: L.fonts,
    wait_class: document.getElementById('works-frame').classList.contains('wait') }; })()"""


def run(p, name, vw, vh, mobile, net, repeat=False):
    b = p.chromium.launch(headless=True, args=ARGS)
    tag = f'{name}_{net}' + ('_repeat' if repeat else '')
    vdir = os.path.join(OUT, '_v_' + tag)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir, record_video_size={'width': min(vw, 1280) if not mobile else vw, 'height': int(vh * min(vw, 1280) / vw) if not mobile else vh})
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    if repeat:
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_timeout(1500)
    cdp = ctx.new_cdp_session(page)
    cdp.send('Network.enable')
    if NETS[net]:
        cdp.send('Network.emulateNetworkConditions', NETS[net])
    page.goto(BASE + ('' if repeat else '?loader'), wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    log = page.evaluate(LOG)
    page.wait_for_timeout(3500)
    page.screenshot(path=f'{OUT}/{tag}_after.png')
    # Works の 1 枚目が描けているか
    top = page.evaluate("document.querySelector('#works').offsetTop")
    page.evaluate(f'window.__lenis.scrollTo({top}, {{ immediate: true }})')
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{tag}_works.png')
    if net == 'veryslow':
        page.wait_for_function("!document.getElementById('works-frame').classList.contains('wait')", timeout=90000)
        log['imgs_arrived'] = round(page.evaluate('performance.now()') / 1000, 2)
        page.wait_for_timeout(1500)
        page.screenshot(path=f'{OUT}/{tag}_works_arrived.png')
    log['errors'] = errs
    ctx.close()
    vids = glob.glob(os.path.join(vdir, '*.webm'))
    if vids:
        shutil.move(vids[0], os.path.join(OUT, f'{tag}.webm'))
    shutil.rmtree(vdir, ignore_errors=True)
    b.close()
    return log


with sync_playwright() as p:
    log = {}
    for net in ('normal', 'slow'):
        log[f'pc1920_{net}'] = run(p, 'pc1920', 1920, 1080, False, net)
        log[f'sp390_{net}'] = run(p, 'sp390', 390, 844, True, net)
    log['pc1920_veryslow'] = run(p, 'pc1920', 1920, 1080, False, 'veryslow')
    log['pc1920_normal_repeat'] = run(p, 'pc1920', 1920, 1080, False, 'normal', repeat=True)
print(json.dumps(log, ensure_ascii=False, indent=1))
