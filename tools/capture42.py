# 試作 42（Philosophy のセクション）の確認：専用の一時プロファイルのヘッドレス Chromium → shots/proto42/
# python -X utf8 tools/capture42.py
#  PC 1440・1920・スマホ 390 × 紙A・紙B で 3 項目を 1 つずつ（描き終わり）撮る。線が描かれる動画（1440・390 の紙A）と fps
import os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto42')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}

def go(page, sel, i, off=0.5):
    y = page.evaluate(f"(() => {{ const e = document.querySelectorAll('{sel}')[{i}]; const r = e.getBoundingClientRect(); return Math.max(0, r.top + scrollY + r.height / 2 - innerHeight * {off}); }})()")
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{immediate:true}}) : scrollTo(0,{y})')

def open_page(b, vw, vh, mob, paper, video=None):
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=1 if video else 2, is_mobile=mob, has_touch=mob)
    if video: kw['record_video_dir'] = video; kw['record_video_size'] = {'width': vw, 'height': vh}
    ctx = b.new_context(**kw)
    page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(1500)
    return ctx, page, errs

log = {}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for name, (vw, vh, mob) in SIZES.items():
        for paper in ('a', 'b'):
            ctx, page, errs = open_page(b, vw, vh, mob, paper)
            fps = []
            sel = '.ph-item' if not mob else '.ph-item'
            for i in range(3):
                go(page, sel, i)
                for _ in range(4):
                    page.wait_for_timeout(1000); fps.append(page.evaluate('window.__fps()'))
                page.wait_for_timeout(3500)
                page.screenshot(path=f'{OUT}/{name}_{paper}_{i + 1}.png')
            if mob:   # スマホは項目が 1 画面に収まらないので、絵の所でも撮る
                for i in range(3):
                    go(page, '.ph-art', i, 0.4); page.wait_for_timeout(1200)
                    page.screenshot(path=f'{OUT}/{name}_{paper}_{i + 1}_art.png')
            m = page.evaluate('''() => ({
              sw: [...document.querySelectorAll('.ph-art svg')].map(s => { const b = s.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height), getComputedStyle(s).getPropertyValue('--sw')]; }),
              keep: (window.__beadsObj && window.__beadsObj()) ? window.__beadsObj().keepEls.length : null,
              text: [...document.querySelectorAll('.ph-en, .ph-desc, .ph-no')].slice(0,3).map(e => getComputedStyle(e).fontSize) })''')
            m['fps_during_draw'] = fps; m['errors'] = errs
            log[f'{name}_{paper}'] = m
            ctx.close()
    # 動画：区画の頭から 3 項目へ順に止まりながら（描かれる様子）
    for name, (vw, vh, mob) in {'pc1440': SIZES['pc1440'], 'sp390': SIZES['sp390']}.items():
        for paper in ('a', 'b'):
            vd = os.path.join(OUT, '_v'); os.makedirs(vd, exist_ok=True)
            ctx, page, errs = open_page(b, vw, vh, mob, paper, video=vd)
            for i in range(3):
                go(page, '.ph-art' if mob else '.ph-item', i, 0.45)
                page.wait_for_timeout(8000)
            path = page.video.path()
            ctx.close()
            shutil.move(path, f'{OUT}/draw_{name}_{paper}.webm')
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
    b.close()
json.dump(log, open(f'{OUT}/measure.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
