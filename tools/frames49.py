# 試作 49：滴に入る転換の途中のコマを止めて並べる（?debug の window.__trip）
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto49/frames_<size>_<paper>.png
# python -X utf8 tools/frames49.py [sizes=pc1440,pc1920,sp390] [papers=a,b]
import sys, os, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'pc1920', 'sp390']
PAPERS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['a', 'b']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto49')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
KS = [0, 0.1, 0.2, 0.3, 0.4, 0.47, 0.55, 0.65, 0.75, 0.85, 0.93, 1]

with sync_playwright() as p:
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        for paper in PAPERS:
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page(); errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
            page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(2500)
            page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
              window.__lenis.scrollTo(y, { immediate: true }); }''')
            page.wait_for_timeout(1500)
            bb = page.locator('.intro-more').bounding_box()
            info = page.evaluate(f'window.__trip.setup({bb["x"] + 12}, {bb["y"] - 40})')
            shots = []
            for k in KS:
                page.evaluate(f'window.__trip.frame({k})')
                page.wait_for_timeout(250)
                path = f'{OUT}/_f_{name}_{paper}_{k}.png'
                page.screenshot(path=path)
                shots.append(path)
            print(name, paper, info, errs[:5])
            ctx.close(); b.close()
            # 並べる（4 列）
            cols = 4; tw = 480 if not mobile else 195; th = round(tw * vh / vw)
            rows = (len(shots) + cols - 1) // cols
            sheet = Image.new('RGB', (cols * tw + (cols + 1) * 8, rows * (th + 26) + 8), (20, 20, 20))
            d = ImageDraw.Draw(sheet)
            for i, (k, sp) in enumerate(zip(KS, shots)):
                im = Image.open(sp).convert('RGB').resize((tw, th), Image.LANCZOS)
                x = 8 + (i % cols) * (tw + 8); y = 8 + (i // cols) * (th + 26)
                sheet.paste(im, (x, y + 18)); d.text((x, y + 2), f'k = {k}', fill=(230, 230, 230))
                os.remove(sp)
            sheet.save(f'{OUT}/frames_{name}_{paper}.png')
