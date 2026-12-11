# 試作 46：About から戻るときの逆回しの確認（リンク・ブラウザの戻る・About を直接開いて戻る）
# 専用の一時プロファイルのヘッドレス Chromium（bfcache は実際の Chrome と同じく有効）→ shots/proto46/
# python -X utf8 tools/capture46.py [sizes=pc1440,sp390] [papers=a,b] [modes=link,back,direct]
import sys, os, json, time
from playwright.sync_api import sync_playwright

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
PAPERS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['a', 'b']
MODES = sys.argv[3].split(',') if len(sys.argv) > 3 else ['link', 'back', 'direct']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto46')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
log = {}
# 戻りの間、rAF の間隔を数える（ページをまたぐので、戻った側のページで測る）
FPS_INIT = '''addEventListener('pageshow', (e) => { window.__pers = (window.__pers || '') + (e.persisted ? 'P' : 'n'); });
(() => { const f = { n: 0, worst: 0, t0: 0, prev: 0 }; window.__rf = f;
  const tick = (t) => { if (!f.t0) f.t0 = t; else f.worst = Math.max(f.worst, t - f.prev); f.prev = t; f.n++; requestAnimationFrame(tick); };
  requestAnimationFrame(tick); })();'''
ST = '''() => ({ url: location.pathname + location.search, nav: performance.getEntriesByType('navigation')[0].type, pers: window.__pers,
  y: Math.round(scrollY), paper: document.documentElement.classList.contains('paper-b') ? 'b' : 'a', trip: document.documentElement.classList.contains('os-trip'),
  back: window.__backLog ? { fps: window.__backLog.fps, worstMs: Math.round(window.__backLog.worst), ms: Math.round(window.__backLog.ms) } : null })'''


def run(p, name, paper, mode):
    vw, vh, mobile = SIZES[name]
    # NOBF=1：bfcache の効かない古いヘッドレス（トップを開き直して戻る道の確認）
    if os.environ.get('NOBF'):
        b = p.chromium.launch(headless=True, args=ARGS)
    else:
        b = p.chromium.launch(headless=True, channel='chromium', args=ARGS, ignore_default_args=['--disable-back-forward-cache'])
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile,
                        record_video_dir=f'{OUT}/_v', record_video_size={'width': vw, 'height': vh})
    page = ctx.new_page()
    page.add_init_script(FPS_INIT)
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    before = None
    if mode == 'direct':
        page.goto(BASE + 'about/', wait_until='commit')
    else:
        page.goto(BASE + f'?paper={paper}', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(2500)
        page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
          window.__lenis.scrollTo(y, { duration: 1.4 }); }''')
        page.wait_for_timeout(2200)
        before = page.evaluate(ST)
        bb = page.locator('.intro-more').bounding_box()
        if mobile:
            page.tap('.intro-more')
        else:
            page.mouse.move(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2, steps=8)
            page.wait_for_timeout(300)
            page.mouse.click(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2)
        page.wait_for_url('**/about/**', timeout=20000, wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready', timeout=30000)
    page.wait_for_timeout(2200)
    page.evaluate('window.__lenis && window.__lenis.scrollTo(innerHeight * 0.8, { duration: 1.2 })')
    page.wait_for_timeout(1800)
    if mode == 'back':
        page.go_back(wait_until='commit', timeout=20000)
    elif mobile:
        page.tap('.ab-back')
    else:
        page.click('.ab-back')
    page.wait_for_url(lambda u: '/about' not in u, timeout=20000, wait_until='commit')
    page.evaluate('() => { const f = window.__rf; f.n = 0; f.worst = 0; f.t0 = 0; }')
    page.wait_for_timeout(4200)
    rf = page.evaluate('() => { const f = window.__rf; return { fps: Math.round((f.n - 1) * 1000 / (f.prev - f.t0)), worstMs: Math.round(f.worst) }; }')
    after = page.evaluate(ST)
    page.wait_for_timeout(600)
    key = f'{name}_{paper}_{mode}' + ('_nobf' if os.environ.get('NOBF') else '')
    page.screenshot(path=f'{OUT}/{key}_end.png')
    log[key] = {'before': before, 'after': after, 'back_fps': rf, 'errors': errs[:5]}
    vpath = page.video.path()
    ctx.close(); b.close()
    dst = f'{OUT}/{key}.webm'
    if os.path.exists(dst):
        os.remove(dst)
    os.replace(vpath, dst)
    print(key, json.dumps(log[key], ensure_ascii=False))


with sync_playwright() as p:
    for name in SEL:
        for paper in PAPERS:
            for mode in MODES:
                if mode == 'direct' and paper == 'b':
                    continue   # 直接開くときは覚えている紙（ここでは紙A）
                run(p, name, paper, mode)
old = {}
if os.path.exists(f'{OUT}/log.json'):
    old = json.load(open(f'{OUT}/log.json', encoding='utf-8'))
old.update(log)
json.dump(old, open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
