# 試作56（About の一文「意図を汲み、心に届く形に。」と、一文の下の線が描かれる入り）の確認 → shots/proto56/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture56.py [parts=hero,steps,video,perf] [sizes=pc1440,pc1920,sp390] [papers=a,b] [tag=after]
#  hero ：一文が出きった 1 画面目（紙A・紙B）
#  steps：入りの途中のコマ（文字が出はじめてから 0.3〜2.1 秒。1/3 の速さで撮る）
#  video：About に入る所の動画（等速と 1/3）
#  perf ：トップ → About → 戻る を 3 回のコマの間隔（試作55 と同じ数え方。トレースなし）
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import types
# capture55.py の道具（読み込むと撮り始めるので、道具の所だけ）
c5 = types.ModuleType('c5')
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.index('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright

PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['hero', 'video', 'perf']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'pc1920', 'sp390']
PAPERS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['a', 'b']
TAG = sys.argv[4] if len(sys.argv) > 4 else 'after'
URL = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shots', 'proto56')
os.makedirs(OUT, exist_ok=True)
LOGP = os.path.join(OUT, f'log_{TAG}.json')
log = json.load(open(LOGP, encoding='utf-8')) if os.path.exists(LOGP) else {}
# About の入りが始まった時刻（html.ab-wait が外れた所）。そこから 1.7 秒を「入り」として数える（文字が現れ、線が描かれる間）
os.environ['EXPJS'] = '''(function start() { if (!document.documentElement) return setTimeout(start, 0); new MutationObserver(() => { const c = document.documentElement.classList;
  if (c.contains('about-page') && !c.contains('ab-wait') && !c.contains('ab-leave') && !window.__lineT) { const t = performance.now(); window.__lineT = [t, t + 1700]; }
  if (!c.contains('about-page')) window.__lineT = null; }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] }); })();'''


def go_about(page, name, paper, slow=0):
    mobile = c5.SIZES[name][2]
    if slow > 1:   # gsap は ?slow で、CSS の動き（一文の下の線）は CDP で同じ速さに
        cdp = page.context.new_cdp_session(page); cdp.send('Animation.enable'); cdp.send('Animation.setPlaybackRate', {'playbackRate': 1 / slow})
    page.goto(URL + f'?paper={paper}' + (f'&slow={slow}' if slow else ''), wait_until='commit'); c5.top_ready(page); c5.to_more(page)
    c5.click(page, '.intro-more', mobile)


def hero(p, name, paper):
    b, ctx, page, errs = c5.ctx_for(p, name)
    go_about(page, name, paper); c5.about_ready(page)
    page.wait_for_timeout(800)
    page.screenshot(path=f'{OUT}/hero_{name}_{paper}.png')
    log[f'hero_{name}_{paper}'] = {'errors': errs[:8]}
    ctx.close(); b.close()


def steps(p, name):
    b, ctx, page, errs = c5.ctx_for(p, name)
    go_about(page, name, 'a', slow=3)
    page.wait_for_function("location.pathname === '/about/' && window.__lineT", timeout=60000)
    t0 = page.evaluate('__lineT[0]')
    got = []
    for want in (0.3, 0.6, 0.9, 1.2, 1.5, 2.1):
        page.wait_for_function(f'performance.now() - {t0} >= {want * 3000}', timeout=60000)
        page.screenshot(path=f'{OUT}/step_{name}_{int(want * 100):03d}.png')
        got.append(want)
    log[f'steps_{name}'] = {'at': got, 'errors': errs[:8]}
    ctx.close(); b.close()


def video(p, name, paper, slow):
    vd = f'{OUT}/_v'
    b, ctx, page, errs = c5.ctx_for(p, name, video=vd)
    go_about(page, name, paper, slow=slow)
    page.wait_for_function("location.pathname === '/about/' && window.__load && window.__load.ready", timeout=60000)
    page.wait_for_function('window.__lineT', timeout=60000)
    page.wait_for_timeout(2600 * max(1, slow))
    if slow <= 1:   # 戻り（吸い込まれる）も
        page.evaluate('window.__backLog = null'); c5.click(page, '.ab-back', c5.SIZES[name][2]); c5.back_ready(page)
    vp = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/enter_{name}_{paper}_{"x1" if slow <= 1 else f"slow{slow}"}.webm'
    if os.path.exists(dst): os.remove(dst)
    os.replace(vp, dst)
    log[f'video_{name}_{paper}_{slow}'] = {'errors': errs[:8]}


def perf(p, name, paper):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    cdp = ctx.new_cdp_session(page)
    page.goto(URL + f'?paper={paper}', wait_until='commit'); c5.top_ready(page)
    if mobile: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    rounds = []
    for i, (entry, sel) in enumerate((('more', '.intro-more'), ('more', '.intro-more'), ('hello', '.cf-list a[href="/about/"]'))):
        (c5.to_foot if entry == 'hello' else c5.to_more)(page)
        page.wait_for_timeout(300)
        t0 = page.evaluate('performance.now()')
        c5.click(page, sel, mobile); c5.about_ready(page)
        # About の入り（文字が現れ、線が描かれる 1.7 秒）
        rip = page.evaluate('window.__lineT || null')
        page.evaluate('window.__backLog = null')
        if i == 1: page.go_back()
        else: c5.click(page, '.ab-back', mobile)
        c5.back_ready(page)
        t1 = page.evaluate('performance.now()')
        fr = page.evaluate('window.__fr')
        st, seg = c5.stats(fr, t0, t1)
        r = {'i': i + 1, 'entry': entry, 'stats': st, 'slow': [[round(x[2] - t0), x[1], round(x[0], 1)] for x in seg if x[0] > 20]}
        if rip:
            ds = [x[0] for x in seg if rip[0] <= x[2] <= rip[1]]
            if ds: r['line'] = {'n': len(ds), 'fps': round(len(ds) * 1000 / sum(ds), 1), 'worst': round(max(ds), 1), 'over20': sum(1 for v in ds if v > 20)}
        rounds.append(r)
        print(name, paper, i + 1, json.dumps(st.get('all')), 'line', json.dumps(r.get('line')), flush=True)
    log[f'perf_{name}_{paper}'] = {'rounds': rounds, 'errors': errs[:8]}
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        if 'steps' in PARTS: steps(p, name); print('steps', name, flush=True)
        for paper in PAPERS:
            if 'hero' in PARTS: hero(p, name, paper); print('hero', name, paper, flush=True)
            if 'video' in PARTS and name != 'pc1920':
                video(p, name, paper, 1); video(p, name, paper, 3); print('video', name, paper, flush=True)
            if 'perf' in PARTS and name != 'pc1920':
                try: perf(p, name, paper)
                except Exception as e: log[f'perf_{name}_{paper}'] = {'fail': str(e)[:400]}; print('fail', e)
            json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
