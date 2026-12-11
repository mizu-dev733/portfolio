# 試作52（最初のローディングで About への転換の準備を済ませる）の確認・計測 → shots/proto52/
# ビルドした 2 つ（試作51＝dist/base を :5212、試作52＝dist/new を :5213 で vite preview）を、専用の一時プロファイルのヘッドレス Chromium で比べる。
# python -X utf8 tools/capture52.py [sizes=pc1440,sp390] [nets=normal,fast4g] [vers=base,new] [video=1]
#  1 回目（キャッシュなし）と 2 回目（同じブラウザで開き直し）それぞれ：
#   ローディング：開いてからページが出るまで（reveal）・準備がそろうまで（ready）
#   転換：More about me を押して滴に寄り始めるまで（tripLoad）、転換中の fps と最初の 30 コマの間隔、About の最初の絵が描けるまで、About の高解像度
#  動画：初回ローディング（等速、Fast 4G）、トップ→About の転換（PC 1440・スマホ 390）
import sys, os, json, time
from playwright.sync_api import sync_playwright

SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
NETS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['normal', 'fast4g']
VERS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['base', 'new']
VIDEO = (sys.argv[4] == '1') if len(sys.argv) > 4 else True
PORT = {'base': 5212, 'new': 5213}
# Chrome DevTools の「Fast 4G」に近い値（下り 9Mbps・上り 1.5Mbps・往復 60ms。CPU は絞らない）
NET = {'normal': None, 'fast4g': {'offline': False, 'latency': 60, 'downloadThroughput': 9e6 / 8, 'uploadThroughput': 1.5e6 / 8}}
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shots', 'proto52')
os.makedirs(OUT, exist_ok=True)
log = {}


def run(p, ver, name, net, video):
    vw, vh, mobile = SIZES[name]
    base = f'http://127.0.0.1:{PORT[ver]}/'
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=f'{OUT}/_v', record_video_size={'width': vw, 'height': vh})
    ctx = b.new_context(**kw)
    res = {}
    for visit in (1, 2):
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        cdp = ctx.new_cdp_session(page)
        if NET[net]:
            cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', NET[net])
        page.goto(base + '?paper=a&time=day&debug', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=90000)
        ld = page.evaluate('() => ({ reveal: Math.round(window.__load.reveal), ready: Math.round(window.__load.ready || 0), osWarm: Math.round(window.__load.osWarm || 0), timedOut: !!window.__load.timedOut })')
        page.wait_for_timeout(4500 if visit == 1 else 2500)
        page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
          window.__lenis.scrollTo(y, { duration: 1.0 }); }''')
        page.wait_for_timeout(1600)
        bb = page.locator('.intro-more').bounding_box()
        t0 = time.time()
        if mobile:
            page.tap('.intro-more')
        else:
            page.mouse.move(bb['x'] + 20, bb['y'] + bb['height'] / 2, steps=4)
            page.wait_for_timeout(250)   # 押す前に乗せるのは一瞬だけ（先読みの効きを見ないように）
            page.mouse.click(bb['x'] + 20, bb['y'] + bb['height'] / 2)
        page.wait_for_url('**/about/**', timeout=30000)
        trip = None
        page.wait_for_function('window.__load && window.__load.room', timeout=30000)
        ab = page.evaluate('() => ({ room: Math.round(window.__load.room), hi: window.__load.hi || null, hiAt3s: null })')
        trip = page.evaluate('() => window.__load.tripLog')
        page.wait_for_timeout(3000)
        page.screenshot(path=f'{OUT}/{ver}_{name}_{net}_v{visit}_about.png')
        ab['hiAt3s'] = page.evaluate('() => window.__room && window.__room.hiLog')
        res[f'visit{visit}'] = {'load': ld, 'trip': trip, 'about': ab, 'errors': errs[:4]}
        if video and visit == 1:
            vp = page.video.path()
        page.close()
    ctx.close(); b.close()
    if video:
        dst = f'{OUT}/{ver}_{name}_{net}_first.webm'
        if os.path.exists(dst): os.remove(dst)
        os.replace(vp, dst)
    return res


with sync_playwright() as p:
    for name in SEL:
        for net in NETS:
            for ver in VERS:
                k = f'{ver}_{name}_{net}'
                log[k] = run(p, ver, name, net, VIDEO and ver == 'new')
                print(k, json.dumps(log[k], ensure_ascii=False))
lp = f'{OUT}/log.json'
prev = json.load(open(lp, encoding='utf-8')) if os.path.exists(lp) else {}
prev.update(log)
json.dump(prev, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
