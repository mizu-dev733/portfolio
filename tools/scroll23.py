# 試作 23：紙B のスクロール中の滴（1 画面あたりの数・画面内の上限）を動画と数で確かめる → shots/proto23/
# python -X utf8 tools/scroll23.py [base_url]
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto23')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
log = {}
with sync_playwright() as p:
    for name, (vw, vh, mob) in SIZES.items():
        tmp = os.path.join(OUT, f'_vid_{name}'); os.makedirs(tmp, exist_ok=True)
        b = p.chromium.launch(headless=True, args=ARGS, ignore_default_args=['--hide-scrollbars'])
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mob, has_touch=mob,
                            record_video_dir=tmp, record_video_size={'width': vw, 'height': vh})
        page = ctx.new_page()
        page.goto(BASE + '?paper=b&motion=on&debug', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(2500)
        page.evaluate("""() => { window.__sc = { made: 0, maxOn: 0, y0: scrollY };
          const B = window.__beadsObj(); const add = B.add.bind(B);
          B.add = (...a) => { const r = add(...a); setTimeout(() => { if (r.fromScroll) window.__sc.made++; }); return r; };
          const tick = () => { const t = scrollY, h = innerHeight;
            const n = B.list.filter((q) => q.fromScroll && !q.die && q.y + q.r > t && q.y - q.r < t + h).length;
            window.__sc.maxOn = Math.max(window.__sc.maxOn, n); requestAnimationFrame(tick); }; tick(); }""")
        page.mouse.move(vw * 0.5, vh * 0.5)
        dist = 0; samples = []
        # 下へ約 6 画面ぶん（ゆっくり・速くを混ぜる）
        for i in range(120):
            d = 50 if i % 40 < 25 else 110
            if mob: page.evaluate(f'window.__lenis ? window.__lenis.scrollTo(scrollY + {d}) : scrollBy(0, {d})')
            else: page.mouse.wheel(0, d)
            page.wait_for_timeout(45)
            if i % 20 == 19: samples.append(page.evaluate('({ y: scrollY, on: window.__beadsObj().list.filter((q) => q.fromScroll && !q.die && q.y + q.r > scrollY && q.y - q.r < scrollY + innerHeight).length })'))
        page.wait_for_timeout(1500)
        sc = page.evaluate('({ ...window.__sc, y1: scrollY, h: innerHeight, fps: window.__fps() })')
        screens = (sc['y1'] - sc['y0']) / sc['h']
        sc['screens'] = round(screens, 2); sc['per_screen'] = round(sc['made'] / max(screens, 0.01), 2); sc['samples'] = samples
        log[name] = sc
        vpath = page.video.path(); ctx.close(); b.close()
        shutil.move(vpath, os.path.join(OUT, f'scroll_{name}_b.webm')); shutil.rmtree(tmp, ignore_errors=True)
json.dump(log, open(os.path.join(OUT, 'scroll.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
