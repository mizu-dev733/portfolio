# 試作53（部屋をみずさんの机に近づける・転換を短く・About の文言・フッターの About は Say hello の水玉へ）の確認 → shots/proto53/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。
# python -X utf8 tools/capture53.py [parts=times,desk,trip,hello,objs,load,zoom] [sizes=pc1440,sp390]
#  times：4 つの時間帯（?time=）の About 1 画面目（PC 1440・スマホ 390）と読む所
#  desk ：トップ（紙A・紙B）から入った直後の、机のモニターの画面を見ている絵と拡大
#  trip ：トップ → About → トップの動画と時間（新＝:5210 の開発サーバー、旧＝試作52 のビルドを :5212 で vite preview したもの）。
#         押してから About へ移るまで（trip）・About で部屋全体へ引ききるまで・戻る（About で押してからトップで滴に戻りきるまで）、最初のコマの間隔
#  hello：フッターの About → Say hello の水玉に入る（紙A・紙B）の動画とスクショ
#  objs ：部屋の物を押すと、その章までスクロールする（PC・スマホ・キーボード）
#  load ：最初のローディング（Fast 4G、キャッシュなし）
#  zoom ：8K のパノラマ（blender-lab/portfolio-room/room-v5-<t>-8k.png）から本棚・鉢・ラジオ・机の拡大
import sys, os, json, time
from playwright.sync_api import sync_playwright
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['times', 'desk', 'trip', 'hello', 'objs', 'load', 'zoom']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
NEW, OLD = 'http://127.0.0.1:5210/', 'http://127.0.0.1:5212/'
VERS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['old', 'new']
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'shots', 'proto53')
BL = r'C:\Users\mznkn\dev\blender-lab\portfolio-room'
os.makedirs(OUT, exist_ok=True)
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
FAST4G = {'offline': False, 'latency': 60, 'downloadThroughput': 9e6 / 8, 'uploadThroughput': 1.5e6 / 8}
TIMES = ['morning', 'day', 'evening', 'night']
log = {}
FPS_JS = '''(ms) => new Promise((res) => { let n = 0, t0 = performance.now(), worst = 0, prev = t0;
  const f = (t) => { n++; worst = Math.max(worst, t - prev); prev = t; if (t - t0 < ms) requestAnimationFrame(f); else res({ fps: Math.round(n * 1000 / (t - t0)), worstMs: Math.round(worst) }); };
  requestAnimationFrame(f); })'''


def ctx_for(p, name, video=None, dsf=1):
    vw, vh, mobile = SIZES[name]
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile)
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


def times(p, name):
    for t in TIMES:
        b, ctx, page, errs = ctx_for(p, name)
        page.goto(NEW + f'about/?debug&time={t}', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
        page.wait_for_function('window.__room && window.__room.hiLog', timeout=30000)
        page.wait_for_timeout(2600)
        page.screenshot(path=f'{OUT}/time_{t}_{name}_fv.png')
        page.evaluate('window.__lenis ? window.__lenis.scrollTo(innerHeight * 1.05, { immediate: true }) : scrollTo(0, innerHeight * 1.05)')
        page.wait_for_timeout(1800)
        page.screenshot(path=f'{OUT}/time_{t}_{name}_read.png')
        log[f'time_{t}_{name}'] = {'hi': page.evaluate('window.__room.hiLog'), 'errors': errs[:5]}
        ctx.close(); b.close()
    ims = [Image.open(f'{OUT}/time_{t}_{name}_fv.png').convert('RGB') for t in TIMES]
    w, h = ims[0].size
    k = 0.5 if name == 'pc1440' else 0.8
    g = Image.new('RGB', (int(w * k) * 2 + 8, int(h * k) * 2 + 8), 'white')
    for i, im in enumerate(ims):
        g.paste(im.resize((int(w * k), int(h * k))), ((i % 2) * (int(w * k) + 8), (i // 2) * (int(h * k) + 8)))
    g.save(f'{OUT}/times_{name}_grid.jpg', quality=86)


def scroll_to_more(page):
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
      window.__lenis.scrollTo(y, { duration: 1.0 }); }''')
    page.wait_for_timeout(1700)


def press(page, sel, mobile, fx=0.4):
    bb = page.locator(sel).bounding_box()
    if mobile:
        page.tap(sel)
    else:
        page.mouse.move(bb['x'] + bb['width'] * fx, bb['y'] + bb['height'] / 2, steps=6)
        page.wait_for_timeout(300)
        page.mouse.click(bb['x'] + bb['width'] * fx, bb['y'] + bb['height'] / 2)


def desk(p, name):
    vw, vh, mobile = SIZES[name]
    for paper in ('a', 'b'):
        b, ctx, page, errs = ctx_for(p, name, dsf=2)
        page.goto(NEW + f'?paper={paper}&debug&time=day', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(3500)
        scroll_to_more(page)
        press(page, '.intro-more', mobile)
        page.wait_for_url('**/about/**', timeout=20000)
        page.wait_for_function('window.__load && window.__load.room', timeout=20000)
        page.wait_for_timeout(60)
        path = f'{OUT}/desk_{paper}_{name}.png'
        page.screenshot(path=path)
        im = Image.open(path)
        W, H = im.size
        im.crop((int(W * 0.18), int(H * 0.2), int(W * 0.82), int(H * 0.8))).save(f'{OUT}/desk_{paper}_{name}_zoom.png')
        page.wait_for_timeout(3000)
        page.screenshot(path=f'{OUT}/desk_{paper}_{name}_after.png')
        log[f'desk_{paper}_{name}'] = {'tile': page.evaluate('window.__load.deskTile'), 'errors': errs[:5]}
        ctx.close(); b.close()


def trip(p, name, ver, paper):
    vw, vh, mobile = SIZES[name]
    base = NEW if ver == 'new' else OLD
    b, ctx, page, errs = ctx_for(p, name, video=f'{OUT}/_v')
    page.goto(base + f'?paper={paper}&debug&time=day', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(4500)
    scroll_to_more(page)
    t0 = page.evaluate('performance.timeOrigin + performance.now()')
    press(page, '.intro-more', mobile)
    page.wait_for_url('**/about/**', timeout=20000)
    page.wait_for_function('window.__load && window.__load.ready', timeout=20000)
    tl = page.evaluate('() => window.__load.tripLog')
    # About で部屋全体へ引ききるまで（glance が 0 に）・文字が出るまで
    page.wait_for_function('window.__room && window.__room.glance === 0 && !document.documentElement.classList.contains("ab-wait")', timeout=10000)
    t_settle = page.evaluate('performance.timeOrigin + performance.now()') - t0
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/trip_{ver}_{name}_{paper}_about.png')
    # 戻る（左上の Portfolio）
    t1 = page.evaluate('performance.timeOrigin + performance.now()')
    if mobile: page.tap('.ab-back')
    else: page.click('.ab-back')
    page.wait_for_timeout(250)
    leave = page.evaluate('() => window.__leaveLog ? window.__leaveLog.first.slice(0, 12) : null')
    page.wait_for_url(lambda u: '/about' not in u, timeout=20000)
    page.wait_for_function('window.__backLog && window.__backLog.ms', timeout=20000)
    back = page.evaluate('() => ({ fps: window.__backLog.fps, worst: Math.round(window.__backLog.worst), ms: Math.round(window.__backLog.ms), first: (window.__backLog.first || []).slice(0, 12), worstAt: (window.__backLog.first || []).indexOf(Math.max(...(window.__backLog.first || [0]))), n: (window.__backLog.first || []).length })')
    t_back = page.evaluate('performance.timeOrigin + performance.now()') - t1
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/trip_{ver}_{name}_{paper}_back.png')
    log[f'trip_{ver}_{name}_{paper}'] = {'trip_ms': tl and tl.get('trip'), 'trip_fps': tl and tl.get('fps'), 'trip_worst': tl and tl.get('worst'),
                                         'first10': tl and tl.get('first30', [])[:10], 'click_to_about_settled_ms': round(t_settle),
                                         'leave_first': leave, 'back': back, 'back_total_ms': round(t_back), 'errors': errs[:5]}
    keep_video(page, ctx, b, f'{OUT}/trip_{ver}_{name}_{paper}.webm')


def hello(p, name, paper):
    vw, vh, mobile = SIZES[name]
    b, ctx, page, errs = ctx_for(p, name, video=f'{OUT}/_v')
    page.goto(NEW + f'?paper={paper}&debug&time=day', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3500)
    page.evaluate('window.__lenis.scrollTo(document.documentElement.scrollHeight, { duration: 2.5 })')
    page.wait_for_timeout(4200)
    page.screenshot(path=f'{OUT}/hello_{name}_{paper}_0.png')
    t0 = time.time()
    press(page, '.contact-foot .cf-list a[href="/about/"]', mobile, 0.5)
    page.wait_for_timeout(380 if paper == 'b' else 700)
    page.screenshot(path=f'{OUT}/hello_{name}_{paper}_mid.png')
    page.wait_for_url('**/about/**', timeout=20000)
    page.wait_for_function('window.__load && window.__load.ready', timeout=20000)
    tl = page.evaluate('() => window.__load.tripLog')
    page.wait_for_timeout(2500)
    if mobile: page.tap('.ab-back')
    else: page.click('.ab-back')
    page.wait_for_url(lambda u: '/about' not in u, timeout=20000)
    page.wait_for_function('window.__backLog && window.__backLog.ms', timeout=20000)
    page.wait_for_timeout(600)
    page.screenshot(path=f'{OUT}/hello_{name}_{paper}_back.png')
    trip = page.evaluate("() => JSON.parse(sessionStorage.getItem('pf-trip') || 'null')")
    log[f'hello_{name}_{paper}'] = {'trip_ms': tl and tl.get('trip'), 'fps': tl and tl.get('fps'), 'big': trip and trip.get('big'), 'hello': trip and trip.get('hello'),
                                    'r': trip and round(trip.get('r', 0)), 'errors': errs[:5]}
    keep_video(page, ctx, b, f'{OUT}/hello_{name}_{paper}.webm')


def objs(p, name):
    vw, vh, mobile = SIZES[name]
    b, ctx, page, errs = ctx_for(p, name, video=f'{OUT}/_v')
    page.goto(NEW + 'about/?debug&time=day', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
    page.wait_for_timeout(3500)
    page.screenshot(path=f'{OUT}/objs_{name}_0.png')
    res = {}
    for sec in ['career', 'skills', 'strengths', 'growth']:
        page.evaluate('window.__lenis ? window.__lenis.scrollTo(0, { immediate: true }) : scrollTo(0, 0)')
        page.wait_for_timeout(1500)
        sel = f'.ab-obj[data-sec="{sec}"]'
        press(page, sel, mobile, 0.5)
        page.wait_for_timeout(1700)
        page.screenshot(path=f'{OUT}/objs_{name}_{sec}.png')
        res[sec] = page.evaluate(f'''() => {{ const s = document.getElementById('{sec}').getBoundingClientRect(); return {{ top: Math.round(s.top), hash: location.hash, focus: document.activeElement.className }}; }}''')
    page.evaluate('window.__lenis ? window.__lenis.scrollTo(0, { immediate: true }) : scrollTo(0, 0)')
    page.wait_for_timeout(1500)
    # 左上の Portfolio（ページの最初のリンク）から Tab で、最初の物（ラジオ → Career）へ
    page.evaluate("() => { history.replaceState(null, '', location.pathname + location.search); document.querySelector('.ab-back').focus(); }")
    page.keyboard.press('Tab')
    res['keyboard_on'] = page.evaluate('() => document.activeElement.getAttribute("aria-label")')
    page.wait_for_timeout(300)
    page.keyboard.press('Enter')
    page.wait_for_timeout(1700)
    res['keyboard'] = page.evaluate('() => ({ hash: location.hash, focus: document.activeElement.className, y: Math.round(scrollY) })')
    log[f'objs_{name}'] = {'go': res, 'errors': errs[:5]}
    keep_video(page, ctx, b, f'{OUT}/objs_{name}.webm')


def load(p, name):
    b, ctx, page, errs = ctx_for(p, name, video=f'{OUT}/_v')
    cdp = ctx.new_cdp_session(page)
    cdp.send('Network.enable'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': True}); cdp.send('Network.emulateNetworkConditions', FAST4G)
    page.goto(NEW.replace('5210', '5213') + '?paper=a&time=day&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=90000)
    ld = page.evaluate('() => ({ reveal: Math.round(window.__load.reveal), ready: Math.round(window.__load.ready || 0), osWarm: Math.round(window.__load.osWarm || 0) })')
    page.wait_for_timeout(2500)
    log[f'load_fast4g_{name}'] = {**ld, 'errors': errs[:5]}
    keep_video(page, ctx, b, f'{OUT}/load_fast4g_{name}.webm')


def zoom():
    # 8K のパノラマから（u：画の横の割合、v：縦の割合、幅・高さは画素）
    CROPS = {'shelf': (0.305, 0.47, 1500, 900), 'radio': (0.432, 0.555, 500, 340), 'desk': (0.5, 0.555, 1300, 620),
             'monitorR': (0.518, 0.545, 560, 340), 'potL_basket': (0.395, 0.64, 600, 520), 'potR_white': (0.578, 0.6, 600, 600),
             'hang': (0.5, 0.43, 1500, 320), 'alocasia': (0.77, 0.66, 700, 600)}
    for t in TIMES:
        path = os.path.join(BL, f'room-v5-{t}-8k.png')
        if not os.path.exists(path): continue
        im = Image.open(path).convert('RGB')
        for k, (u, v, w, h) in CROPS.items():
            if t not in ('day', 'night') and k not in ('desk',): continue
            x, y = int(u * im.width), int(v * im.height)
            im.crop((x - w // 2, y - h // 2, x + w // 2, y + h // 2)).save(f'{OUT}/zoom_{k}_{t}.jpg', quality=90)


with sync_playwright() as p:
    for name in SEL:
        if 'times' in PARTS: times(p, name)
        if 'desk' in PARTS: desk(p, name)
        if 'trip' in PARTS:
            for ver in (VERS if 'VERS' in globals() else ('old', 'new')):
                for paper in ('a', 'b'):
                    trip(p, name, ver, paper)
        if 'hello' in PARTS:
            for paper in ('a', 'b'): hello(p, name, paper)
        if 'objs' in PARTS: objs(p, name)
        if 'load' in PARTS: load(p, name)
        print(name, json.dumps({k: v for k, v in log.items() if name in k}, ensure_ascii=False))
if 'zoom' in PARTS: zoom()
lp = f'{OUT}/log.json'
prev = json.load(open(lp, encoding='utf-8')) if os.path.exists(lp) else {}
prev.update(log)
json.dump(prev, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
