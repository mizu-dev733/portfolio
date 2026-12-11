# 試作59：章のモーダル（3 章・日本語の見出し）→ shots/proto59/modal_<size>_<id>.png
import sys, os, types, json
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
OUT = os.path.join(here, '..', 'shots', 'proto59')
with sync_playwright() as p:
    for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']):
        mobile = c5.SIZES[name][2]
        b, ctx, page, errs = c5.ctx_for(p, name)
        page.goto('http://127.0.0.1:5210/about/', wait_until='commit')
        page.wait_for_function("window.__load && window.__load.ready && !document.documentElement.classList.contains('ab-wait')", timeout=60000)
        page.wait_for_timeout(4000)
        for sec in ('career', 'skills', 'growth'):
            c5.click(page, f'.ab-obj[data-sec={sec}]', mobile); page.wait_for_timeout(1200)
            st = page.evaluate("({n: document.querySelector('.ab-dlg-n').textContent, h: document.querySelector('.ab-dlg-body .ab-h').textContent, prev: document.querySelector('.ab-dlg-prev').textContent, next: document.querySelector('.ab-dlg-next').textContent})")
            page.screenshot(path=f'{OUT}/modal_{name}_{sec}.png'); print(name, sec, json.dumps(st, ensure_ascii=False), flush=True)
            page.keyboard.press('Escape'); page.wait_for_timeout(900)
        print(errs[:3]); ctx.close(); b.close()
