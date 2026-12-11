# 試作 45：About の部屋の画質（2K → 高解像度の段階読み込み）の前後比較 → shots/proto45/hires/
# before_<size>_fv.png は差し替え前（2K・ぼかし lod 1.4・暗さ 0.6）の About 1 画面目（capture45.py で撮ったもの）。
# ここでは After（高解像度に差し替わった後）を撮り、同じ所を等倍で切り出して左右に並べる。
# python -X utf8 tools/hires45.py [sizes=pc1440,pc1920,sp390]
import sys, os, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'pc1920', 'sp390']
BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto45', 'hires')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
log = {}
with sync_playwright() as p:
    for name in SEL:
        vw, vh, mobile = SIZES[name]
        b = p.chromium.launch(headless=True, args=ARGS)
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        page.goto(BASE + 'about/?debug', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
        page.wait_for_timeout(300)
        page.screenshot(path=f'{OUT}/after_{name}_lowfirst.png')   # 2K で描き始めた所
        hi = page.evaluate('() => window.__room.hiP')
        page.wait_for_timeout(1800)
        page.screenshot(path=f'{OUT}/after_{name}_fv.png')
        log[name] = hi
        ctx.close(); b.close()
        # 前後の拡大（窓のあたり：画面の中ほど右上。等倍＝CSS px × 2）
        bf = Image.open(f'{OUT}/before_{name}_fv.png').convert('RGB')
        af = Image.open(f'{OUT}/after_{name}_fv.png').convert('RGB')
        bf = bf.resize(af.size, Image.LANCZOS) if bf.size != af.size else bf
        W, H = af.size
        cw, ch = (min(700, W // 2), min(520, H // 2)) if not mobile else (W // 2, H // 3)
        x0, y0 = int(W * (0.42 if not mobile else 0.3)), int(H * 0.18)
        box = (x0, y0, x0 + cw, y0 + ch)
        sheet = Image.new('RGB', (cw * 2 + 30, ch + 40), (240, 238, 232))
        sheet.paste(bf.crop(box), (10, 30))
        sheet.paste(af.crop(box), (cw + 20, 30))
        d = ImageDraw.Draw(sheet)
        d.text((10, 8), 'before: 2K (2048x1024), blur lod 1.4, dim 0.6', fill=(30, 30, 30))
        d.text((cw + 20, 8), f'after: {hi and hi["url"]} ({hi and hi["w"]}px), blur lod -1.5, dim 0.74', fill=(30, 30, 30))
        sheet.save(f'{OUT}/compare_{name}.png')
        print(name, hi)
json.dump(log, open(f'{OUT}/hires.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
