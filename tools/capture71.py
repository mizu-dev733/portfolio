# 試作71（紙の切り替えの丸い見本を本物の水滴・にじみに寄せる）の確認 → shots/proto71/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。
# 前（before）は /swatch/ の画の読み込みを止めて、今までの描き方（swatch.js の Canvas 2D）にした物。
# python -X utf8 tools/capture71.py
import os, subprocess
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(here, '..', 'shots', 'proto71')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11']
SIZES = {'pc1440': (1440, 900, False, 2), 'sp390': (390, 844, True, 3)}


def shot(p, name, paper, after):
    vw, vh, mob, dpr = SIZES[name]
    b = p.chromium.launch(headless=True, args=ARGS)
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, has_touch=mob, device_scale_factor=dpr)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    if not after: pg.route('**/swatch/*.webp', lambda r: r.abort())
    pg.goto(f'http://127.0.0.1:5210/?paper={paper}')
    pg.wait_for_timeout(9000)
    r = pg.evaluate("(() => { const b = document.querySelector('.ps-hero .ps-pair').getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; })()")
    clip = {'x': r[0] - 6, 'y': r[1] - 6, 'width': r[2] + 12, 'height': r[3] + 12}
    tag = 'after' if after else 'before'
    f = f'{OUT}/_{name}_{paper}_{tag}.png'
    pg.screenshot(path=f, clip=clip)
    extra = []
    if after and paper == 'a':
        # 押したとき（A のにじみが流れる途中）
        pg.locator('.ps-hero .ps-sw[data-paper="a"]').hover()
        pg.wait_for_timeout(500)
        f2 = f'{OUT}/_{name}_{paper}_play.png'; pg.screenshot(path=f2, clip=clip); extra.append(f2)
    print(name, paper, tag, [round(v) for v in r], errs[:3], flush=True)
    ctx.close(); b.close()
    return f, extra


with sync_playwright() as p:
    for name in SIZES:
        fs = []
        for paper in ('b', 'a'):
            for after in (False, True):
                f, extra = shot(p, name, paper, after)
                fs.append(f)
        # 前後を並べた拡大（上：前、下：後。左：紙B を選んだ所、右：紙A を選んだ所）
        k = 4 if SIZES[name][3] == 2 else 3
        inp = []
        for f in fs: inp += ['-i', f]
        flt = ''.join(f'[{i}:v]scale=iw*{k}:-1:flags=lanczos[s{i}];' for i in range(4))
        flt += '[s0][s2]hstack=2[top];[s1][s3]hstack=2[bot];[top][bot]vstack=2'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', flt, '-q:v', '2', f'{OUT}/{name}_before_after.jpg'], check=False)
        for f in fs: os.replace(f, f.replace('/_', '/raw_'))
