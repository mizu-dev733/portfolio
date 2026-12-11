# 試作55（About の見出しの大きさ・転換のカクつき）の確認 → shots/proto55/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。
# python -X utf8 tools/capture55.py [parts=perf,hero,video] [sizes=pc1440,sp390] [papers=a,b] [tag=before|after] [base=http://127.0.0.1:5210/]
#  perf ：トップ → About → 戻る を 3 回（入口：3 文の下の More about me ×2、フッターの About＝Say hello ×1）。
#         すべてのコマの間隔（rAF）・段（転換／About の入り／About／戻りの寄り／逆回し）・WebGL の重い呼び出し（texImage2D・シェーダー）と、
#         Chrome のトレース（長いタスクの中身：GC・レイアウト・スタイル・swup の DOM 差し替え）。スマホは CPU 4 倍遅く
#  hero ：About の 1 画面目（PC 1440・1920、スマホ 390）
#  video：転換の動画（等速）
#  modal：章のモーダルの開閉（章の名前 → 次の章 → Esc → 部屋の物 → 後ろを押して閉じる）の動画とスクショ
import sys, os, json, statistics
from playwright.sync_api import sync_playwright

PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['perf', 'hero', 'video']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
PAPERS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['a', 'b']
TAG = sys.argv[4] if len(sys.argv) > 4 else 'after'
URL = sys.argv[5] if len(sys.argv) > 5 else 'http://127.0.0.1:5210/'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'shots', 'proto55')
os.makedirs(OUT, exist_ok=True)
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--js-flags=--expose-gc']
LOGP = os.path.join(OUT, f'log_{TAG}.json')
log = json.load(open(LOGP, encoding='utf-8')) if os.path.exists(LOGP) else {}

# すべてのコマの時刻と、その時の段。WebGL の重い呼び出し（2ms 以上）も時刻つきで
INIT = r'''(() => {
  const F = (window.__fr = []), G = (window.__gl = []);
  const phase = () => { const c = document.documentElement.classList;
    if (c.contains('ab-leave')) return 'leave';
    if (c.contains('about-page')) return c.contains('ab-wait') ? 'enter' : 'about';
    if (c.contains('os-trip')) return 'trip';
    return 'top'; };
  const loop = (t) => { F.push([t, phase()]); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
  const wrap = (P, names) => names.forEach((n) => { const f = P[n]; if (!f) return; P[n] = function (...a) {
    const t0 = performance.now(); const r = f.apply(this, a); const d = performance.now() - t0;
    if (d > 2) G.push([t0, n, Math.round(d * 10) / 10, a[6] && a[6].width ? a[6].width : (a[5] && a[5].width) || (a[3] || '')]); return r; }; });
  for (const C of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) if (C) wrap(C.prototype, ['texImage2D', 'texSubImage2D', 'compileShader', 'linkProgram', 'getProgramParameter', 'getShaderParameter', 'generateMipmap', 'readPixels', 'drawElements', 'drawArrays']);
})();'''
CATS = os.environ.get('CATS', 'devtools.timeline,disabled-by-default-devtools.timeline,v8,v8.gc,blink.user_timing,gpu,disabled-by-default-devtools.timeline.frame')


def ctx_for(p, name, video=None):
    vw, vh, mobile = SIZES[name]
    b = p.chromium.launch(headless=True, args=ARGS)
    kw = dict(viewport={'width': vw, 'height': vh}, is_mobile=mobile, has_touch=mobile)
    if video:
        kw.update(record_video_dir=video, record_video_size={'width': vw, 'height': vh})
    ctx = b.new_context(**kw)
    ctx.add_init_script(INIT)
    if os.environ.get('EXPJS'):
        ctx.add_init_script(os.environ['EXPJS'])
    if os.environ.get('EXPCSS'):   # 切り分け用：CSS を足して測る
        ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = %s; document.head.appendChild(s); })" % json.dumps(os.environ['EXPCSS']))
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    return b, ctx, page, errs


def top_ready(page):
    page.wait_for_function('window.__load && window.__load.reveal && !document.documentElement.classList.contains("loading")', timeout=60000)
    page.wait_for_timeout(int(os.environ.get('TOPWAIT', '2500')))


def to_more(page):
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
      window.__lenis.scrollTo(y, { immediate: true }); }''')
    page.wait_for_timeout(900)


def to_foot(page):
    page.evaluate('window.__lenis.scrollTo(document.documentElement.scrollHeight, { immediate: true })')
    page.wait_for_timeout(1800)


def click(page, sel, mobile):
    r = page.locator(sel).first.bounding_box()
    x, y = r['x'] + min(24, r['width'] / 2), r['y'] + r['height'] / 2
    if mobile:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y, steps=4); page.wait_for_timeout(300); page.mouse.click(x, y)


def about_ready(page):
    page.wait_for_function("location.pathname === '/about/' && window.__load && window.__load.ready && !document.documentElement.classList.contains('ab-wait')", timeout=30000)
    page.wait_for_timeout(3200)   # 入りの動き（引き・文字）と 8K の差し替えまで


def back_ready(page):
    page.wait_for_function("location.pathname === '/' && window.__backLog && window.__backLog.fps && !document.documentElement.classList.contains('os-trip')", timeout=30000)
    page.wait_for_timeout(1200)


def stats(fr, t0, t1):
    """t0〜t1 のコマの間隔（段ごと）"""
    seg = [(fr[i][0] - fr[i - 1][0], fr[i][1], fr[i][0]) for i in range(1, len(fr)) if t0 <= fr[i][0] <= t1]
    out = {}
    for ph in ('trip', 'enter', 'about', 'leave', 'top', 'all'):
        d = [x for x in seg if ph == 'all' or x[1] == ph]
        if not d: continue
        ds = [x[0] for x in d]
        span = sum(ds)
        out[ph] = {'n': len(ds), 'fps': round(len(ds) * 1000 / span, 1), 'worst': round(max(ds), 1), 'over20': sum(1 for v in ds if v > 20), 'over34': sum(1 for v in ds if v > 34),
                   'worstAt': round([x[2] for x in d if x[0] == max(ds)][0])}
    return out, seg


def trace_long(events, pid_main, tid_main, t0us, thr=20):
    """メインスレッドの長いタスク（thr ms 超え）と、その中の時間の内訳"""
    main = [e for e in events if e.get('pid') == pid_main and e.get('tid') == tid_main and e.get('ph') == 'X']
    tasks = [e for e in main if e['name'] in ('RunTask', 'ThreadControllerImpl::RunTask') and e.get('dur', 0) > thr * 1000]
    res = []
    for t in tasks:
        a, z = t['ts'], t['ts'] + t['dur']
        kids = {}
        for e in main:
            if e is t or e['ts'] < a or e['ts'] + e.get('dur', 0) > z: continue
            n = e['name']
            if n in ('FunctionCall', 'EvaluateScript', 'TimerFire', 'FireAnimationFrame', 'EventDispatch', 'Layout', 'UpdateLayoutTree', 'Paint', 'PrePaint', 'Layerize',
                     'MinorGC', 'MajorGC', 'V8.GC_SCAVENGER', 'V8.GC_MARK_COMPACTOR', 'BlinkGC.AtomicPhase', 'ParseHTML', 'ParseAuthorStyleSheet', 'Decode Image', 'ImageDecodeTask',
                     'v8.compile', 'v8.parseOnBackground', 'V8.CompileCode', 'CompositeLayers', 'HitTest', 'ScheduleStyleRecalculation', 'InvalidateLayout', 'UpdateLayer'):
                kids[n] = kids.get(n, 0) + e.get('dur', 0) / 1000
            if n == 'FunctionCall' and e.get('args', {}).get('data', {}).get('functionName'):
                fn = e['args']['data']['functionName'] + ' ' + (e['args']['data'].get('url') or '').split('/')[-1].split('?')[0] + ':' + str(e['args']['data'].get('lineNumber'))
                kids['fn:' + fn] = kids.get('fn:' + fn, 0) + e.get('dur', 0) / 1000
        res.append({'at': round((a - t0us) / 1000), 'ms': round(t['dur'] / 1000, 1), 'in': {k: round(v, 1) for k, v in sorted(kids.items(), key=lambda kv: -kv[1])[:8] if v >= 1}})
    return res


def perf(p, name, paper):
    mobile = SIZES[name][2]
    b, ctx, page, errs = ctx_for(p, name)
    cdp = ctx.new_cdp_session(page)
    page.goto(URL + f'?paper={paper}', wait_until='commit')
    top_ready(page)
    if mobile: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    rounds = []
    for i, (entry, sel) in enumerate((('more', '.intro-more'), ('more', '.intro-more'), ('hello', '.cf-list a[href="/about/"]'))):
        (to_foot if entry == 'hello' else to_more)(page)
        # トレースは 1 回目と 2 回目
        tracing = True
        if tracing:
            ev = []
            cdp.on('Tracing.dataCollected', lambda d: ev.extend(d['value']))
            cdp.send('Tracing.start', {'categories': CATS, 'transferMode': 'ReportEvents'})
        page.wait_for_timeout(300)
        t0 = page.evaluate("performance.mark('pf-t0'), performance.now()")
        page.evaluate('window.__gl.length = 0')
        click(page, sel, mobile); about_ready(page)
        page.evaluate('window.__backLog = null')
        if i == 1: page.go_back()
        else: click(page, '.ab-back', mobile)
        back_ready(page)
        t1 = page.evaluate('performance.now()')
        fr = page.evaluate('window.__fr')
        gl = page.evaluate('window.__gl')
        st, seg = stats(fr, t0, t1)
        r = {'i': i + 1, 'entry': entry, 'via': 'back' if i == 1 else 'link', 'stats': st,
             'slow': [[round(x[2] - t0), x[1], round(x[0], 1)] for x in seg if x[0] > 20],
             'gl': [[round(g[0] - t0), g[1], g[2], g[3]] for g in gl if g[2] > 4][:40],
             'trip': page.evaluate('window.__load && window.__load.tripLog'),
             'back': page.evaluate('window.__backLog && { fps: __backLog.fps, worst: Math.round(__backLog.worst) }'),
             'frames': [[round(x[2] - t0), x[1], round(x[0], 1)] for x in seg]}
        if tracing:
            done = []
            cdp.once('Tracing.tracingComplete', lambda d: done.append(1))
            cdp.send('Tracing.end')
            for _ in range(200):
                if done: break
                page.wait_for_timeout(100)
            # メインスレッド（CrRendererMain）を探す
            names = {(e['pid'], e['tid']): e['args']['name'] for e in ev if e.get('ph') == 'M' and e.get('name') == 'thread_name'}
            mains = [k for k, v in names.items() if v == 'CrRendererMain']
            # performance.now() の 0 は navigationStart。トレースの時刻はクリックの直前のマーク（TimerFire 等）では合わせにくいので、
            # 一番最初の長いタスクの時刻を相対で（at はトレース開始からの ms）
            mk = [e['ts'] for e in ev if e.get('name') == 'pf-t0']
            ts0 = mk[0] if mk else min(e['ts'] for e in ev if e.get('ts'))
            longs = []
            for pm in mains:
                longs += trace_long(ev, pm[0], pm[1], ts0)
            r['long'] = sorted(longs, key=lambda x: -x['ms'])[:12]
            json.dump(ev, open(f'{OUT}/trace_{TAG}_{name}_{paper}_{i + 1}.json', 'w'))
        rounds.append(r)
        print(name, paper, i + 1, json.dumps(st.get('all')), 'trip', json.dumps(st.get('trip')), 'leave', json.dumps(st.get('leave')), flush=True)
    log[f'perf_{name}_{paper}'] = {'rounds': rounds, 'errors': errs[:8]}
    ctx.close(); b.close()


def hero(p, name):
    mobile = SIZES[name][2]
    for paper in ('a',):
        b, ctx, page, errs = ctx_for(p, name)
        page.goto(URL + f'?paper={paper}', wait_until='commit'); top_ready(page); to_more(page)
        click(page, '.intro-more', mobile); about_ready(page)
        page.screenshot(path=f'{OUT}/hero_{TAG}_{name}.png')
        h = page.evaluate('''() => { const e = document.querySelector('.ab-title'), s = getComputedStyle(e); const r = e.getBoundingClientRect();
          const say = [...document.querySelectorAll('.ab-say')].map((x) => getComputedStyle(x).fontSize);
          return { fs: s.fontSize, lh: s.lineHeight, w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.left), y: Math.round(r.top), say } }''')
        log[f'hero_{name}'] = {'h1': h, 'errors': errs[:8]}
        # 章の見出しも 1 枚
        page.evaluate("window.__lenis.scrollTo(document.querySelector('#career'), { immediate: true, offset: -80 })"); page.wait_for_timeout(1600)
        page.screenshot(path=f'{OUT}/career_{TAG}_{name}.png')
        ctx.close(); b.close()


def video(p, name, paper):
    mobile = SIZES[name][2]
    vd = f'{OUT}/_v'
    b, ctx, page, errs = ctx_for(p, name, video=vd)
    page.goto(URL + f'?paper={paper}', wait_until='commit'); top_ready(page); to_more(page)
    click(page, '.intro-more', mobile); about_ready(page)
    page.evaluate('window.__backLog = null'); click(page, '.ab-back', mobile); back_ready(page)
    to_foot(page)
    click(page, '.cf-list a[href="/about/"]', mobile); about_ready(page)
    page.evaluate('window.__backLog = null'); page.go_back(); back_ready(page)
    vp = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/trip_{TAG}_{name}_{paper}.webm'
    if os.path.exists(dst): os.remove(dst)
    os.replace(vp, dst)


def modal(p, name):
    mobile = SIZES[name][2]
    vd = f'{OUT}/_v'
    b, ctx, page, errs = ctx_for(p, name, video=vd)
    page.goto(URL + '?paper=a', wait_until='commit'); top_ready(page); to_more(page)
    click(page, '.intro-more', mobile); about_ready(page)
    st = []
    click(page, '.ab-toc a[href="#career"]', mobile); page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/modal_{name}_career.png')
    st.append(page.evaluate("({open: document.querySelector('.ab-dlg').open, cur: __modal.cur, focus: document.activeElement.textContent.trim().slice(0, 20)})"))
    click(page, '.ab-dlg-next', mobile); page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/modal_{name}_skills.png')
    st.append(page.evaluate("({cur: __modal.cur, n: document.querySelector('.ab-dlg-n').textContent})"))
    if mobile: click(page, '.ab-dlg-x', mobile)
    else: page.keyboard.press('Escape')
    page.wait_for_timeout(900)
    st.append(page.evaluate("({open: document.querySelector('.ab-dlg').open, focus: document.activeElement.textContent.trim().slice(0, 20)})"))
    # 部屋の物（ラジオ → Career 以外：見えている物の点）から開いて、後ろを押して閉じる
    btn = page.evaluate("(() => { const b = [...document.querySelectorAll('.ab-obj')].find((x) => !x.classList.contains('is-edge')); return b && b.dataset.sec; })()")
    if btn:
        if mobile: click(page, f'.ab-obj[data-sec="{btn}"]', mobile)
        else:
            # PC は指す所で部屋が少し回り、物の点も動く：近づけてから、止まった所を押す
            for _ in range(3):
                r = page.locator(f'.ab-obj[data-sec="{btn}"]').bounding_box()
                page.mouse.move(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2, steps=8); page.wait_for_timeout(900)
            page.mouse.click(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2)
        page.wait_for_timeout(900)
        page.screenshot(path=f'{OUT}/modal_{name}_obj_{btn}.png')
        st.append(page.evaluate("({open: document.querySelector('.ab-dlg').open, cur: __modal.cur})"))
        if mobile: page.touchscreen.tap(SIZES[name][0] / 2, 30)
        else: page.mouse.click(30, SIZES[name][1] / 2)
        page.wait_for_timeout(900)
        st.append(page.evaluate("({open: document.querySelector('.ab-dlg').open})"))
    log[f'modal_{name}'] = {'steps': st, 'obj': btn, 'errors': errs[:8]}
    vp = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/modal_{name}.webm'
    if os.path.exists(dst): os.remove(dst)
    os.replace(vp, dst)


with sync_playwright() as p:
    for name in SEL:
        if 'modal' in PARTS and name != 'pc1920':
            modal(p, name); print('modal', name, flush=True)
        if 'hero' in PARTS:
            hero(p, name); print('hero', name, flush=True)
        for paper in PAPERS:
            if 'perf' in PARTS and name != 'pc1920':
                try: perf(p, name, paper)
                except Exception as e: log[f'perf_{name}_{paper}'] = {'fail': str(e)[:400]}; print('fail', e)
            if 'video' in PARTS and name != 'pc1920':
                video(p, name, paper)
            json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
