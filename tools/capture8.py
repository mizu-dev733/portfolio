# 試作 8（Works の左の文字を、画の水の広がりと同時ににじんで入れ替える：案 1）の動画・スクショ・fps
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto8/
# works_{pc1920,sp}.mp4：01→02→03 と進み、03→02 へ逆スクロールで戻る
# python -X utf8 tools/capture8.py [base_url] [pc1920,sp]
import sys, os, json, shutil, time, subprocess
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto8')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
EASE_JS = '(t) => t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2'
FPS_JS = """() => { window.__fl = []; let p = performance.now(), n = 0;
  const f = (t) => { window.__fl.push(t - p); p = t; if (++n < 600) requestAnimationFrame(f); }; requestAnimationFrame(f); }"""
FPS_READ = """() => { const a = window.__fl.slice(1); const m = a.reduce((s, v) => s + v, 0) / a.length;
  return { avg: Math.round(1000 / m), worst_ms: Math.round(Math.max(...a)) }; }"""
log = {}


def go(page, y, dur):
    page.evaluate(f'window.__lenis.scrollTo({y}, {{ duration: {dur}, easing: {EASE_JS} }})')
    page.wait_for_timeout(int(dur * 1000) + 60)


def cut(src, a, b, dst):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{a:.2f}', '-to', f'{b:.2f}', '-i', src,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', dst], check=True)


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
    top = page.evaluate("document.querySelector('#works').offsetTop")
    seg = page.evaluate("(document.querySelector('#works').offsetHeight - innerHeight) / 2")
    go(page, top + 2, 1.2)
    page.wait_for_timeout(1500)
    t0 = time.time() - t_start
    page.evaluate(FPS_JS)
    # 01 → 02：途中で止めて、文字がにじむ中間をスクショ
    go(page, top + seg * 0.4, 1.6)
    page.wait_for_timeout(700)
    page.screenshot(path=f'{OUT}/{name}_mid_1to2.png')
    go(page, top + seg, 1.4)
    page.wait_for_timeout(1500)
    # 02 → 03 は一気に
    go(page, top + seg * 2, 2.2)
    page.wait_for_timeout(1500)
    # 03 → 02 へ逆スクロール
    go(page, top + seg * 1.0, 2.2)
    page.wait_for_timeout(1500)
    t1 = time.time() - t_start
    fps = page.evaluate(FPS_READ)
    page.screenshot(path=f'{OUT}/{name}_back_02.png')
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {'fps_during_works': fps, 'renderer': gl, 'works': page.evaluate('window.__works()'), 'errors': errs[:10]}
    v = page.video.path()
    ctx.close(); b.close()
    cut(v, t0, t1, f'{OUT}/works_{name}.mp4')
    os.remove(v)


with sync_playwright() as p:
    which = sys.argv[2] if len(sys.argv) > 2 else 'pc1920,sp'
    for j in [('pc1920', 1920, 1080, False), ('sp', 390, 844, True)]:
        if j[0] in which.split(','):
            run(p, *j)
shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
with open(os.path.join(OUT, 'fps.json'), 'w', encoding='utf-8') as f:
    json.dump(log, f, ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
