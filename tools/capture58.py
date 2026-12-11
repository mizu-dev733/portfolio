# 試作58：トップの中身（About・Works の新しい 1 本・Client work の末尾・Contact）の確認 → shots/proto58/
#   と、Works の「Portfolio」の画（public/works/portfolio.jpg、1600×1000。紙B の水滴と文字の屈折）。
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture58.py [parts=thumb,shots] [sizes=pc1440,sp390]
import sys, os, types, json
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
from PIL import Image
PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['shots']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto58')
os.makedirs(OUT, exist_ok=True)
c5.SIZES['thumb'] = (1600, 1000, False)
log = {}


def scroll_to(page, sel, at=0.35):
    page.evaluate(f'''() => {{ const a = document.querySelector('{sel}'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * {at};
      window.__lenis.scrollTo(y, {{ immediate: true }}); }}''')


with sync_playwright() as p:
    if 'thumb' in PARTS:
        b, ctx, page, errs = c5.ctx_for(p, 'thumb')
        page.goto('http://127.0.0.1:5210/?paper=b', wait_until='commit'); c5.top_ready(page)
        page.wait_for_timeout(3000)
        png = os.path.join(OUT, 'portfolio_thumb_src.png')
        page.screenshot(path=png)
        dst = os.path.join(here, '..', 'public', 'works', 'portfolio.jpg')
        assert not os.path.exists(dst), dst
        Image.open(png).convert('RGB').save(dst, quality=86, optimize=True)
        print('thumb', os.path.getsize(dst), errs[:3], flush=True)
        ctx.close(); b.close()
    if 'shots' in PARTS:
        for name in SEL:
            mobile = c5.SIZES[name][2]
            b, ctx, page, errs = c5.ctx_for(p, name)
            page.goto('http://127.0.0.1:5210/?paper=a', wait_until='commit'); c5.top_ready(page)
            scroll_to(page, '.intro-no', 0.3); page.wait_for_timeout(1800)
            page.screenshot(path=f'{OUT}/about_{name}.png')
            # Works：3 本目（Portfolio）まで進める
            page.evaluate('''() => { const w = document.getElementById('works'); const y = w.getBoundingClientRect().top + scrollY + (w.offsetHeight - innerHeight) * 0.999;
              window.__lenis.scrollTo(y, { immediate: true }); }'''); page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/works3_{name}.png')
            st = page.evaluate("(() => { const a = document.getElementById('work-link'), h = document.getElementById('wf-hit'); return {link: a.getAttribute('href'), target: a.target, room: a.classList.contains('is-room'), hit: h.getAttribute('href'), hitTarget: h.target}; })()")
            scroll_to(page, '.record-more', 0.75); page.wait_for_timeout(1800)
            page.screenshot(path=f'{OUT}/record_end_{name}.png')
            scroll_to(page, '.record-head', 0.2); page.wait_for_timeout(1500)
            page.screenshot(path=f'{OUT}/record_head_{name}.png')
            c5.to_foot(page); page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/contact_{name}.png')
            # Portfolio を押すと About へ（swup・新しいタブではない）
            page.evaluate('''() => { const w = document.getElementById('works'); const y = w.getBoundingClientRect().top + scrollY + (w.offsetHeight - innerHeight) * 0.999;
              window.__lenis.scrollTo(y, { immediate: true }); }'''); page.wait_for_timeout(2000)
            n0 = len(ctx.pages)
            c5.click(page, '#work-link', mobile)
            page.wait_for_function("location.pathname === '/about/'", timeout=20000); page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/works3_to_about_{name}.png')
            st['after'] = {'path': page.evaluate('location.pathname'), 'newTabs': len(ctx.pages) - n0}
            log[name] = {'link': st, 'errors': errs[:8]}
            print(name, json.dumps(st, ensure_ascii=False), errs[:3], flush=True)
            ctx.close(); b.close()
json.dump(log, open(os.path.join(OUT, 'log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
