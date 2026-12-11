# 試作54（swup でトップ ⇄ About をページの読み込みなしでつなぐ）の確認 → shots/proto54/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。
# python -X utf8 tools/capture54.py [parts=nav,direct,reload,newtab,still,nojs,loop] [sizes=pc1440,sp390] [papers=a,b] [base=http://127.0.0.1:5210/]
#  nav   ：トップ → About（リンク）→ 戻る → 進む → Portfolio（リンク）の動画と、各段の URL・title・OGP・スクロール・転換の fps
#  direct：About を直接開く → Portfolio → 再読み込み → 戻る → 進む の動画
#  reload：トップ → About → 再読み込み → 戻る（ページを開き直したトップで部屋から戻る）の動画
#  newtab：Ctrl＋クリックで別タブ（About が単独で開いて部屋が出るか、元のタブはトップのまま）
#  still ：視差効果を減らす（reduced-motion）でふつうのリンクとして移るか
#  nojs  ：JS なしでふつうのリンクとして移るか
#  loop  ：行き来 10 回（転換・戻りの fps、About・トップのスクロールの fps、GC 後の JS ヒープ・DOM ノード・イベント数）
import sys, os, json
from playwright.sync_api import sync_playwright

PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['nav', 'direct', 'reload', 'newtab', 'still', 'nojs', 'loop']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
PAPERS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['a', 'b']
URL = sys.argv[4] if len(sys.argv) > 4 else 'http://127.0.0.1:5210/'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'shots', 'proto54')
os.makedirs(OUT, exist_ok=True)
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--enable-precise-memory-info', '--js-flags=--expose-gc']
LOGP = os.path.join(OUT, 'log.json')
log = json.load(open(LOGP, encoding='utf-8')) if os.path.exists(LOGP) else {}
FPS_JS = '''(ms) => new Promise((res) => { let n = 0, t0 = performance.now(), worst = 0, prev = t0;
  const f = (t) => { n++; worst = Math.max(worst, t - prev); prev = t; if (t - t0 < ms) requestAnimationFrame(f); else res({ fps: Math.round(n * 1000 / (t - t0)), worstMs: Math.round(worst) }); };
  requestAnimationFrame(f); })'''
STATE_JS = '''() => ({ path: location.pathname + location.hash, title: document.title,
  og: (document.querySelector('meta[property="og:title"]') || {}).content || null,
  desc: (document.querySelector('meta[name="description"]') || {}).content || null,
  y: Math.round(scrollY), docs: performance.getEntriesByType('navigation').map((e) => e.type).join(),
  room: !!document.querySelector('.os-cv'), html: document.documentElement.className })'''


def ctx_for(p, name, video=None, **extra):
    vw, vh, mobile = SIZES[name]
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, is_mobile=mobile, has_touch=mobile, **extra)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    return b, ctx, page, errs


def keep_video(page, ctx, b, dst):
    vp = page.video.path()
    ctx.close(); b.close()
    if os.path.exists(dst): os.remove(dst)
    os.replace(vp, dst)


def top_ready(page):
    page.wait_for_function('window.__load && window.__load.reveal && !document.documentElement.classList.contains("loading")', timeout=60000)
    page.wait_for_timeout(1500)


def to_more(page):
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
      window.__lenis ? window.__lenis.scrollTo(y, { immediate: true }) : scrollTo(0, y); }''')
    page.wait_for_timeout(700)


def click(page, sel, mobile):
    r = page.locator(sel).first.bounding_box()
    x, y = r['x'] + min(24, r['width'] / 2), r['y'] + r['height'] / 2
    if mobile:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y, steps=6); page.wait_for_timeout(350); page.mouse.click(x, y)


def about_ready(page):
    page.wait_for_function("location.pathname === '/about/' && document.documentElement.classList.contains('about-page') && window.__load && window.__load.ready && !document.documentElement.classList.contains('ab-wait')", timeout=30000)
    page.wait_for_timeout(1400)


def back_ready(page):
    # 逆回しが終わって（__backLog.fps）、部屋が外れた
    page.wait_for_function("location.pathname === '/' && window.__backLog && window.__backLog.fps && !document.documentElement.classList.contains('os-trip')", timeout=30000)
    page.wait_for_timeout(900)


def arm_back(page):
    page.evaluate('window.__backLog = null')


def st(page):
    return page.evaluate(STATE_JS)


def nav(p, name, paper):
    mobile = SIZES[name][2]
    b, ctx, page, errs = ctx_for(p, name, video=OUT)
    steps = []
    page.goto(URL + f'?paper={paper}', wait_until='commit')
    top_ready(page); to_more(page)
    y0 = page.evaluate('Math.round(scrollY)')
    steps.append(('top', st(page)))
    click(page, '.intro-more', mobile); about_ready(page)
    s = st(page); s['trip'] = page.evaluate('window.__load.tripLog'); steps.append(('link→about', s))
    page.evaluate('window.__lenis.scrollTo(innerHeight * 0.9, { duration: 1 })'); page.wait_for_timeout(1500)
    ya = page.evaluate('Math.round(scrollY)')
    arm_back(page); page.go_back(); back_ready(page)
    s = st(page); s['back'] = page.evaluate('({ fps: __backLog.fps, worst: Math.round(__backLog.worst) })'); s['y0'] = y0; steps.append(('戻る→top', s))
    page.go_forward(); about_ready(page)
    s = st(page); s['ya'] = ya; steps.append(('進む→about', s))
    arm_back(page); page.evaluate('window.__lenis.scrollTo(0, { immediate: true })'); page.wait_for_timeout(500)
    click(page, '.ab-back', mobile); back_ready(page)
    steps.append(('Portfolio→top', st(page)))
    page.wait_for_timeout(600)
    log[f'nav_{name}_{paper}'] = {'steps': steps, 'errors': errs[:8]}
    keep_video(page, ctx, b, f'{OUT}/nav_{name}_{paper}.webm')


def direct(p, name, paper):
    mobile = SIZES[name][2]
    b, ctx, page, errs = ctx_for(p, name, video=OUT)
    steps = []
    page.goto(URL + f'?paper={paper}', wait_until='commit'); top_ready(page)   # 紙を覚えさせる
    page.goto(URL + 'about/', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready && !document.documentElement.classList.contains("ab-wait")', timeout=60000)
    page.wait_for_timeout(1500)
    steps.append(('直接 /about/', st(page)))
    arm_back(page); click(page, '.ab-back', mobile); back_ready(page)
    steps.append(('Portfolio→top', st(page)))
    page.reload(wait_until='commit'); top_ready(page)
    steps.append(('再読み込み', st(page)))
    page.go_back(wait_until='commit')
    page.wait_for_function('location.pathname === "/about/" && window.__load && window.__load.ready && !document.documentElement.classList.contains("ab-wait")', timeout=60000)
    page.wait_for_timeout(1500)
    steps.append(('戻る→about', st(page)))
    page.go_forward(wait_until='commit'); page.wait_for_timeout(500)
    page.wait_for_function("location.pathname === '/' && !document.documentElement.classList.contains('os-trip') && !document.documentElement.classList.contains('loading')", timeout=60000)
    page.wait_for_timeout(1500)
    steps.append(('進む→top', st(page)))
    log[f'direct_{name}_{paper}'] = {'steps': steps, 'errors': errs[:8]}
    keep_video(page, ctx, b, f'{OUT}/direct_{name}_{paper}.webm')


def reload_(p, name, paper):
    mobile = SIZES[name][2]
    b, ctx, page, errs = ctx_for(p, name, video=OUT)
    steps = []
    page.goto(URL + f'?paper={paper}', wait_until='commit'); top_ready(page); to_more(page)
    y0 = page.evaluate('Math.round(scrollY)')
    click(page, '.intro-more', mobile); about_ready(page)
    page.reload(wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready && !document.documentElement.classList.contains("ab-wait")', timeout=60000)
    page.wait_for_timeout(1500)
    steps.append(('About を再読み込み', st(page)))
    page.go_back(wait_until='commit')
    page.wait_for_function("location.pathname === '/' && window.__backLog && window.__backLog.fps && !document.documentElement.classList.contains('os-trip')", timeout=60000)
    page.wait_for_timeout(1000)
    s = st(page); s['y0'] = y0; steps.append(('戻る→top（開き直し）', s))
    log[f'reload_{name}_{paper}'] = {'steps': steps, 'errors': errs[:8]}
    keep_video(page, ctx, b, f'{OUT}/reload_{name}_{paper}.webm')


def newtab(p, name):
    b, ctx, page, errs = ctx_for(p, name)
    page.goto(URL, wait_until='commit'); top_ready(page); to_more(page)
    r = page.locator('.intro-more').bounding_box()
    with ctx.expect_page() as np:
        page.keyboard.down('Control'); page.mouse.click(r['x'] + 20, r['y'] + 8); page.keyboard.up('Control')
    n = np.value
    n.wait_for_function('window.__load && window.__load.ready', timeout=60000)
    n.wait_for_timeout(2000)
    n.screenshot(path=f'{OUT}/newtab_{name}.png')
    log[f'newtab_{name}'] = {'new': n.evaluate(STATE_JS), 'roomDrawn': n.evaluate('window.__draws ? window.__draws() : 0'), 'orig': page.evaluate(STATE_JS), 'errors': errs[:8]}
    ctx.close(); b.close()


def still(p, name):
    b, ctx, page, errs = ctx_for(p, name, reduced_motion='reduce')
    page.goto(URL, wait_until='load'); page.wait_for_timeout(1500)
    to_more(page)
    with page.expect_navigation():
        page.locator('.intro-more').click()
    page.wait_for_timeout(1500)
    a = page.evaluate(STATE_JS)
    page.screenshot(path=f'{OUT}/still_about_{name}.png')
    with page.expect_navigation():
        page.locator('.ab-back').click()
    page.wait_for_timeout(800)
    log[f'still_{name}'] = {'about': a, 'top': page.evaluate(STATE_JS), 'swup': page.evaluate('!!window.__swup'), 'errors': errs[:8]}
    ctx.close(); b.close()


def nojs(p, name):
    b, ctx, page, errs = ctx_for(p, name, java_script_enabled=False)
    page.goto(URL, wait_until='load')
    with page.expect_navigation():
        page.locator('.intro-more').click()
    page.screenshot(path=f'{OUT}/nojs_about_{name}.png')
    a = page.url
    with page.expect_navigation():
        page.locator('.ab-back').click()
    log[f'nojs_{name}'] = {'about': a, 'top': page.url}
    ctx.close(); b.close()


def loop(p, name, paper, n=10):
    mobile = SIZES[name][2]
    b, ctx, page, errs = ctx_for(p, name)
    cdp = ctx.new_cdp_session(page)
    def mem():
        cdp.send('HeapProfiler.collectGarbage'); page.wait_for_timeout(300); cdp.send('HeapProfiler.collectGarbage')
        c = cdp.send('Memory.getDOMCounters')
        h = page.evaluate('performance.memory.usedJSHeapSize')
        return {'heapMB': round(h / 1048576, 2), 'nodes': c['nodes'], 'listeners': c['jsEventListeners'], 'docs': c['documents']}
    page.goto(URL + f'?paper={paper}', wait_until='commit'); top_ready(page); to_more(page)
    rows = [{'i': 0, **mem()}]
    for i in range(1, n + 1):
        click(page, '.intro-more', mobile); about_ready(page)
        trip = page.evaluate('window.__load.tripLog')
        page.evaluate('window.__lenis.scrollTo(innerHeight * 1.2, { duration: 1.2 })')
        ab = page.evaluate(FPS_JS, 1100)
        page.evaluate('window.__lenis.scrollTo(0, { immediate: true })'); page.wait_for_timeout(400)
        arm_back(page)
        if i % 2: page.go_back()
        else: click(page, '.ab-back', mobile)
        back_ready(page)
        bk = page.evaluate('({ fps: __backLog.fps, worst: Math.round(__backLog.worst) })')
        y = page.evaluate('scrollY')
        page.evaluate(f'window.__lenis.scrollTo({y} + innerHeight * 0.8, {{ duration: 1.0 }})')
        tp = page.evaluate(FPS_JS, 1000)
        page.evaluate(f'window.__lenis.scrollTo({y}, {{ immediate: true }})'); page.wait_for_timeout(500)
        rows.append({'i': i, 'tripFps': trip and trip['fps'], 'tripWorst': trip and trip['worst'], 'aboutScroll': ab, 'backFps': bk['fps'], 'backWorst': bk['worst'], 'topScroll': tp, 'hist': page.evaluate('history.length'), **mem()})
        print(name, paper, rows[-1], flush=True)
    log[f'loop_{name}_{paper}'] = {'rows': rows, 'errors': errs[:8]}
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        for paper in PAPERS:
            for part, fn in (('nav', nav), ('direct', direct), ('reload', reload_), ('loop', loop)):
                if part in PARTS:
                    try:
                        fn(p, name, paper)
                    except Exception as e:
                        log[f'{part}_{name}_{paper}'] = {'fail': str(e)[:400]}
                    print(part, name, paper, 'done', flush=True)
                    json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        for part, fn in (('newtab', newtab), ('still', still), ('nojs', nojs)):
            if part in PARTS:
                try:
                    fn(p, name)
                except Exception as e:
                    log[f'{part}_{name}'] = {'fail': str(e)[:400]}
                print(part, name, 'done', flush=True)
                json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
