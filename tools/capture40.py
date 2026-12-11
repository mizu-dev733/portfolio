# 試作 40（スマホで Say hello を左寄せ）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto40/
# python -X utf8 tools/capture40.py
#  幅 390・430・768 × 紙A・紙B で お問い合わせ の画面を撮り、文字・滴・シミ・避ける四角の位置を数字で残す
import os, json
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto40')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'sp390': (390, 844, True), 'sp430': (430, 932, True), 'tb768': (768, 1024, True)}
MEASURE = '''() => {
  const w = document.getElementById('contact-word');
  const rg = document.createRange(); rg.selectNodeContents(w);
  const lines = [...rg.getClientRects()].map(r => [Math.round(r.left), Math.round(r.right)]);
  const tb = rg.getBoundingClientRect();
  const pad = parseFloat(getComputedStyle(document.querySelector('.contact-foot')).paddingLeft);
  const ct = document.getElementById('contact-top').getBoundingClientRect();
  const bead = window.__bead;
  const B = window.__beadsObj && window.__beadsObj();
  return { align: getComputedStyle(w).textAlign, pad: Math.round(pad), lines,
    textCenter: [Math.round(tb.left + tb.width / 2), Math.round(tb.top + tb.height / 2)],
    beadTarget: bead ? [Math.round(ct.left + bead.tx), Math.round(ct.top + bead.ty)] : null,
    beadNow: bead ? [Math.round(ct.left + bead.x), Math.round(ct.top + bead.y), Math.round(bead.r)] : null,
    keep: B ? B.keep.map(k => [k.left, k.top, k.right, k.bottom].map(Math.round)) : null };
}'''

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
            y = page.evaluate("document.querySelector('#contact').offsetTop + document.querySelector('#contact').offsetHeight - innerHeight")
            page.evaluate(f'window.__lenis ? window.__lenis.scrollTo({y}, {{immediate:true}}) : scrollTo(0,{y})')
            page.wait_for_timeout(4500)
            page.screenshot(path=f'{OUT}/{name}_{paper}.png')
            m = page.evaluate(MEASURE); m['errors'] = errs
            log[f'{name}_{paper}'] = m
            ctx.close(); b.close()
json.dump(log, open(f'{OUT}/measure.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False, indent=1))
