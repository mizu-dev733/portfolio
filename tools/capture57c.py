# 試作57：紙B の水滴の色（映り込みの暖色）の前後比較 → shots/proto57/drop_<tag>_<size>_<top|contact>.png
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture57c.py <tag> [sizes=pc1440,sp390]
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
        b, ctx, page, errs = c5.ctx_for(p, name)
        page.goto('http://127.0.0.1:5210/?paper=b', wait_until='commit'); c5.top_ready(page)
        page.wait_for_timeout(2500)
        page.screenshot(path=f'{OUT}/drop_{TAG}_{name}_top.png')
        c5.to_foot(page); page.wait_for_timeout(3000)
        page.evaluate("document.getElementById('contact-word').scrollIntoView({block: 'center'})"); page.wait_for_timeout(3000)
        page.screenshot(path=f'{OUT}/drop_{TAG}_{name}_contact.png')
        print(name, errs[:3], flush=True)
        ctx.close(); b.close()
