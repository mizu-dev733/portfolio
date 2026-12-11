# 試作64（About の章の組み替え・モーダルの作り直し・プロフィールの表）の確認 → shots/proto64/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture64.py [sizes=pc1440,sp390] [tag=]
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
OUT = os.path.join(here, '..', 'shots', os.environ.get('OUTD', 'proto64'))
os.makedirs(OUT, exist_ok=True)
URL = 'http://127.0.0.1:5210/about/' + os.environ.get('Q', '')


def sheet(fs, out, cols, w):
    tmp = OUT + '/_t'; os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(tmp + '/*'): os.remove(f)
    for i, f in enumerate(fs): shutil.copy(f, f'{tmp}/t{i:02d}.jpg')
    rows = (len(fs) + cols - 1) // cols
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/t%02d.jpg', '-vf', f'scale={w}:-2,tile={cols}x{rows}:padding=4:color=0x222222', '-frames:v', '1', out], check=False)
    shutil.rmtree(tmp, ignore_errors=True)


def run(p, name):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL, wait_until='commit')
    page.wait_for_function('window.__modal && window.__room', timeout=60000)
    page.wait_for_timeout(6000)
    page.screenshot(path=f'{OUT}/{name}_0room{TAG}.jpg', type='jpeg', quality=85)
    for sec in ('career', 'skills', 'values'):
        page.evaluate(f"window.__modal.open('{sec}')")
        page.wait_for_timeout(1400)
        page.screenshot(path=f'{OUT}/{name}_{sec}{TAG}.jpg', type='jpeg', quality=85)
        if mobile:
            page.evaluate("document.querySelector('.ab-dlg-in').scrollTop = 1e5")
            page.wait_for_timeout(400)
            page.screenshot(path=f'{OUT}/{name}_{sec}_end{TAG}.jpg', type='jpeg', quality=85)
        page.evaluate("window.__modal.close({ instant: true })")
        page.wait_for_timeout(600)
    # 試作67：開いている間の fps（開く動きの 0.6 秒＋開いたまま 2 秒）
    fps = page.evaluate('''() => new Promise((res) => { const T = []; window.__modal.open('career');
      const f = (t) => { T.push(t); if (t - T[0] < 2600) requestAnimationFrame(f); else { const d = T.slice(1).map((v, i) => v - T[i]);
        window.__modal.close({ instant: true }); res({ fps: Math.round(d.length * 10000 / (T[T.length - 1] - T[0])) / 10, worst: Math.round(Math.max(...d)), over20: d.filter((v) => v > 20).length }); } };
      requestAnimationFrame(f); })''')
    print(name, 'modal fps', fps, flush=True)
    open(f'{OUT}/fps_{name}{TAG}.txt', 'w').write(str(fps))
    page.wait_for_timeout(600)
    # 開く・閉じるの連番（0.06 秒ごと）
    fs = []
    d = f'{OUT}/_oc_{name}'; os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + '/*'): os.remove(f)
    page.evaluate("window.__modal.open('values')")
    for i in range(10):
        f = f'{d}/f{i:02d}.jpg'; page.screenshot(path=f, type='jpeg', quality=70); fs.append(f); page.wait_for_timeout(40)
    page.wait_for_timeout(800)
    page.evaluate("window.__modal.close()")
    for i in range(10, 16):
        f = f'{d}/f{i:02d}.jpg'; page.screenshot(path=f, type='jpeg', quality=70); fs.append(f); page.wait_for_timeout(40)
    sheet(fs, f'{OUT}/{name}_open_close{TAG}.jpg', 8 if not mobile else 8, 360 if not mobile else 160)
    # プロフィールの表（冒頭の下）
    page.wait_for_timeout(800)
    page.evaluate("(() => { const el = document.querySelector('.ab-prof'); const y = el.getBoundingClientRect().top + scrollY - innerHeight * 0.45; (window.__lenis ? window.__lenis.scrollTo(y, { immediate: true }) : scrollTo(0, y)); })()")
    page.wait_for_timeout(2500)
    page.screenshot(path=f'{OUT}/{name}_profile{TAG}.jpg', type='jpeg', quality=85)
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
