# 試作 30（本文の文字を Okada さんの大きさに）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto30/<tag>_<size>_<section>.png と fonts_<tag>.json
# python -X utf8 tools/capture30.py <tag: before|after> [base_url]
import sys, os, json
from playwright.sync_api import sync_playwright

TAG = sys.argv[1] if len(sys.argv) > 1 else 'after'
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto30')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
SEL = {
    'About 本文': '.intro-text', 'About ラベル': '.intro-no',
    'Works 作品名': '.work-title', 'Works 説明 dd': '.specs dd', 'Works dt ラベル': '.specs dt', 'Works View↗(meta)': '.work-link',
    'Client 説明': '.record-text', 'Client 表 案件名 th': '.record-table tbody th', 'Client 表 td': '.record-table tbody td',
    'Client 表 見出し': '.record-table thead th', 'Client ラベル': '.record-label',
    'Contact 名前': '.cf-name', 'Contact メール': '.cf-mail', 'Index': '.cf-list a', 'ラベル(FV)': '.hero-role',
    'View↗ ボタン': '.wf-cursor', 'Say hello': '.contact-word', 'FV 見出し': '.hero-title',
}
MEASURE = """(sel) => { const o = {}; for (const [k, s] of Object.entries(sel)) { const e = document.querySelector(s); if (!e) continue;
  const c = getComputedStyle(e); o[k] = { fs: c.fontSize, lh: c.lineHeight, ls: c.letterSpacing }; }
  const t = document.querySelector('.intro-text'); o._aboutWidth = Math.round(t.getBoundingClientRect().width);
  o._aboutCharsPerLine = Math.round(t.getBoundingClientRect().width / (parseFloat(getComputedStyle(t).fontSize) * 1.03)); return o; }"""


def shot_at(page, sel, path, vh, off=0.0):
    y = page.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top + scrollY")
    page.evaluate(f'window.__lenis.scrollTo({max(0, y - vh * off)}, {{ immediate: true }})')
    page.wait_for_timeout(900)
    page.screenshot(path=path)


with sync_playwright() as p:
    res = {}
    for name, (vw, vh, mobile) in SIZES.items():
        b = p.chromium.launch(headless=True, args=ARGS)
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1 if vw > 1500 else 2, is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(BASE + '?paper=a', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
        page.wait_for_timeout(2500)
        res[name] = page.evaluate(MEASURE, SEL)
        pre = f'{OUT}/{TAG}_{name}'
        shot_at(page, '.intro', f'{pre}_1_about.png', vh, -0.0 if mobile else -0.15)
        # Works：ピンの 1 作品目
        y = page.evaluate("document.querySelector('.works').getBoundingClientRect().top + scrollY")
        page.evaluate(f'window.__lenis.scrollTo({y + 10}, {{ immediate: true }})'); page.wait_for_timeout(1200)
        page.screenshot(path=f'{pre}_2_works.png')
        shot_at(page, '.record', f'{pre}_3_client.png', vh, -0.1)
        page.evaluate('window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })'); page.wait_for_timeout(1200)
        page.screenshot(path=f'{pre}_4_contact.png')
        res[name]['_errors'] = errs
        ctx.close(); b.close()
        print(name, json.dumps(res[name], ensure_ascii=False))
    json.dump(res, open(f'{OUT}/fonts_{TAG}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
