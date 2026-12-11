# 試作59：About（章の名前・線を外した 1 画面目、部屋 v7 のサイドボードとカメラ、新しい目印、フッター）・トップ（紙B が標準）・Works の Portfolio の見せ方 3 案・fps → shots/proto59/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture59.py [parts=about,top,works,thumb,perf] [sizes=pc1440,sp390]
import sys, os, types, json
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['about', 'top', 'works']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
OUT = os.path.join(here, '..', 'shots', 'proto59')
os.makedirs(OUT, exist_ok=True)
c5.OUT = OUT; c5.TAG = 'p59'
c5.SIZES['thumb'] = (1600, 1000, False)
log = {}
URL = 'http://127.0.0.1:5210/'


def to_works3(page):
    page.evaluate('''() => { const w = document.getElementById('works'); const y = w.getBoundingClientRect().top + scrollY + (w.offsetHeight - innerHeight) * 0.999;
      window.__lenis.scrollTo(y, { immediate: true }); }'''); page.wait_for_timeout(2600)


def ab_scroll(page, k):
    page.evaluate(f'''() => {{ const h = document.documentElement.scrollHeight - innerHeight; (window.__lenis || window).scrollTo ? null : 0;
      if (window.__lenis) window.__lenis.scrollTo(h * {k}, {{ immediate: true }}); else scrollTo(0, h * {k}); }}''')
    page.wait_for_timeout(2200)


with sync_playwright() as p:
    for name in SEL:
        mobile = c5.SIZES[name][2]
        if 'about' in PARTS:
            b, ctx, page, errs = c5.ctx_for(p, name)
            page.goto(URL + 'about/', wait_until='commit')
            page.wait_for_function("window.__load && window.__load.ready && !document.documentElement.classList.contains('ab-wait')", timeout=60000)
            page.wait_for_timeout(5000)
            page.screenshot(path=f'{OUT}/about_{name}.png')
            st = page.evaluate('''() => ({ toc: (() => { const t = document.querySelector('.ab-toc'); return t && { hidden: t.hidden, w: t.getBoundingClientRect().width }; })(),
              line: !!document.querySelector('.ab-line'),
              objs: [...document.querySelectorAll('.ab-obj')].map((b) => ({ sec: b.dataset.sec, href: b.getAttribute('href'), x: Math.round(parseFloat(b.style.getPropertyValue('--x'))), y: Math.round(parseFloat(b.style.getPropertyValue('--y'))), edge: b.classList.contains('is-edge') })) })''')
            # Tab の順（最初の 7 つ）
            tabs = []
            for _ in range(7):
                page.keyboard.press('Tab'); page.wait_for_timeout(120)
                tabs.append(page.evaluate("(() => { const a = document.activeElement; return (a.getAttribute('aria-label') || a.textContent || '').trim().slice(0, 30); })()"))
            st['tabs'] = tabs
            page.keyboard.press('Escape'); page.mouse.click(5, 5) if not mobile else None
            # スクロールして右のサイドボードが見える所（部屋が少し回る）と、下のフッター
            for k in (0.35, 0.55, 0.75):
                ab_scroll(page, k); page.screenshot(path=f'{OUT}/about_scroll{int(k * 100)}_{name}.png')
            ab_scroll(page, 1.0); page.wait_for_timeout(800)
            page.screenshot(path=f'{OUT}/about_foot_{name}.png')
            # フッターの文字の色（コントラストの目安）
            st['foot'] = page.evaluate('''() => [...document.querySelectorAll('.ab-foot :is(.cf-h, .cf-name a, .cf-mail, .cf-list a, .cf-copy)')].map((e) => [e.textContent.trim().slice(0, 14), getComputedStyle(e).color])''')
            log[f'about_{name}'] = {'st': st, 'errors': errs[:8]}
            print(name, json.dumps(st, ensure_ascii=False)[:1500], errs[:3], flush=True)
            ctx.close(); b.close()
        if 'top' in PARTS:
            b, ctx, page, errs = c5.ctx_for(p, name)
            page.goto(URL, wait_until='commit'); page.wait_for_timeout(700)
            page.screenshot(path=f'{OUT}/top_loader_{name}.png')
            c5.top_ready(page)
            page.screenshot(path=f'{OUT}/top_{name}.png')
            st = page.evaluate("({ b: document.documentElement.classList.contains('paper-b'), sw: [...document.querySelectorAll('.ps-sw')].slice(0, 2).map((x) => x.dataset.paper + ':' + x.getAttribute('aria-pressed')) })")
            log[f'top_{name}'] = {'st': st, 'errors': errs[:8]}
            print(name, 'top', st, errs[:3], flush=True)
            ctx.close(); b.close()
        if 'works' in PARTS:
            for v in os.environ.get('WVARS', 'now').split(','):
                b, ctx, page, errs = c5.ctx_for(p, name)
                img = os.environ.get(f'WIMG_{v}')
                if img:
                    page.route('**/works/portfolio.jpg', lambda r, *_a, f=img: r.fulfill(path=f, content_type='image/jpeg'))
                cls = os.environ.get(f'WCLS_{v}', '')
                page.goto(URL, wait_until='commit'); c5.top_ready(page)
                if cls: page.evaluate(f"document.documentElement.classList.add(...'{cls}'.split(' '))")
                to_works3(page)
                page.screenshot(path=f'{OUT}/works3_{v}_{name}.png')
                if v == os.environ.get('WALL', ''):
                    for i, k in enumerate((0.05, 0.5)):
                        page.evaluate(f'''() => {{ const w = document.getElementById('works'); const y = w.getBoundingClientRect().top + scrollY + (w.offsetHeight - innerHeight) * {k};
                          window.__lenis.scrollTo(y, {{ immediate: true }}); }}'''); page.wait_for_timeout(2600)
                        page.screenshot(path=f'{OUT}/works{i + 1}_{v}_{name}.png')
                print(name, 'works', v, errs[:3], flush=True)
                ctx.close(); b.close()
        if 'perf' in PARTS:
            for paper in os.environ.get('PAPERS', 'a').split(','):
                c5.perf(p, name, paper)
    if 'thumb' in PARTS:
        # Works の Portfolio の画の元：About の 1 画面目（目印は隠す）
        b, ctx, page, errs = c5.ctx_for(p, 'thumb')
        page.goto(URL + 'about/', wait_until='commit')
        page.wait_for_function("window.__load && window.__load.ready && !document.documentElement.classList.contains('ab-wait')", timeout=60000)
        page.wait_for_timeout(6000)
        page.add_style_tag(content='.ab-objs, .ab-cur { display: none !important; }')
        page.wait_for_timeout(300)
        page.screenshot(path=f'{OUT}/thumb_about_src.png')
        print('thumb', errs[:3], flush=True)
        ctx.close(); b.close()
perf = {k: v for k, v in c5.log.items() if k.startswith('perf_')} if hasattr(c5, 'log') else {}
for k, v in perf.items():
    log[k] = {'rounds': [{'i': r['i'], 'stats': r['stats']} for r in v['rounds']], 'errors': v['errors']}
prev = {}
lp = os.path.join(OUT, 'log.json')
if os.path.exists(lp):
    prev = json.load(open(lp, encoding='utf-8'))
prev.update(log)
json.dump(prev, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
