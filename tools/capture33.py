# 試作33：FV の「Scroll」の 1 滴。PC 1440・スマホ 390 × 紙A・紙B の動画・スクショ・拡大・fps → shots/proto33/
# python -X utf8 tools/capture33.py [base_url]
import sys, os, time, shutil, subprocess
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto33')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
os.makedirs(OUT, exist_ok=True)


def run(p, name, vw, vh, mobile, paper):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_c')
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1,
                        is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir, record_video_size={'width': vw, 'height': vh})
    ts = time.time()
    pg = ctx.new_page()
    pg.goto(f'{BASE}?paper={paper}', wait_until='networkidle')
    pg.wait_for_timeout(3500)
    t0 = time.time() - ts
    pg.wait_for_timeout(5000)              # 2 周ちょっと
    fps = [pg.evaluate('window.__fps ? window.__fps() : null')]
    tag = f'{name}_paper{paper}'
    pg.screenshot(path=os.path.join(OUT, f'{tag}.png'))
    r = pg.evaluate("(()=>{const r=document.querySelector('.hero-scroll').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    s = pg.evaluate("(()=>{const r=document.querySelector('.hero-scroll .sc').getBoundingClientRect();return [r.top,r.bottom]})()")
    x, y, w, h = r
    clip = {'x': max(0, x - 40), 'y': max(0, y - 30), 'width': w + 80, 'height': min(vh - max(0, y - 30), h + 30 + (s[1] - y) + 20)}
    for i, ms in enumerate([0, 700, 1300, 1800]):
        pg.wait_for_timeout(ms - ([0, 0, 700, 1300][i]) if i else 0)
        pg.screenshot(path=os.path.join(OUT, f'{tag}_zoom{i+1}.png'), clip=clip, scale='device')
    # スクロールし始めたら消え、FV に戻ったら再び出る
    pg.evaluate('window.__lenis ? window.__lenis.scrollTo(innerHeight*0.6,{duration:1.2}) : scrollTo(0, innerHeight*0.6)')
    pg.wait_for_timeout(1800)
    away = pg.evaluate("[document.documentElement.className, getComputedStyle(document.querySelector('.hero-scroll .sc')).opacity]")
    pg.evaluate('window.__lenis ? window.__lenis.scrollTo(0,{duration:1.2}) : scrollTo(0,0)')
    pg.wait_for_timeout(3000)
    back = pg.evaluate("getComputedStyle(document.querySelector('.hero-scroll .sc')).opacity")
    fps.append(pg.evaluate('window.__fps ? window.__fps() : null'))
    t1 = time.time() - ts
    v = pg.video.path()
    ctx.close(); b.close()
    dst = os.path.join(OUT, f'{tag}.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{t0:.2f}', '-to', f'{t1:.2f}', '-i', v,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', dst], check=True)
    print(tag, 'fps', fps, 'away', away[1], 'back', back, 'scroll-rect', [round(a) for a in r], 'line', [round(a) for a in s], 'vh', vh)


with sync_playwright() as p:
    for paper in 'ab':
        run(p, 'pc1440', 1440, 900, False, paper)
        run(p, 'sp390', 390, 844, True, paper)
shutil.rmtree(os.path.join(OUT, '_c'), ignore_errors=True)
