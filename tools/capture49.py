# 試作 49：トップ → More about me（滴に入る）→ About → 戻る（リンク・ブラウザの戻る）の動画と fps
# 専用の一時プロファイルのヘッドレス Chromium（bfcache は実際の Chrome と同じく有効）→ shots/proto49/
# python -X utf8 tools/capture49.py [sizes=pc1440,pc1920,sp390] [papers=a,b] [modes=link,back] [slow=1]
import sys, os, json
from playwright.sync_api import sync_playwright

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'pc1920', 'sp390']
PAPERS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['a', 'b']
MODES = sys.argv[3].split(',') if len(sys.argv) > 3 else ['link', 'back']
SLOW = int(sys.argv[4]) if len(sys.argv) > 4 else 1
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto49')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
log = {}
# rAF の間隔を数える。ページを出るとき（pagehide）に、その数と __load を sessionStorage へ残す（次のページで読む）
FPS_INIT = '''addEventListener('pageshow', (e) => { window.__pers = (window.__pers || '') + (e.persisted ? 'P' : 'n'); });
(() => { const f = { n: 0, worst: 0, t0: 0, prev: 0 }; window.__rf = f;
  const tick = (t) => { if (!f.t0) f.t0 = t; else f.worst = Math.max(f.worst, t - f.prev); f.prev = t; f.n++; requestAnimationFrame(tick); };
  requestAnimationFrame(tick); })();
addEventListener('pagehide', () => { try { const f = window.__rf; sessionStorage.setItem('cap-' + location.pathname, JSON.stringify({
  fps: Math.round((f.n - 1) * 1000 / Math.max(1, f.prev - f.t0)), worstMs: Math.round(f.worst), load: window.__load || null })); } catch (e) {} });'''
RESET = '() => { const f = window.__rf; f.n = 0; f.worst = 0; f.t0 = 0; }'
ST = '''() => ({ url: location.pathname + location.search, nav: performance.getEntriesByType('navigation')[0].type, pers: window.__pers,
  y: Math.round(scrollY), paper: document.documentElement.classList.contains('paper-b') ? 'b' : 'a', trip: document.documentElement.classList.contains('os-trip'),
  back: window.__backLog ? { fps: window.__backLog.fps, worstMs: Math.round(window.__backLog.worst), ms: Math.round(window.__backLog.ms) } : null })'''


def run(p, name, paper, mode):
    vw, vh, mobile = SIZES[name]
    # NOBF=1：bfcache の効かないヘッドレス（トップを開き直して戻る道）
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
    page.on('console', lambda m: m.type in ('warning', 'error') and 'WebSocket' not in m.text and errs.append(m.text))
    page.on('response', lambda r: r.status >= 400 and errs.append(f'{r.status} {r.url}'))
    q = f'?paper={paper}' + (f'&slow={SLOW}' if SLOW > 1 else '')
    page.goto(BASE + q, wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2500)
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
      window.__lenis.scrollTo(y, { duration: 1.4 }); }''')
    page.wait_for_timeout(2200)
    bb = page.locator('.intro-more').bounding_box()
    if mobile:
        page.tap('.intro-more')
    else:
        page.mouse.move(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2, steps=8)
        page.wait_for_timeout(400)
        page.evaluate(RESET)
        page.mouse.click(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2)
    if mobile:
        page.evaluate(RESET)
    page.wait_for_url('**/about/**', timeout=30000, wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready', timeout=30000)
    fwd = page.evaluate("() => JSON.parse(sessionStorage.getItem('cap-/') || 'null')")
    page.wait_for_timeout(2500 * SLOW)
    page.screenshot(path=f'{OUT}/{name}_{paper}_{mode}_about.png')
    page.evaluate('window.__lenis && window.__lenis.scrollTo(innerHeight * 0.5, { duration: 1.2 })')
    page.wait_for_timeout(1800)
    if mode == 'back':
        page.go_back(wait_until='commit', timeout=20000)
    elif mobile:
        page.tap('.ab-back')
    else:
        page.click('.ab-back')
    page.wait_for_url(lambda u: '/about' not in u, timeout=20000, wait_until='commit')
    page.evaluate(RESET)
    page.wait_for_timeout(int(3800 * SLOW))
    rf = page.evaluate('() => { const f = window.__rf; return { fps: Math.round((f.n - 1) * 1000 / (f.prev - f.t0)), worstMs: Math.round(f.worst) }; }')
    after = page.evaluate(ST)
    page.wait_for_timeout(600)
    key = f'{name}_{paper}_{mode}' + (f'_slow{SLOW}' if SLOW > 1 else '') + ('_nobf' if os.environ.get('NOBF') else '')
    page.screenshot(path=f'{OUT}/{key}_end.png')
    ld = (fwd or {}).get('load') or {}
    tf = ld.get('tripFrames') or {}
    log[key] = {'trip_fps': tf.get('fps'), 'trip_worstMs': tf.get('worst') and round(tf['worst']), 'click_to_about_ms': ld.get('trip') and round(ld['trip']),
                'three_load_ms': ld.get('tripLoad') and round(ld['tripLoad']), 'back_fps': rf, 'after': after, 'errors': errs[:5]}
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
                run(p, name, paper, mode)
old = {}
if os.path.exists(f'{OUT}/log.json'):
    old = json.load(open(f'{OUT}/log.json', encoding='utf-8'))
old.update(log)
json.dump(old, open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
