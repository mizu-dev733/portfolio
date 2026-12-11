# 試作 25（About の文の差し替え）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto25/
# python -X utf8 tools/capture25.py [base_url]
#  紙A・紙B、PC 1440・1920・スマホ 390 で About を撮り、行ごとの文字を書き出す。
import sys, os, json
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto25')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}

LINES = r'''(() => {
  const el = document.querySelector('.intro-text'); const out = []; let cur = '', top = null;
  const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const rg = document.createRange();
  while (w.nextNode()) { const n = w.currentNode;
    for (let i = 0; i < n.length; i++) { const c = n.data[i]; if (c === '\n') continue;
      rg.setStart(n, i); rg.setEnd(n, i + 1); const r = rg.getClientRects()[0]; if (!r) continue;
      if (top !== null && Math.abs(r.top - top) > 4) { out.push(cur.trim()); cur = ''; }
      top = r.top; cur += c; } }
  out.push(cur.trim());
  const b = el.getBoundingClientRect();
  return { lines: out.filter(Boolean), width: Math.round(b.width), font: getComputedStyle(el).fontSize };
})()'''

log = {}
with sync_playwright() as p:
    for name, (vw, vh, mobile) in SIZES.items():
        for paper in 'ab':
            b = p.chromium.launch(headless=True, args=ARGS)
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.goto(BASE + f'?paper={paper}', wait_until='commit')
            page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
            page.wait_for_timeout(2600)
            y = page.evaluate("(() => { const r = document.querySelector('.intro').getBoundingClientRect(); return r.top + scrollY + r.height / 2 - innerHeight / 2; })()")
            page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{ immediate: true }}) : scrollTo(0, {y})')
            page.wait_for_timeout(2500)
            page.screenshot(path=f'{OUT}/{name}_{paper}_about.png')
            info = page.evaluate(LINES); info['errors'] = errs
            log[f'{name}_{paper}'] = info
            b.close()
json.dump(log, open(f'{OUT}/lines.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
