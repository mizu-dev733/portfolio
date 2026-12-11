# 試作 9（Say hello の水滴をやめて、藍の水彩のシミだけに）のスクショ・動画・fps（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto9/
# python -X utf8 tools/capture9.py [base_url] [pc1920,sp]
import sys, os, json, shutil, time, subprocess
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto9')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
EASE_JS = '(t) => t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2'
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
    fps = {}
    ctop = page.evaluate("document.querySelector('#contact').offsetTop")
    go(page, ctop - vh * 1.2, 0.01)
    page.wait_for_timeout(800)
    t0 = time.time() - t_start
    go(page, ctop, 1.6)
    page.wait_for_timeout(2400)
    page.screenshot(path=f'{OUT}/{name}_01_contact.png')
    fps['contact_idle'] = page.evaluate('window.__fps()')
    c = page.evaluate("(()=>{const r=document.getElementById('contact-top').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    # 文字のまわりをなでる（PC はマウス、スマホはタッチで少しずらす）
    wr = page.evaluate("(()=>{const r=document.getElementById('contact-word').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    if mobile:
        cdp = ctx.new_cdp_session(page)
        for i in range(6):
            x0 = wr[0] + wr[2] * (0.2 + 0.12 * i); y0 = wr[1] + wr[3] * 1.05
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x0, 'y': y0}]})
            for j in range(8):
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x0 + j * 4, 'y': y0 + j * 1.5}]})
                page.wait_for_timeout(30)
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            page.wait_for_timeout(150)
    else:
        import math
        for i in range(90):
            a = i / 90 * math.pi * 2
            page.mouse.move(wr[0] + wr[2] * (0.5 + 0.55 * math.cos(a)), wr[1] + wr[3] * (0.5 + 0.9 * math.sin(a)))
            page.wait_for_timeout(28)
            if i == 45:
                page.screenshot(path=f'{OUT}/{name}_02_pointer.png')
    fps['contact_pointer'] = page.evaluate('window.__fps()')
    page.wait_for_timeout(4000)
    page.screenshot(path=f'{OUT}/{name}_03_after.png')
    page.wait_for_timeout(8000)
    page.screenshot(path=f'{OUT}/{name}_04_after_12s.png')
    t1 = time.time() - t_start
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {'fps': fps, 'renderer': gl, 'errors': errs[:10]}
    v = page.video.path()
    ctx.close(); b.close()
    cut(v, t0, t1, f'{OUT}/contact_{name}.mp4')
    os.remove(v)


with sync_playwright() as p:
    which = (sys.argv[2] if len(sys.argv) > 2 else 'pc1920,sp').split(',')
    for j in [('pc1920', 1920, 1080, False), ('sp', 390, 844, True)]:
        if j[0] in which:
            run(p, *j)
shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
json.dump(log, open(os.path.join(OUT, 'fps.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
