# 試作63（About の部屋 v8：サイドボードの窓側の端の鉢とポトスをしまい、そこへカメラ）の確認 → shots/proto63/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture63.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto63')
os.makedirs(OUT, exist_ok=True)


def run(p, name):
    mobile = c5.SIZES[name][2]
    W, H = c5.SIZES[name][:2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto('http://127.0.0.1:5210/about/', wait_until='commit')
    page.wait_for_function('window.__modal && window.__room', timeout=60000)
    # 高解像度の部屋の画が届くまで待つ
    page.wait_for_timeout(12000)
    page.screenshot(path=f'{OUT}/{name}_room.jpg', type='jpeg', quality=88)
    page.evaluate("window.__modal.open('values')")
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{name}_room_modal.jpg', type='jpeg', quality=88)
    page.evaluate("window.__modal.close({ instant: true })")
    page.wait_for_timeout(800)
    # 冒頭（ふだんの自分）まで読み進めた所：部屋が右の壁のサイドボードの方へ向く（みずさんのスクショ 109 と同じ見え方）
    page.evaluate("(() => { const el = document.querySelector('.ab-off'); const y = el.getBoundingClientRect().top + scrollY - innerHeight * 0.3; window.__lenis ? window.__lenis.scrollTo(y, { immediate: true }) : scrollTo(0, y); })()")
    page.wait_for_timeout(4000)
    page.screenshot(path=f'{OUT}/{name}_read.jpg', type='jpeg', quality=90)
    page.evaluate("window.__modal.open('career')")
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{name}_read_modal.jpg', type='jpeg', quality=90)
    page.evaluate("window.__modal.close({ instant: true })")
    page.wait_for_timeout(600)
    if not mobile:
        # 右の壁（サイドボード）の方を見る：マウスを右端へ
        page.mouse.move(W - 4, H * 0.62, steps=10)
        page.wait_for_timeout(4000)
        page.screenshot(path=f'{OUT}/{name}_look_right.jpg', type='jpeg', quality=90)
    print(name, 'errors', errs[:6], 'env', page.evaluate("performance.getEntriesByType('resource').map((e) => e.name).filter((n) => n.includes('room-blender')).map((n) => n.split('/').pop())"), flush=True)
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        try: run(p, name)
        except Exception as e: print('fail', name, e, flush=True)
