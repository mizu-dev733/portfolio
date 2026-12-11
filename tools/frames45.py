# 試作 45：振り向く場面転換の途中のコマ（k を止めて撮る）→ shots/proto45/frames_<size>_<paper>.png（並べた 1 枚）と各コマ
# 専用の一時プロファイルのヘッドレス Chromium。python -X utf8 tools/frames45.py [sizes=pc1440,pc1920,sp390] [papers=a,b]
import sys, os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'pc1920', 'sp390']
PAPERS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['a', 'b']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto45')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
KS = [0, 0.1, 0.2, 0.26, 0.32, 0.38, 0.45, 0.55, 0.7, 1]

with sync_playwright() as p:
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        for paper in PAPERS:
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
            page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(2500)
            page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
              window.__lenis.scrollTo(y, { immediate: true }); }''')
            page.wait_for_timeout(1500)
            page.evaluate('window.__trip.setup()')
            shots = []
            for k in KS:
                page.evaluate(f'window.__trip.frame({k})')
                page.wait_for_timeout(120)
                f = f'{OUT}/f_{name}_{paper}_{int(k*100):03d}.png'
                page.screenshot(path=f)
                shots.append((k, f))
            # 並べる（5 列）
            tw = 360 if vw > vh else 160
            th = round(tw * vh / vw)
            cols = 5
            rows = (len(shots) + cols - 1) // cols
            sheet = Image.new('RGB', (cols * (tw + 8) + 8, rows * (th + 26) + 8), (240, 238, 232))
            d = ImageDraw.Draw(sheet)
            for i, (k, f) in enumerate(shots):
                im = Image.open(f).convert('RGB').resize((tw, th), Image.LANCZOS)
                x, y = 8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 26)
                sheet.paste(im, (x, y + 18))
                d.text((x, y + 2), f'k = {k:.2f}', fill=(40, 40, 40))
            sheet.save(f'{OUT}/frames_{name}_{paper}.png')
            for _, f in shots:
                os.remove(f)
            print(name, paper, 'errors:', errs[:5])
            ctx.close(); b.close()
