# 試作72（机の右のレザーの名刺ケースと名刺から自己紹介のモーダル）の確認 → shots/proto72/。中身は capture70.py と同じ
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う（capture64.py と同じ読み込み方）。
# python -X utf8 tools/capture70.py [sizes=pc1440,sp390] [tag=]
import sys, os, types, glob, shutil, subprocess
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
TAG = sys.argv[2] if len(sys.argv) > 2 else ''
OUT = os.path.join(here, '..', 'shots', os.environ.get('OUTD', 'proto72'))
os.makedirs(OUT, exist_ok=True)
URL = 'http://127.0.0.1:5210/about/' + os.environ.get('Q', '')

FPS_JS = '''(sec) => new Promise((res) => { const T = []; window.__modal.open(sec);
  const f = (t) => { T.push(t); if (t - T[0] < 2600) requestAnimationFrame(f); else { const d = T.slice(1).map((v, i) => v - T[i]);
    window.__modal.close({ instant: true }); res({ fps: Math.round(d.length * 10000 / (T[T.length - 1] - T[0])) / 10, worst: Math.round(Math.max(...d)), over20: d.filter((v) => v > 20).length }); } };
  requestAnimationFrame(f); })'''


def zoom(src, out, cx, cy, w, h, scale):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f'crop={w}:{h}:{max(0, int(cx - w / 2))}:{max(0, int(cy - h / 2))},scale=iw*{scale}:-2:flags=lanczos', '-q:v', '3', out], check=False)


def run(p, name):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room && window.__objs', timeout=60000)
    # 入ってすぐの案内（名刺から順に光る）
    page.wait_for_timeout(2300)
    page.screenshot(path=f'{OUT}/{name}_0hint{TAG}.jpg', type='jpeg', quality=85)
    page.wait_for_timeout(4500)
    page.screenshot(path=f'{OUT}/{name}_0room{TAG}.png')
    shutil.copy(f'{OUT}/{name}_0room{TAG}.png', f'{OUT}/_tmp.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/_tmp.png', '-q:v', '2', f'{OUT}/{name}_0room{TAG}.jpg'], check=False)
    os.remove(f'{OUT}/{name}_0room{TAG}.png')
    # 名刺の拡大（目印の位置から）
    r = page.evaluate("(() => { const b = document.querySelector('.ab-obj[data-sec=intro]').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, devicePixelRatio]; })()")
    dpr = r[2]
    zoom(f'{OUT}/_tmp.png', f'{OUT}/{name}_card_zoom{TAG}.jpg', r[0] * dpr, (r[1] - 10) * dpr, int(360 * dpr), int(220 * dpr), 3 / dpr)
    os.remove(f'{OUT}/_tmp.png')
    print(name, 'card at', [round(v) for v in r[:2]], flush=True)
    # 名刺の上にポインタ（PC：光る・Open のカーソル）
    if not mobile:
        page.mouse.move(r[0], r[1]); page.wait_for_timeout(700)
        page.screenshot(path=f'{OUT}/{name}_card_hover{TAG}.jpg', type='jpeg', quality=85, clip={'x': max(0, r[0] - 300), 'y': max(0, r[1] - 220), 'width': 600, 'height': 380})
        page.mouse.move(r[0], r[1] + 60); page.wait_for_timeout(400)
    # 名刺を押して自己紹介（本当に押す）
    page.locator('.ab-obj[data-sec=intro]').click(force=True)   # ポインタで部屋が少し回るので、押す時の位置で
    page.wait_for_timeout(1400)
    page.screenshot(path=f'{OUT}/{name}_intro{TAG}.jpg', type='jpeg', quality=85)
    if mobile:
        page.evaluate("document.querySelector('.ab-dlg-body').scrollTop = 1e5")
        page.wait_for_timeout(400)
        page.screenshot(path=f'{OUT}/{name}_intro_end{TAG}.jpg', type='jpeg', quality=85)
    # 次の章へ（00 → 01）
    page.evaluate("document.querySelector('.ab-dlg-next').click()")
    page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/{name}_career_from_intro{TAG}.jpg', type='jpeg', quality=85)
    page.evaluate("window.__modal.close({ instant: true })")
    page.wait_for_timeout(600)
    fps = page.evaluate(FPS_JS, 'intro')
    print(name, 'modal fps', fps, flush=True)
    open(f'{OUT}/fps_{name}{TAG}.txt', 'w').write(str(fps))
    page.wait_for_timeout(600)
    # スクロール：半分・いちばん下
    for tag2, frac in (('scroll_mid', 0.5), ('scroll_end', 1.0)):
        page.evaluate(f"(() => {{ const y = (document.documentElement.scrollHeight - innerHeight) * {frac}; (window.__lenis ? window.__lenis.scrollTo(y, {{ immediate: true }}) : scrollTo(0, y)); }})()")
        page.wait_for_timeout(2500)
        page.screenshot(path=f'{OUT}/{name}_{tag2}{TAG}.jpg', type='jpeg', quality=85)
    print(name, 'scrollH', page.evaluate('document.documentElement.scrollHeight'), 'vh', page.evaluate('innerHeight'), flush=True)
    print(name, 'errors', errs[:6], flush=True)
    ctx.close(); b.close()
    # JS なし
    b2 = p.chromium.launch(headless=True, args=c5.ARGS)
    vw, vh, mob = c5.SIZES[name]
    ctx2 = b2.new_context(viewport={'width': vw, 'height': vh}, is_mobile=mob, java_script_enabled=False)
    pg = ctx2.new_page(); pg.goto(URL); pg.wait_for_timeout(1500)
    pg.screenshot(path=f'{OUT}/{name}_nojs{TAG}.jpg', type='jpeg', quality=70, full_page=True)
    ctx2.close(); b2.close()


with sync_playwright() as p:
    for name in SEL:
        try: run(p, name)
        except Exception as e: print('fail', name, e, flush=True)
