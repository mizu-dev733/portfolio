# 試作77（Works の Portfolio の概要を差し替え。About の技術は Lenis なしの確認。フッターの Index を About・Lab だけに）→ shots/proto77/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う（capture76.py と同じ読み込み方）。
# python -X utf8 tools/capture77.py [sizes=pc1440,sp390]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto77')
os.makedirs(OUT, exist_ok=True)
TOP = 'http://127.0.0.1:5210/'
URL = 'http://127.0.0.1:5210/about/'


def works(p, name):
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(TOP, wait_until='commit')
    c5.top_ready(page)
    page.wait_for_timeout(2000)
    page.evaluate('window.__lenis.scrollTo(document.querySelector("#works").getBoundingClientRect().top + scrollY + innerHeight * 2.3, { duration: 1.4 })')
    page.wait_for_timeout(4000)
    page.screenshot(path=f'{OUT}/{name}_works_portfolio.jpg', type='jpeg', quality=85)
    t = page.evaluate("[document.querySelector('.work-title').textContent.trim(), document.querySelector('[data-f=note]').textContent.trim(), document.querySelector('[data-f=tech]').textContent.trim()]")
    print(name, 'works', t, errs[:4], flush=True)
    ctx.close(); b.close()


def skills(p, name):
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    page.wait_for_timeout(5000)
    page.locator('.ab-obj[data-sec=skills]').click(force=True)
    page.wait_for_timeout(1400)
    page.screenshot(path=f'{OUT}/{name}_skills.jpg', type='jpeg', quality=88)
    t = page.evaluate("[...document.querySelectorAll('.ab-dlg-body .ab-sk li')].map(li => li.textContent.trim())")
    print(name, 'skills', t, errs[:4], flush=True)
    ctx.close(); b.close()


def foot(p, name):
    # トップと About のフッター（JS あり・なし）
    for url, tag in ((TOP, 'top'), (URL, 'about')):
        b, ctx, page, errs = c5.ctx_for(p, name)
        page.goto(url, wait_until='commit')
        if tag == 'top': c5.top_ready(page)
        else: page.wait_for_function('window.__modal && window.__room', timeout=60000)
        page.wait_for_timeout(2500)
        page.evaluate('window.__lenis ? window.__lenis.scrollTo(document.documentElement.scrollHeight, { immediate: true }) : scrollTo(0, document.documentElement.scrollHeight)')
        page.wait_for_timeout(3000)
        page.screenshot(path=f'{OUT}/{name}_foot_{tag}.jpg', type='jpeg', quality=85)
        t = page.evaluate("[...document.querySelectorAll('.cf-list a')].map(a => a.textContent.trim() + ' ' + a.getAttribute('href') + ' ' + (a.target||''))")
        print(name, 'foot', tag, t, errs[:4], flush=True)
        ctx.close(); b.close()
        b2 = p.chromium.launch(headless=True, args=c5.ARGS)
        vw, vh, mob = c5.SIZES[name]
        ctx2 = b2.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
        pg = ctx2.new_page(); pg.goto(url); pg.wait_for_timeout(1500)
        pg.evaluate('scrollTo(0, document.documentElement.scrollHeight)'); pg.wait_for_timeout(500)
        pg.screenshot(path=f'{OUT}/{name}_foot_{tag}_nojs.jpg', type='jpeg', quality=80)
        ctx2.close(); b2.close()


with sync_playwright() as p:
    for name in SEL:
        for f in (works, skills, foot):
            try: f(p, name)
            except Exception as e: print('fail', f.__name__, name, e, flush=True)
