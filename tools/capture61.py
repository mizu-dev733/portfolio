# 試作61（今ある水玉そのものに入る）の確認 → shots/proto61/。capture60.py から、連番を 0.08 秒ごと（押した直後〜部屋が開くまで）に
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture60.py [parts=perf,video,seq] [sizes=pc1440,sp390] [papers=b,a] [tag=p60] [query=]
#  perf ：トップ → About → 戻る を 3 回（More about me ×2（2 回目はブラウザの戻る）、フッターの About＝Say hello ×1）。
#         転換の間だけ（押してから動きが止まるまで）のコマの間隔：平均 fps・最低 fps（最悪のコマ）・20ms 超えの数・押してから最初に動くまで。
#         スマホは CPU 4 倍遅く
#  video：転換の動画（等速）。行き・戻り、More about me とフッター
#  seq  ：転換の連番のスクショ（遅回し ?slow で撮って、等間隔に並べた 1 枚の一覧も）
import sys, os, types, json, subprocess, glob, shutil
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['perf']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
PAPERS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['b', 'a']
TAG = sys.argv[4] if len(sys.argv) > 4 else 'p61'
Q = sys.argv[5] if len(sys.argv) > 5 else ''
OUT = os.path.join(here, '..', 'shots', 'proto61')
os.makedirs(OUT, exist_ok=True)
c5.OUT = OUT
URL = 'http://127.0.0.1:5210/'
LOGP = os.path.join(OUT, f'log_{TAG}.json')
log = json.load(open(LOGP, encoding='utf-8')) if os.path.exists(LOGP) else {}

# コマごとに「動いているか」も記録する（About に入りきって、机の画面からの引き・前へ進むのが止まったら false）
c5.INIT = c5.INIT.replace("const loop = (t) => { F.push([t, phase()]); requestAnimationFrame(loop); };", r'''const moving = () => { const c = document.documentElement.classList, r = window.__room;
    if (c.contains('os-trip') || c.contains('ab-leave') || c.contains('ab-wait')) return 1;
    if (window.__diveOn) return 1;
    if (c.contains('about-page') && r && (r.glance > 1e-4 || (r.dolly || 0) > 1e-4)) return 1;
    return 0; };
  const loop = (t) => { F.push([t, phase(), moving()]); requestAnimationFrame(loop); };''')


def window_stats(fr, t0):
    """押した t0 から、動きが止まるまで（moving が 0 に戻って 3 コマ続いた所）のコマの間隔"""
    seg, started, end, slow = [], None, None, []
    for i in range(1, len(fr)):
        t, ph, mv = fr[i]
        if t < t0: continue
        if mv and started is None: started = t
        if started is not None and not mv and all(not x[2] for x in fr[i:i + 3]) and t - started > 300:
            end = t; break
        seg.append(t - fr[i - 1][0]); slow.append([round(t - t0), ph, round(t - fr[i - 1][0], 1)]) if t - fr[i - 1][0] > 20 else None
    if not seg: return None
    span = sum(seg)
    return {'ms': round((end or fr[-1][0]) - t0), 'n': len(seg), 'fps': round(len(seg) * 1000 / span, 1), 'worst': round(max(seg), 1),
            'minFps': round(1000 / max(seg), 1), 'over20': sum(1 for v in seg if v > 20), 'over34': sum(1 for v in seg if v > 34),
            'p95': round(sorted(seg)[int(len(seg) * 0.95) - 1], 1), 'slow': slow}


MV0 = r'''(() => { window.__mv0 = []; window.__clk = []; let was = null;
  for (const t of ['pointerdown', 'click', 'touchstart']) addEventListener(t, () => window.__clk.push(performance.now()), true);
  const sig = () => { const m = document.querySelector('main'), r = window.__room, c = document.documentElement.classList;
    return [m && m.style.transform, c.contains('ab-leave'), r ? r.glance.toFixed(4) + (r.dolly || 0).toFixed(4) : ''].join('|'); };
  const f = (t) => { const s = sig(); if (was !== null && s !== was) window.__mv0.push(t); was = s; requestAnimationFrame(f); }; requestAnimationFrame(f); })();'''


def first_motion(page, t0):
    """押して（pointerdown・touchstart）から、画面が動き始めるまで（ms）"""
    return page.evaluate('(t0) => { const c = (window.__clk || []).filter((x) => x > t0)[0]; const m = (window.__mv0 || []).filter((x) => x > c)[0]; return c && m ? m - c : -1; }', t0)


def perf(p, name, paper):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    ctx.add_init_script(MV0)
    cdp = ctx.new_cdp_session(page)
    page.goto(URL + f'?paper={paper}{Q}', wait_until='commit')
    c5.top_ready(page)
    if mobile: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    rounds = []
    for i, (entry, sel) in enumerate((('more', '.intro-more'), ('more', '.intro-more'), ('hello', '.cf-list a[href="/about/"]'))):
        (c5.to_foot if entry == 'hello' else c5.to_more)(page)
        page.wait_for_timeout(400)
        t0 = page.evaluate('performance.now()')
        c5.click(page, sel, mobile); c5.about_ready(page)
        t1 = page.evaluate('performance.now()')
        page.evaluate('window.__backLog = null')
        if i == 1: page.go_back()
        else: c5.click(page, '.ab-back', mobile)
        c5.back_ready(page)
        fr = page.evaluate('window.__fr')
        fwd = window_stats(fr, t0); back = window_stats(fr, t1)
        fwd['start'] = round(first_motion(page, t0) or -1)
        back['start'] = round(first_motion(page, t1) or -1)
        r = {'i': i + 1, 'entry': entry, 'via': 'back' if i == 1 else 'link', 'fwd': fwd, 'back': back}
        rounds.append(r)
        print(name, paper, i + 1, entry, 'fwd', json.dumps(fwd), 'back', json.dumps(back), flush=True)
    log[f'perf_{name}_{paper}'] = {'rounds': rounds, 'errors': errs[:8]}
    ctx.close(); b.close()


def video(p, name, paper):
    mobile = c5.SIZES[name][2]
    vd = f'{OUT}/_v'
    b, ctx, page, errs = c5.ctx_for(p, name, video=vd)
    page.goto(URL + f'?paper={paper}{Q}', wait_until='commit'); c5.top_ready(page); c5.to_more(page)
    c5.click(page, '.intro-more', mobile); c5.about_ready(page)
    page.evaluate('window.__backLog = null'); c5.click(page, '.ab-back', mobile); c5.back_ready(page)
    c5.to_foot(page)
    c5.click(page, '.cf-list a[href="/about/"]', mobile); c5.about_ready(page)
    page.evaluate('window.__backLog = null'); page.go_back(); c5.back_ready(page)
    vp = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/trip_{TAG}_{name}_{paper}.webm'
    if os.path.exists(dst): os.remove(dst)
    os.replace(vp, dst)
    log.setdefault('errors', {})[f'video_{name}_{paper}'] = errs[:8]


def shots_during(page, d, done_js, xs):
    """転換を止めて（dive.js の pin）、時間の割合 xs の所を撮る。最後に放して終わるまで待つ"""
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + '/*.jpg'): os.remove(f)
    page.wait_for_function('window.__dive && window.__diveOn', timeout=10000)
    page.evaluate(f'window.__dive.pin = {xs[0]}')
    us = []
    for i, x in enumerate(xs):
        page.evaluate(f'window.__dive.pin = {x}')
        page.wait_for_timeout(700 if i == 0 else 300)
        page.screenshot(path=f'{d}/f{i:02d}.jpg', type='jpeg', quality=82)
        us.append(page.evaluate('window.__dive ? Math.round(window.__dive.u * 100) / 100 : null'))
    page.evaluate('window.__dive && (window.__dive.pin = null)')
    page.wait_for_function(done_js, timeout=30000)
    return us


def tile(d, out, mobile):
    fs = sorted(glob.glob(d + '/f*.jpg'))
    if not fs: return
    cols = 6 if not mobile else 10
    rows = (len(fs) + cols - 1) // cols
    tmp = d + '/_t'
    os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(tmp + '/*'): os.remove(f)
    for i, f in enumerate(fs): shutil.copy(f, f'{tmp}/t{i:02d}.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/t%02d.jpg', '-vf', f'scale={400 if not mobile else 180}:-2,tile={cols}x{rows}:padding=4:color=0x222222', '-frames:v', '1', out], check=False)
    shutil.rmtree(tmp, ignore_errors=True)


def seq(p, name, paper, entry):
    """遅回し（?slow=6）で、転換の間スクショを撮り続けて連番と一覧に"""
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL + f'?paper={paper}{Q}', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal && !document.documentElement.classList.contains("loading")', timeout=90000)
    page.wait_for_timeout(3000)
    (c5.to_foot if entry == 'hello' else c5.to_more)(page)
    page.wait_for_timeout(4000)
    key = f'{name}_{paper}_{entry}'
    sel = '.cf-list a[href="/about/"]' if entry == 'hello' else '.intro-more'
    din = 2.3 if mobile else 2.5; dout = 1.95 if mobile else 2.1
    step = float(os.environ.get('STEP', '0.08'))
    xs_in = [min(1, i * step / din) for i in range(int(din * 0.8 / step) + 1)] + [0.9, 1.0]
    xs_out = [min(1, 1 - (dout * 0.8 - i * step) / dout) for i in range(int(dout * 0.8 / step) + 1)] + [1.0]
    xs_out = [0.0, 0.1] + [x for x in xs_out if x > 0.12]
    c5.click(page, sel, mobile)
    u_in = shots_during(page, f'{OUT}/seq_{key}_in', "location.pathname === '/about/' && !window.__diveOn && !document.documentElement.classList.contains('ab-wait')", xs_in)
    page.wait_for_timeout(3500)
    back = os.environ.get('BACKSEL', '.ab-back')
    c5.click(page, back, mobile)
    u_out = shots_during(page, f'{OUT}/seq_{key}_out', "location.pathname === '/' && !window.__diveOn && !document.documentElement.classList.contains('os-trip')", xs_out)
    ctx.close(); b.close()
    for leg in ('in', 'out'): tile(f'{OUT}/seq_{key}_{leg}', f'{OUT}/seq_{key}_{leg}.jpg', mobile)
    log.setdefault('seq', {})[key] = {'u_in': u_in, 'u_out': u_out, 'errors': errs[:8]}


with sync_playwright() as p:
    for name in SEL:
        for paper in PAPERS:
            if 'perf' in PARTS:
                try: perf(p, name, paper)
                except Exception as e: log[f'perf_{name}_{paper}'] = {'fail': str(e)[:400]}; print('fail', e, flush=True)
            if 'video' in PARTS:
                video(p, name, paper)
            if 'seq' in PARTS:
                for entry in os.environ.get('ENTRIES', 'more,hello').split(','):
                    try: seq(p, name, paper, entry)
                    except Exception as e: print('seq fail', name, paper, entry, e, flush=True)
            json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(log, open(LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
