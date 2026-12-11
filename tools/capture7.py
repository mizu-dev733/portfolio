# 試作 7（ページ内移動：遠い所は藍のにじみで切り替え、近い所はなめらかにスクロール）の動画・スクショ・fps
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto7/
# far_{pc1920,sp}.mp4：Contact の Index「Top」「Works」を押す（にじみで切り替え）
# near_{pc1920,sp}.mp4：#record の少し下（1 画面以内）から「Client work」へ（なめらかにスクロール）
# python -X utf8 tools/capture7.py [base_url] [pc1920,sp]
import sys, os, json, shutil, time, subprocess
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto7')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
EASE_JS = '(t) => t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2'
# 幕の間の fps を rAF で数える（毎フレームの間隔）
FPS_JS = """() => { window.__fl = []; let p = performance.now(), n = 0;
  const f = (t) => { window.__fl.push(t - p); p = t; if (++n < 90) requestAnimationFrame(f); }; requestAnimationFrame(f); }"""
FPS_READ = """() => { const a = window.__fl.slice(1); const m = a.reduce((s, v) => s + v, 0) / a.length;
  return { avg: Math.round(1000 / m), worst_ms: Math.round(Math.max(...a)) }; }"""
log = {}


def go(page, y, dur):
    page.evaluate(f'window.__lenis.scrollTo({y}, {{ duration: {dur}, easing: {EASE_JS} }})')
    page.wait_for_timeout(int(dur * 1000) + 60)


def cut(src, a, b, dst):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{a:.2f}', '-to', f'{b:.2f}', '-i', src,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', dst], check=True)


def click_link(page, href):
    r = page.evaluate(f"""(() => {{ const r = document.querySelector('#contact a[href="{href}"]').getBoundingClientRect();
      return [r.left + r.width / 2, r.top + r.height / 2]; }})()""")
    page.mouse.move(r[0], r[1])
    page.wait_for_timeout(250)
    page.mouse.click(r[0], r[1])


def run(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v')
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1,
                        is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir, record_video_size={'width': vw, 'height': vh})
    t_start = time.time()
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(3500)
    res = {}
    end = page.evaluate('document.documentElement.scrollHeight - innerHeight')
    # ---- 遠い移動：一番下 → Top、もう一度一番下 → Works ----
    go(page, end, 0.01)
    page.wait_for_timeout(1500)
    t0 = time.time() - t_start
    page.evaluate(FPS_JS)
    click_link(page, '#hero')
    page.wait_for_timeout(2200)
    res['far_fps'] = page.evaluate(FPS_READ)
    res['far_top'] = page.evaluate('[window.scrollY, location.hash, history.length]')
    page.wait_for_timeout(600)
    go(page, end, 0.01)
    page.wait_for_timeout(1500)
    page.evaluate(FPS_JS)
    click_link(page, '#works')
    page.wait_for_timeout(2200)
    res['far_fps_works'] = page.evaluate(FPS_READ)
    res['far_works'] = page.evaluate("[window.scrollY, document.querySelector('#works').offsetTop, location.hash]")
    t1 = time.time() - t_start
    # ---- 近い移動：#record の 0.6 画面下から「Client work」へ（リンクは画面の外なので、要素の click で） ----
    rtop = page.evaluate("document.querySelector('#record').offsetTop")
    go(page, rtop + vh * 0.6, 1.2)
    page.wait_for_timeout(1000)
    t2 = time.time() - t_start
    page.evaluate("""() => { window.__ys = []; const f = () => { window.__ys.push(Math.round(scrollY)); if (window.__ys.length < 80) requestAnimationFrame(f); }; requestAnimationFrame(f);
      document.querySelector('#contact a[href="#record"]').click(); }""")
    page.wait_for_timeout(1800)
    ys = page.evaluate('window.__ys')
    res['near'] = {'from': ys[0], 'to': ys[-1], 'target': rtop, 'distinct_steps': len(set(ys)),
                   'wipe_shown': page.evaluate("getComputedStyle(document.querySelector('.ink-wipe')).visibility")}
    t3 = time.time() - t_start
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {**res, 'renderer': gl, 'errors': errs[:10]}
    v = page.video.path()
    t_end = time.time() - t_start
    ctx.close()
    # ---- prefers-reduced-motion：ふつうのジャンプ（幕なし） ----
    c2 = b.new_context(viewport={'width': vw, 'height': vh}, reduced_motion='reduce', is_mobile=mobile, has_touch=mobile)
    p2 = c2.new_page()
    p2.goto(BASE, wait_until='networkidle')
    p2.wait_for_timeout(1500)
    p2.evaluate('scrollTo(0, document.documentElement.scrollHeight)')
    p2.wait_for_timeout(500)
    p2.evaluate("document.querySelector('#contact a[href=\"#works\"]').click()")
    p2.wait_for_timeout(300)
    log[name]['reduced'] = p2.evaluate("[scrollY, document.querySelector('#works').offsetTop, location.hash, !!document.querySelector('.ink-wipe')]")
    c2.close()
    b.close()
    # 動画の頭はページを作る前から始まるので、長さとの差でずらす
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', v],
                               capture_output=True, text=True).stdout.strip() or t_end)
    off = dur - t_end
    log[name]['video_offset'] = round(off, 2)
    t0, t1, t2, t3 = t0 + off, t1 + off, t2 + off, t3 + off
    cut(v, t0 - 1.6, t1, f'{OUT}/far_{name}.mp4')
    cut(v, t2 - 1.2, t3, f'{OUT}/near_{name}.mp4')
    shutil.move(v, f'{OUT}/{name}.webm')
    # 静止画は動画から：押してから 頭から 0.12 秒ごとに並べる
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '1.3', '-i', f'{OUT}/far_{name}.mp4',
                    '-vf', f"fps=1/0.1,scale={min(vw, 640)}:-1,tile=5x2", '-frames:v', '1', f'{OUT}/{name}_far_frames.png'], check=True)


with sync_playwright() as p:
    which = sys.argv[2] if len(sys.argv) > 2 else 'pc1920,sp'
    for j in [('pc1920', 1920, 1080, False), ('sp', 390, 844, True)]:
        if j[0] in which.split(','):
            run(p, *j)
shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
print(json.dumps(log, ensure_ascii=False, indent=1))
