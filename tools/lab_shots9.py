# Works の大きな枠用に Lab のトップと Watercolor を撮る（専用の一時プロファイルのヘッドレス、PC 1600×1000）→ public/works/
# python -X utf8 tools/lab_shots9.py
import os, math
from playwright.sync_api import sync_playwright
OUT = os.path.join(os.path.dirname(__file__), '..', 'public', 'works')
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11']
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    pg = b.new_page(viewport={'width': 1600, 'height': 1000})
    pg.goto('https://lab-2fs.pages.dev/', wait_until='networkidle'); pg.wait_for_timeout(3000)
    pg.screenshot(path=f'{OUT}/lab-index.jpg', quality=88, type='jpeg')
    info = pg.evaluate("""()=>({title:document.title, scripts:[...document.scripts].map(s=>s.src).filter(Boolean),
      text:document.body.innerText.slice(0,600), h:document.documentElement.scrollHeight})""")
    print(info)
    pg.goto('https://lab-2fs.pages.dev/watercolor/', wait_until='networkidle'); pg.wait_for_timeout(3000)
    pg.screenshot(path=f'{OUT}/_watercolor_idle.jpg', quality=88, type='jpeg')
    # なでると塗られる：何本か筆跡を入れてから撮る
    for s in range(4):
        cx, cy = 400 + s * 260, 380 + (s % 2) * 200
        pg.mouse.move(cx, cy)
        for i in range(50):
            a = i / 50 * math.pi * 1.6
            pg.mouse.move(cx + i * 6, cy + math.sin(a) * 120)
            pg.wait_for_timeout(16)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=f'{OUT}/watercolor.jpg', quality=88, type='jpeg')
    info = pg.evaluate("""()=>({title:document.title, scripts:[...document.scripts].map(s=>s.src).filter(Boolean),
      text:document.body.innerText.slice(0,400)})""")
    print(info)
    b.close()
