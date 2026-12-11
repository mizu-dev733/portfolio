# 試作46（追加）：紙の切り替えの円の拡大（FV の 2 つの円）→ shots/proto46/swatch_<label>_<size>.png
# 専用の一時プロファイルのヘッドレス Chromium。python -X utf8 tools/swatch46.py <label>   （compare で 3 つを並べる：python -X utf8 tools/swatch46.py compare）
import sys, os, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

LABEL = sys.argv[1] if len(sys.argv) > 1 else 'now'
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto46')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
Z = 4   # 拡大（device_scale_factor 2 × 2）

if LABEL == 'compare':
    for name in SIZES:
        rows = [(l, Image.open(f'{OUT}/swatch_{l}_{name}.png')) for l in ('now', 'after', 'p28') if os.path.exists(f'{OUT}/swatch_{l}_{name}.png')]
        W = max(i.width for _, i in rows) + 190
        H = sum(i.height for _, i in rows)
        c = Image.new('RGB', (W, H), (250, 250, 248))
        d = ImageDraw.Draw(c)
        try:
            ft = ImageFont.load_default(size=22)
        except Exception:
            ft = None
        y = 0
        names = {'now': 'now (proto39)', 'after': 'after (proto46)', 'p28': 'proto28'}
        for l, i in rows:
            c.paste(i, (190, y)); d.text((12, y + i.height // 2 - 6), names[l], fill=(40, 40, 40), font=ft); y += i.height
        c.save(f'{OUT}/swatch_compare_{name}.png')
    sys.exit()

log = {}
with sync_playwright() as p:
    for name, (vw, vh, mobile) in SIZES.items():
        b = p.chromium.launch(headless=True, args=ARGS)
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
        reqs = []
        page.on('request', lambda r: reqs.append(r.url.split('/')[-1]))
        page.goto(BASE + '?paper=a', wait_until='load')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(2500)
        bb = page.locator('.ps-hero').bounding_box()
        clip = {'x': bb['x'] - 6, 'y': bb['y'] - 6, 'width': bb['width'] + 12, 'height': bb['height'] + 12}
        shots = []
        for k, wait in enumerate((0, 1800, 1800)):
            page.wait_for_timeout(wait)
            f = f'{OUT}/_sw_{k}.png'
            page.screenshot(path=f, clip=clip)
            shots.append(Image.open(f))
        # なでる（紙A の円の上を横切る）
        sw = page.locator('.ps-hero .ps-sw[data-paper="a"]').bounding_box()
        if not mobile:
            for i in range(12):
                page.mouse.move(sw['x'] + sw['width'] * (0.15 + i * 0.06), sw['y'] + sw['height'] * (0.3 + i * 0.03))
                page.wait_for_timeout(40)
            page.wait_for_timeout(300)
            f = f'{OUT}/_sw_3.png'; page.screenshot(path=f, clip=clip); shots.append(Image.open(f))
        gl = page.evaluate('() => document.querySelectorAll("canvas").length')
        w = sum(i.width for i in shots) * 2 + 8 * len(shots)
        c = Image.new('RGB', (w, shots[0].height * 2), (250, 250, 248))
        x = 0
        for i in shots:
            c.paste(i.resize((i.width * 2, i.height * 2), Image.LANCZOS), (x, 0)); x += i.width * 2 + 8
        c.save(f'{OUT}/swatch_{LABEL}_{name}.png')
        for k in range(len(shots)):
            os.remove(f'{OUT}/_sw_{k}.png')
        log[name] = {'canvases': gl, 'env_requests': [r for r in reqs if 'env' in r or 'room' in r or 'studio' in r.lower()], 'errors': errs[:5]}
        b.close()
print(LABEL, json.dumps(log, ensure_ascii=False))
