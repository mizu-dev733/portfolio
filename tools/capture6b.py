# 試作 6b（切り替えを中央から・水滴は大きな 1 滴だけ）のスクショ・動画・fps（専用の一時プロファイルのヘッドレス Chromium）→ shots/proto6b/
# works_{pc,sp}.mp4 は Works の切り替えだけ、contact_{pc,sp}.mp4 は Say hello だけ
# python -X utf8 tools/capture6b.py [base_url] [pc1920,sp]
import sys, os, json, shutil, time, subprocess
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto6b')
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
    fps = {'hero_idle': page.evaluate('window.__fps()')}
    top = page.evaluate("document.querySelector('#works').offsetTop")
    seg = page.evaluate("(document.querySelector('#works').offsetHeight - innerHeight) / 2")
    go(page, top - vh * 0.6, 1.2)
    fps['scroll'] = page.evaluate('window.__fps()')
    go(page, top + 2, 1.0)
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{name}_01_works_1.png')
    # Works の切り替え（動画用に通しで）
    t0 = time.time() - t_start
    for k in (1, 2):
        base = top + seg * (k - 1)
        for f, tag in [(0.35, 'a'), (0.55, 'b'), (0.75, 'c')]:
            go(page, base + seg * f, 0.7 if f > 0.35 else 1.0)
            page.wait_for_timeout(500)
            page.screenshot(path=f'{OUT}/{name}_02_trans{k}_{tag}.png')
        go(page, base + seg, 0.8)
        page.wait_for_timeout(1600)
        page.screenshot(path=f'{OUT}/{name}_03_works_{k + 1}.png')
        fps[f'works_{k}'] = page.evaluate('window.__fps()')
    t1 = time.time() - t_start
    # 続きの作品
    mtop = page.evaluate("document.querySelector('#works-more').offsetTop")
    go(page, mtop - vh * 0.25, 1.4)
    page.wait_for_timeout(2400)
    page.screenshot(path=f'{OUT}/{name}_04_works_more.png')
    # Client work
    rtop = page.evaluate("document.querySelector('#record').offsetTop")
    go(page, rtop, 1.4)
    page.wait_for_timeout(1000)
    page.screenshot(path=f'{OUT}/{name}_05_record.png')
    page.screenshot(path=f'{OUT}/{name}_05_record_all.png', full_page=True,
                    clip=page.evaluate("(()=>{const r=document.querySelector('#record');return {x:0,y:r.offsetTop,width:innerWidth,height:r.offsetHeight}})()"))
    # Say hello
    ctop = page.evaluate("document.querySelector('#contact').offsetTop")
    t2 = time.time() - t_start
    go(page, ctop, 1.6)
    page.wait_for_timeout(2400)
    page.screenshot(path=f'{OUT}/{name}_06_contact.png')
    fps['contact'] = page.evaluate('window.__fps()')
    c = page.evaluate("(()=>{const r=document.getElementById('contact-top').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    # 左右に大きく：左端 → 右端 → 中央
    for i in range(60):
        u = 0.04 + 0.92 * (i / 59)
        page.mouse.move(c[0] + c[2] * (0.5 - 0.46 * min(1, i / 20) if i < 20 else u), c[1] + c[3] * 0.5)
        page.wait_for_timeout(35)
        if i == 19:
            page.wait_for_timeout(900)
            page.screenshot(path=f'{OUT}/{name}_07_contact_left.png')
    page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/{name}_07_contact_right.png')
    for i in range(20):
        page.mouse.move(c[0] + c[2] * (0.96 - 0.46 * i / 19), c[1] + c[3] * (0.5 + 0.1 * ((i % 10) / 10)))
        page.wait_for_timeout(30)
    page.wait_for_timeout(300)
    page.screenshot(path=f'{OUT}/{name}_07_contact_pointer.png')
    page.wait_for_timeout(1500)
    # 滴の下半分ににじみを置いて、滴の中では上下逆さまに映るかを見る
    page.mouse.move(c[0] + c[2] * 0.5, c[1] + c[3] * 0.5)
    page.wait_for_timeout(1200)
    page.evaluate("""()=>{const r=document.getElementById('contact-top').getBoundingClientRect();
      const x=r.left+r.width*0.5, y=r.top+r.height*0.54;
      for(let k=0;k<4;k++) window.__water.drop(x+(k-1.5)*r.width*0.06, y+r.height*0.3, 0.09, 1.2, 0.5);}""")
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{OUT}/{name}_08_contact_bleed.png')
    t3 = time.time() - t_start
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {'fps': fps, 'renderer': gl, 'errors': errs[:10]}
    v = page.video.path()
    ctx.close(); b.close()
    cut(v, t0, t1, f'{OUT}/works_{name}.mp4')
    cut(v, t2, t3, f'{OUT}/contact_{name}.mp4')
    shutil.move(v, f'{OUT}/{name}.webm')


with sync_playwright() as p:
    which = sys.argv[2] if len(sys.argv) > 2 else 'pc1920,sp'
    for j in [('pc1920', 1920, 1080, False), ('sp', 390, 844, True)]:
        if j[0] in which.split(',') or (j[0] == 'pc1920' and 'pc' in which.split(',')):
            run(p, *j)
shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
print(json.dumps(log, ensure_ascii=False, indent=1))
