# 試作 29（紙B：紙の切り替え・リンクの所に滴が入らない）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto29/
# python -X utf8 tools/capture29.py [base_url] [quick]
import sys, os, json, shutil, math
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
QUICK = len(sys.argv) > 2
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto29')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'pc1920': (1920, 1080, False), 'sp390': (390, 844, True)}
GUARD = '.paper-switch, .work-link, .cf-name a, .cf-mail, .cf-list a'

# 見えている守る要素ごと：いちばん近い滴の縁までの距離（負なら重なっている）と、中心で押せるか
CHECK = """(sel) => {
  const bs = window.__beadsObj();
  const L = bs ? bs.list.filter(b => !b.die && !b.pin && b.r * b.s > 1) : [];
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.bottom < 0 || r.top > innerHeight) continue;
    let gap = 1e9;
    for (const b of L) {
      const y = b.y - scrollY;
      const cx = Math.min(Math.max(b.x, r.left), r.right), cy = Math.min(Math.max(y, r.top), r.bottom);
      gap = Math.min(gap, Math.hypot(b.x - cx, y - cy) - b.r * b.s * 1.15);
    }
    const pts = el.classList.contains('paper-switch') ? [...el.querySelectorAll('button')] : [el];
    const hit = pts.every(p => { const q = p.getBoundingClientRect(); const t = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return t && (t === p || p.contains(t)); });
    out.push({ el: (el.className || el.textContent).toString().trim().slice(0, 24), gap: Math.round(gap), clickable: hit });
  }
  return { guards: out, maxD: Math.max(0, ...L.map(b => Math.round(b.r * 2))), n: L.length, maxRcap: bs ? Math.round(bs.maxR * 2) : 0 };
}"""


def watch(page, ms):
    vals, t = [], 0
    while t < ms:
        page.wait_for_timeout(100); t += 100
        vals.append(page.evaluate('window.__fps()'))
    return vals


def zoom(page, sel, path, pad=60):
    bb = page.locator(sel).first.bounding_box()
    vw = page.viewport_size
    x = max(0, bb['x'] - pad); y = max(0, bb['y'] - pad)
    page.screenshot(path=path, clip={'x': x, 'y': y, 'width': min(vw['width'] - x, bb['width'] + pad * 2), 'height': min(vw['height'] - y, bb['height'] + pad * 2)})


def stroke_around(page, sel, n, rad):
    # 守る場所のまわりと上をぐるぐるなでる（滴が生まれ、押されて転がる）
    bb = page.locator(sel).first.bounding_box()
    cx, cy = bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2
    for k in range(n):
        a = k * 0.7
        rr = rad * (0.3 + 0.7 * ((k % 9) / 8))
        page.mouse.move(cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.7, steps=4)
        page.wait_for_timeout(30)


def throw_at(page, sel, k=6):
    # 転がってくる滴：守る場所へ向けて、まわりから勢いをつけて置く（くっついて大きくなるように近くに何個も）
    page.evaluate("""([sel, k]) => {
      const bs = window.__beadsObj(); const r = document.querySelector(sel).getBoundingClientRect();
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      for (let i = 0; i < k; i++) {
        const a = Math.PI * 2 * i / k, d = 160 + Math.random() * 60;
        const x = Math.min(innerWidth - 30, Math.max(30, cx + Math.cos(a) * d)), y = Math.min(innerHeight - 30, Math.max(30, cy + Math.sin(a) * d));
        bs.add(x, y + scrollY, 26 + Math.random() * 22, { vx: (cx - x) * 6, vy: (cy - y) * 6 });
      }
    }""", [sel, k])


def run(p, name, vw, vh, mobile):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v')
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=1 if vw > 1500 else 2, is_mobile=mobile, has_touch=mobile)
    if not QUICK:
        kw.update(record_video_dir=vdir, record_video_size={'width': vw if mobile else 1280, 'height': vh if mobile else int(vh * 1280 / vw)})
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?paper=b&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(3000)
    log = {}
    pre = f'{OUT}/{name}'
    page.screenshot(path=f'{pre}_1_fv.png')
    log['1_fv'] = page.evaluate(CHECK, GUARD)
    # FV：切り替えのまわりをなでる＋滴を投げつける（約 12 秒）
    fv_fps = []
    for r in range(4):
        throw_at(page, '.ps-hero', 7)
        stroke_around(page, '.ps-hero', 40, 220 if not mobile else 150)
        fv_fps += watch(page, 1200)
    page.wait_for_timeout(800)
    page.screenshot(path=f'{pre}_2_fv_after_stroke.png')
    zoom(page, '.ps-hero', f'{pre}_2_fv_switch_zoom.png')
    log['2_fv_after'] = page.evaluate(CHECK, GUARD)
    log['2_fv_fps'] = [min(fv_fps), round(sum(fv_fps) / len(fv_fps))]
    # スクロールを続ける（下へ→上へ、なでながら。約 18 秒）
    sc_fps = []
    H = page.evaluate('document.body.scrollHeight')
    for k in range(36):
        y = (k / 35) * (H - vh) if k < 24 else (1 - (k - 24) / 11) * (H - vh) * 0.4
        page.evaluate(f'window.__lenis.scrollTo({y}, {{ duration: 0.45 }})')
        page.mouse.move(vw * (0.2 + 0.6 * ((k * 37) % 11) / 10), vh * (0.25 + 0.5 * ((k * 53) % 7) / 6), steps=5)
        sc_fps += watch(page, 500)
        if k == 12:
            # Works の View ↗ のまわりも
            if page.locator('.work-link').first.is_visible():
                throw_at(page, '.work-link', 6); stroke_around(page, '.work-link', 25, 160)
                page.wait_for_timeout(700)
                page.screenshot(path=f'{pre}_3_works_view.png')
                log['3_works'] = page.evaluate(CHECK, GUARD)
    log['4_scroll_fps'] = [min(sc_fps), round(sum(sc_fps) / len(sc_fps))]
    # 上へ戻って FV
    page.evaluate('window.__lenis.scrollTo(0, { immediate: true })')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{pre}_4_fv_back.png')
    zoom(page, '.ps-hero', f'{pre}_4_fv_back_zoom.png')
    log['4_fv_back'] = page.evaluate(CHECK, GUARD)
    # フッター：切り替え・名前・メール・Index（滴は Say hello が見えている間は生まれないので、投げつけて確かめる）
    page.evaluate('window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })')
    page.wait_for_timeout(1500)
    for s in ('.ps-foot', '.cf-mail', '.cf-list'):
        throw_at(page, s, 6)
        stroke_around(page, s, 20, 140)
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{pre}_5_footer.png')
    log['5_footer'] = page.evaluate(CHECK, GUARD)
    # 押せるか：フッターの Cold press を押す → 紙A へ
    el = page.locator('.ps-foot [data-paper="a"]')
    if mobile: el.tap()
    else: el.click()
    page.wait_for_timeout(2600)
    log['6_click_switch_to_a'] = page.evaluate("!document.documentElement.classList.contains('paper-b')")
    log['errors'] = errs
    vpath = None if QUICK else page.video.path()
    ctx.close(); b.close()
    if vpath: shutil.move(vpath, f'{OUT}/{name}_30s.webm')
    return log


with sync_playwright() as p:
    res = {}
    for name, (vw, vh, mobile) in SIZES.items():
        res[name] = run(p, name, vw, vh, mobile)
        print(name, json.dumps(res[name], ensure_ascii=False))
    json.dump(res, open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
