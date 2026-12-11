# 作品の切り替えだけの短い動画（PC・スマホ）→ shots/proto3/works_{pc,sp}.mp4
# python -X utf8 tools/clip3.py [base_url]
import sys, os, time, shutil, subprocess
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto3')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']


def clip(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_c')
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1,
                        is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir, record_video_size={'width': vw, 'height': vh})
    t_start = time.time()
    page = ctx.new_page()
    page.goto(BASE, wait_until='networkidle')
    page.wait_for_timeout(1500)
    top = page.evaluate("document.querySelector('#works').offsetTop")
    seg = page.evaluate('innerHeight*1.3')
    page.evaluate(f'window.__lenis.scrollTo({top + 2}, {{ immediate: true }})')
    page.wait_for_timeout(1500)
    t0 = time.time() - t_start
    for k in range(1, 3):
        page.evaluate(f'window.__lenis.scrollTo({top + seg * k}, {{ duration: 2.2, easing: (t) => t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2 }})')
        page.wait_for_timeout(3300)
    t1 = time.time() - t_start
    v = page.video.path()
    ctx.close(); b.close()
    dst = os.path.join(OUT, f'works_{name}.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{t0:.2f}', '-to', f'{t1:.2f}', '-i', v,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', dst], check=True)
    print(name, f'{t1 - t0:.1f}s', dst)


with sync_playwright() as p:
    clip(p, 'pc', 1440, 900, False)
    clip(p, 'sp', 390, 844, True)
shutil.rmtree(os.path.join(OUT, '_c'), ignore_errors=True)
