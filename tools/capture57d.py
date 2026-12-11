# 試作57：About の部屋の色温度の前後比較 → shots/proto57/room_<tag>_<size>.png（1 画面目、目印が出きったあと）と、章のモーダル（Career）
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture57d.py <tag> [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
TAG = sys.argv[1]
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto57')
with sync_playwright() as p:
    for name in SEL:
        mobile = c5.SIZES[name][2]
        b, ctx, page, errs = c5.ctx_for(p, name)
        page.goto('http://127.0.0.1:5210/?paper=a', wait_until='commit'); c5.top_ready(page); c5.to_more(page)
        c5.click(page, '.intro-more', mobile); c5.about_ready(page)
        page.wait_for_timeout(4500)   # 8K に替わるまで（PC）
        page.screenshot(path=f'{OUT}/room_{TAG}_{name}.png')
        page.evaluate("document.querySelector('.ab-intro').scrollIntoView({block: 'center'})"); page.wait_for_timeout(1800)
        page.screenshot(path=f'{OUT}/room_{TAG}_{name}_intro.png')
        print(name, errs[:3], flush=True)
        ctx.close(); b.close()
