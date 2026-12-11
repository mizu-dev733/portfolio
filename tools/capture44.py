# 試作 44（About ページ＋「水に映っている側」へ入る場面転換）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto44/
# python -X utf8 tools/capture44.py [sizes=pc1440,pc1920,sp390] [parts=about,trip]
#  about：About を直接開いたスクショ（1 画面目・全体）、読み込み時間、スクロール中の fps
#  trip ：紙A・紙B で トップ →（More about me）→ About → Portfolio → トップ の動画と、途中のコマ。場面転換中の fps
import sys, os, json
from playwright.sync_api import sync_playwright

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'pc1920', 'sp390']
PARTS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['about', 'trip']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto44')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
log = {}


def ctx_for(p, vw, vh, mobile, video=None, dsf=2):
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    return b, ctx, page, errs


FPS_JS = '''(ms) => new Promise((res) => { let n = 0, t0 = performance.now(), worst = 0, prev = t0;
  const f = (t) => { n++; worst = Math.max(worst, t - prev); prev = t; if (t - t0 < ms) requestAnimationFrame(f); else res({ fps: Math.round(n * 1000 / (t - t0)), worstMs: Math.round(worst) }); };
  requestAnimationFrame(f); })'''


def about(p, name, vw, vh, mobile):
    b, ctx, page, errs = ctx_for(p, vw, vh, mobile)
    page.goto(BASE + 'about/?debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
    ld = page.evaluate('''() => { const n = performance.getEntriesByType('navigation')[0];
      return { ready: Math.round(window.__load.ready), room: Math.round(window.__load.room), dcl: Math.round(n.domContentLoadedEventEnd), load: Math.round(n.loadEventEnd) }; }''')
    page.wait_for_timeout(1600)
    page.screenshot(path=f'{OUT}/about_{name}_fv.png')
    # 読む所（少し下）
    page.evaluate('window.__lenis ? window.__lenis.scrollTo(innerHeight * 1.05, { immediate: true }) : scrollTo(0, innerHeight * 1.05)')
    page.wait_for_timeout(1800)
    page.screenshot(path=f'{OUT}/about_{name}_intro.png')
    # スクロール中の fps
    page.evaluate('window.__lenis && window.__lenis.scrollTo(document.documentElement.scrollHeight, { duration: 3 })')
    f = page.evaluate(FPS_JS, 2500)
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/about_{name}_end.png')
    # 全体（固定の部屋ごと、1 枚に）：スクロールしながら文字を全部出してから
    page.evaluate('window.__lenis && window.__lenis.scrollTo(0, { immediate: true })')
    page.wait_for_timeout(600)
    page.screenshot(path=f'{OUT}/about_{name}_full.png', full_page=True)
    idle = page.evaluate('''() => new Promise((res) => { const d0 = window.__draws(); setTimeout(() => res(window.__draws() - d0), 2000); })''')
    log[f'about_{name}'] = {'load_ms': ld, 'scroll_fps': f, 'idle_draws_2s': idle, 'errors': errs[:5]}
    ctx.close(); b.close()


def trip(p, name, vw, vh, mobile, paper):
    vdir = f'{OUT}/_v'
    b, ctx, page, errs = ctx_for(p, vw, vh, mobile, video=vdir, dsf=1)
    page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2500)
    # About の導線（3 文の下）が画面の中ほどに来るまで
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
      window.__lenis.scrollTo(y, { duration: 1.6 }); }''')
    page.wait_for_timeout(2600)
    tag = f'{name}_{paper}'
    page.screenshot(path=f'{OUT}/trip_{tag}_0.png')
    bb = page.locator('.intro-more').bounding_box()
    # 押す前に乗せる（先に部屋を用意する所も通す）
    if mobile:
        page.tap('.intro-more')
    else:
        page.mouse.move(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2, steps=8)
        page.wait_for_timeout(300)
        page.mouse.click(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2)
    try:
        f = page.evaluate(FPS_JS, 900)
    except Exception:
        f = None
    for i, t in enumerate((0, 250)):
        page.wait_for_timeout(t)
        try:
            page.screenshot(path=f'{OUT}/trip_{tag}_mid{i}.png')
        except Exception:
            pass
    page.wait_for_url('**/about/**', timeout=20000)
    page.wait_for_function('window.__load && window.__load.ready', timeout=20000)
    t_about = page.evaluate('() => Math.round(window.__load.ready)')
    page.wait_for_timeout(2400)
    page.screenshot(path=f'{OUT}/trip_{tag}_about.png')
    # 少し読み進めて、戻る
    page.evaluate('window.__lenis.scrollTo(innerHeight * 0.9, { duration: 1.2 })')
    page.wait_for_timeout(1800)
    page.click('.ab-back')
    page.wait_for_timeout(250)
    page.wait_for_url(lambda u: '/about' not in u, timeout=20000)
    page.wait_for_timeout(200)
    try:
        page.screenshot(path=f'{OUT}/trip_{tag}_back_mid.png')
    except Exception:
        pass
    fb = None
    try:
        fb = page.evaluate(FPS_JS, 1000)
    except Exception:
        pass
    page.wait_for_timeout(2200)
    page.screenshot(path=f'{OUT}/trip_{tag}_back_end.png')
    st = page.evaluate('() => ({ y: Math.round(scrollY), trip: window.__load && window.__load.trip, bf: performance.getEntriesByType("navigation")[0].type })')
    log[f'trip_{tag}'] = {'trip_fps': f, 'back_fps': fb, 'about_ready_ms': t_about, 'back': st, 'errors': errs[:5]}
    vpath = page.video.path()
    ctx.close(); b.close()
    dst = f'{OUT}/trip_{tag}.webm'
    if os.path.exists(dst):
        os.remove(dst)
    os.replace(vpath, dst)


with sync_playwright() as p:
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        if 'about' in PARTS:
            about(p, name, vw, vh, mobile)
        if 'trip' in PARTS:
            for paper in ('a', 'b'):
                trip(p, name, vw, vh, mobile, paper)
        print(name, json.dumps({k: v for k, v in log.items() if name in k}, ensure_ascii=False))
json.dump(log, open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
