# 試作73（トップのひとことの差し替え・作品名の下の一行を外す・守秘義務の一文）の確認 → shots/proto73/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture70.py と同じく capture55.py の道具を使う。
# python -X utf8 tools/capture73.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto73')
os.makedirs(OUT, exist_ok=True)
BASE = 'http://127.0.0.1:5210/'


def scroll_to(page, js_y, wait=1600):
    page.evaluate(f"(() => {{ const y = {js_y}; window.__lenis.scrollTo(y, {{ immediate: true }}); }})()")
    page.wait_for_timeout(wait)


def run(p, name):
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(BASE, wait_until='commit')
    c5.top_ready(page)
    # ひとこと
    scroll_to(page, "document.querySelector('.intro').getBoundingClientRect().top + scrollY - innerHeight * 0.12", 2200)
    page.screenshot(path=f'{OUT}/{name}_intro.jpg', type='jpeg', quality=88)
    # 作品：pin の中で 1 作品ずつ
    for i, t in enumerate(['jinko', 'lab', 'portfolio']):
        scroll_to(page, f"(() => {{ const w = document.getElementById('works'); const top = w.getBoundingClientRect().top + scrollY; return top + (w.offsetHeight - innerHeight) * {i / 2:.3f}; }})()", 2600)
        page.screenshot(path=f'{OUT}/{name}_works_{i + 1}_{t}.jpg', type='jpeg', quality=85)
    # Client work の頭（守秘義務の一文）
    scroll_to(page, "document.getElementById('record').getBoundingClientRect().top + scrollY - 40", 1800)
    page.screenshot(path=f'{OUT}/{name}_record.jpg', type='jpeg', quality=85)
    print(name, 'errors', errs[:6], flush=True)
    ctx.close(); b.close()
    # About の 1 画面目
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(BASE + 'about/', wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    page.wait_for_timeout(6500)
    page.screenshot(path=f'{OUT}/{name}_about_0room.jpg', type='jpeg', quality=85)
    print(name, 'about title', page.title(), 'errors', errs[:6], flush=True)
    ctx.close(); b.close()
    # JS なし（トップ）
    b2 = p.chromium.launch(headless=True, args=c5.ARGS)
    vw, vh, mob = c5.SIZES[name]
    ctx2 = b2.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
    pg = ctx2.new_page(); pg.goto(BASE); pg.wait_for_timeout(1500)
    pg.screenshot(path=f'{OUT}/{name}_nojs.jpg', type='jpeg', quality=70, full_page=True)
    ctx2.close(); b2.close()


with sync_playwright() as p:
    for name in SEL:
        try: run(p, name)
        except Exception as e: print('fail', name, e, flush=True)
