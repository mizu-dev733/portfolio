# 試作57：部屋の物が押せると分かる目印（滴と波紋・ラベル・ホバー・入ってすぐの案内）の確認 → shots/proto57/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture56.py の道具（perf も同じ数え方）を使う。
# python -X utf8 tools/capture57b.py [parts=shot,video,perf] [sizes=pc1440,sp390] [tag=after]
import sys, os, json, types
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['shot', 'video', 'perf']
SEL = sys.argv[2].split(',') if len(sys.argv) > 2 else ['pc1440', 'sp390']
TAG = sys.argv[3] if len(sys.argv) > 3 else 'after'
OUT = os.path.join(here, '..', 'shots', 'proto57')
# capture56.py の道具（読み込むと撮り始めるので、道具の所だけ。出力先は proto57）
c6 = types.ModuleType('c6')
_src = open(os.path.join(here, 'capture56.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')]
_src = _src.replace("'shots', 'proto56'", "'shots', 'proto57'").replace("f'log_{TAG}.json'", "f'log_objs_{TAG}.json'")
c6.__dict__['__file__'] = os.path.join(here, 'capture56.py')
_argv = sys.argv; sys.argv = [sys.argv[0], 'perf', ','.join(SEL), 'a', TAG]
exec(compile(_src, 'capture56.py', 'exec'), c6.__dict__)
sys.argv = _argv
c5 = c6.c5
from playwright.sync_api import sync_playwright
log = c6.log


def enter(page, name):
    page.goto(c6.URL + '?paper=a', wait_until='commit'); c5.top_ready(page); c5.to_more(page)
    c5.click(page, '.intro-more', c5.SIZES[name][2]); c5.about_ready(page)


def shot(p, name):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    enter(page, name)
    page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/objs_{name}_hint.png')      # 案内の途中
    page.wait_for_timeout(2600)
    page.screenshot(path=f'{OUT}/objs_{name}.png')           # 目印とラベル（波紋の途中）
    st = page.evaluate("[...document.querySelectorAll('.ab-obj')].map((b) => ({sec: b.dataset.sec, edge: b.classList.contains('is-edge'), r: b.getBoundingClientRect().toJSON()}))")
    if not mobile:
        sec = next((x['sec'] for x in st if not x['edge']), None)
        if sec:
            r = page.locator(f'.ab-obj[data-sec="{sec}"]').bounding_box()
            for _ in range(3):
                page.mouse.move(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2, steps=8); page.wait_for_timeout(700)
                r = page.locator(f'.ab-obj[data-sec="{sec}"]').bounding_box()
            page.screenshot(path=f'{OUT}/objs_{name}_hover_{sec}.png')
    log[f'objs_{name}'] = {'objs': st, 'errors': errs[:8]}
    ctx.close(); b.close()


def video(p, name):
    mobile = c5.SIZES[name][2]
    vd = f'{OUT}/_v'
    b, ctx, page, errs = c5.ctx_for(p, name, video=vd)
    enter(page, name)
    page.wait_for_timeout(6000)   # 案内（2 秒）→ 波紋が何度か
    if not mobile:
        for sec in ('skills', 'growth', 'career'):
            el = page.locator(f'.ab-obj[data-sec="{sec}"]')
            if el.evaluate('(b) => b.classList.contains("is-edge")'): continue
            r = el.bounding_box()
            page.mouse.move(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2, steps=20); page.wait_for_timeout(1400)
        page.mouse.move(700, 120, steps=15); page.wait_for_timeout(800)
    c5.click(page, '.ab-obj[data-sec="skills"]', mobile); page.wait_for_timeout(1500)
    vp = page.video.path(); ctx.close(); b.close()
    dst = f'{OUT}/objs_{name}.webm'
    if os.path.exists(dst): os.remove(dst)
    os.replace(vp, dst)
    log[f'video_{name}'] = {'errors': errs[:8]}


with sync_playwright() as p:
    for name in SEL:
        if 'shot' in PARTS: shot(p, name); print('shot', name, flush=True)
        if 'video' in PARTS: video(p, name); print('video', name, flush=True)
        if 'perf' in PARTS:
            try: c6.perf(p, name, 'a')
            except Exception as e: log[f'perf_{name}_a'] = {'fail': str(e)[:400]}; print('fail', e)
        json.dump(log, open(c6.LOGP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
