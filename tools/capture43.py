# 試作 43（Philosophy のセクションを消す＝試作42 を revert）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto43/
# python -X utf8 tools/capture43.py
#  1440・390 × 紙A・紙B で About→Works のつなぎ・Works・Contact を撮り、
#  並び・避ける四角・ナビ（フッターの Works）・紙の切り替えを数字で残す
import os, json
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto43')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}
ORDER = '''() => ({
  sections: [...document.querySelectorAll('main > section, body > section')].map(s => s.id || s.className),
  philosophy: !!document.querySelector('#philosophy, .philo'),
  afterIntro: (document.querySelector('.intro').nextElementSibling || {}).id || null,
  gap: Math.round(document.querySelector('#works').getBoundingClientRect().top - document.querySelector('.intro').getBoundingClientRect().bottom),
})'''
KEEP = '''() => { const B = window.__beadsObj && window.__beadsObj(); return B ? B.keep.map(k => [k.left, k.top, k.right, k.bottom].map(Math.round)) : null; }'''

def scroll(page, js):
    y = page.evaluate(js)
    page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{immediate:true}}) : scrollTo(0,{y})')

log = {}
with sync_playwright() as p:
    for name, (vw, vh, mob) in SIZES.items():
        for paper in ('a', 'b'):
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, is_mobile=mob, has_touch=mob)
            page = ctx.new_page(); errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.goto(BASE + f'?paper={paper}&debug', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(1500)
            m = page.evaluate(ORDER)
            page.screenshot(path=f'{OUT}/{name}_{paper}_1hero.png')
            # About の終わりが画面の真ん中に来る位置：下に Works が続くか
            scroll(page, "document.querySelector('.intro').offsetTop + document.querySelector('.intro').offsetHeight - innerHeight / 2")
            page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/{name}_{paper}_2about-works.png')
            m['keepAbout'] = page.evaluate(KEEP)
            scroll(page, "document.querySelector('#works').offsetTop")
            page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/{name}_{paper}_3works.png')
            scroll(page, "document.querySelector('#contact').offsetTop + document.querySelector('#contact').offsetHeight - innerHeight")
            page.wait_for_timeout(4000)
            page.screenshot(path=f'{OUT}/{name}_{paper}_4contact.png')
            m['keepContact'] = page.evaluate(KEEP)
            # ナビ：フッターの Works を押すと Works の頭へ
            page.click('a[href="#works"]')
            page.wait_for_timeout(3000)
            m['navWorks'] = page.evaluate("[Math.round(scrollY), document.querySelector('#works').offsetTop]")
            page.screenshot(path=f'{OUT}/{name}_{paper}_5nav-works.png')
            # 紙の切り替え：フッターの反対の紙を押す
            other = 'b' if paper == 'a' else 'a'
            scroll(page, "document.querySelector('#contact').offsetTop + document.querySelector('#contact').offsetHeight - innerHeight")
            page.wait_for_timeout(1500)
            page.click(f'.ps-foot .ps-sw[data-paper="{other}"]')
            page.wait_for_timeout(4000)
            m['switchedTo'] = page.evaluate("document.querySelector('.ps-foot .ps-sw[aria-pressed=\"true\"]').dataset.paper")
            page.screenshot(path=f'{OUT}/{name}_{paper}_6switch-{other}.png')
            m['errors'] = errs
            log[f'{name}_{paper}'] = m
            ctx.close(); b.close()
json.dump(log, open(f'{OUT}/measure.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
