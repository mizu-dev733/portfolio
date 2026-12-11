# 試作 19：紙A のにじみの粒（1 つのシミの広がり）の大きさを測る
# 専用の一時プロファイルのヘッドレス Chromium。白い所に water.drop を 1 つ置き、広がりきった所で前後の差から直径を出す
# python -X utf8 tools/measure19.py [base_url]
import sys, os, json, io
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto19')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
# main.js で使っている代表の大きさ（画面の高さに対する割合）：筆の小 0.045・Works の縁 0.065・筆の大 0.1
RS = [0.045, 0.065, 0.1]


def gray(png):
    return np.asarray(Image.open(io.BytesIO(png)).convert('L'), dtype=np.float32)


res = {}
with sync_playwright() as p:
    for name, (vw, vh, mobile) in SIZES.items():
        b = p.chromium.launch(headless=True, args=ARGS)
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        out = {}
        for i, r in enumerate(RS):
            page.goto(BASE + '?paper=a&debug', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(5000)
            # ファーストビュー上の白い所（見出しより上）に、横に並べて置く
            x, y = vw * 0.6, vh * 0.2
            if mobile: x, y = vw * (0.5), vh * 0.17
            s0 = gray(page.screenshot())
            page.evaluate(f'window.__water.drop({x}, {y}, {r}, 1.1, 0.22)')
            page.wait_for_timeout(4500)
            s1 = gray(page.screenshot())
            d = s0 - s1
            m = d > 6
            # 置いた点につながっている所だけ（ほかの動きを拾わない）
            mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
            if mi.getpixel((int(x), int(y))) == 255:
                ImageDraw.floodfill(mi, (int(x), int(y)), 128)
                m = np.asarray(mi) == 128
            else:
                m = np.zeros_like(m)
            area = int(m.sum())
            if area:
                cols = np.where(m.any(0))[0]; rows = np.where(m.any(1))[0]
                w, h = int(cols[-1] - cols[0] + 1), int(rows[-1] - rows[0] + 1)
            else:
                w = h = 0
            deq = round(2 * (area / np.pi) ** 0.5, 1)
            out[str(r)] = {'d_equiv_px': deq, 'bbox_w': w, 'bbox_h': h}
            Image.fromarray(np.clip(255 - d * 6, 0, 255).astype(np.uint8)).save(f'{OUT}/_measure_{name}_a_{r}.png')
        res[name] = out
        print(name, json.dumps(out))
        b.close()
json.dump(res, open(f'{OUT}/measure_a.json', 'w'), indent=1)
