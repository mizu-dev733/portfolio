# 試作 26（紙の切り替えに藍のにじみの幕／ナビは文字がにじんで消え・流れて・にじみから現れる）の確認
# 専用の一時プロファイルのヘッドレス Chromium → shots/proto26/
# python -X utf8 tools/capture26.py [base_url]
import sys, os, json, glob, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto26')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SIZES = {'pc1440': (1440, 900, False), 'sp390': (390, 844, True)}


def watch(page, ms, pre=None, marks=()):
    # ms の間、100ms ごとに fps を読む（marks の時刻でスクショ）
    vals, t = [], 0
    while t < ms:
        page.wait_for_timeout(100); t += 100
        vals.append(page.evaluate('window.__fps()'))
        if pre and t in marks:
            page.screenshot(path=f'{pre}_{t:04d}ms.png')
    return vals


def press(page, sel, mobile):
    el = page.locator(sel).first
    if mobile: el.tap()
    else: el.click()


def run(p, name, vw, vh, mobile, kind):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v')
    kw = dict(viewport={'width': vw, 'height': vh}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
              record_video_dir=vdir, record_video_size={'width': vw if mobile else 1280, 'height': vh if mobile else int(vh * 1280 / vw)})
    ctx = b.new_context(**kw)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type in ('warning', 'error') and errs.append(m.text))
    page.goto(BASE + '?paper=a&debug', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2500)
    log = {}
    pre = f'{OUT}/{name}_{kind}'
    if kind == 'paper':
        # FV の切替：A → B
        press(page, '.ps-hero [data-paper="b"]', mobile)
        log['a_to_b_fps'] = watch(page, 1600, pre + '_ab', (300, 600, 900, 1300))
        page.wait_for_timeout(1500)
        log['paper_after_ab'] = page.evaluate("document.documentElement.classList.contains('paper-b')")
        # B → A
        press(page, '.ps-hero [data-paper="a"]', mobile)
        log['b_to_a_fps'] = watch(page, 1600, pre + '_ba', (300, 600, 900, 1300))
        page.wait_for_timeout(1500)
        log['paper_after_ba'] = page.evaluate("document.documentElement.classList.contains('paper-b')")
        # フッターの切替でも：A → B → A
        page.evaluate("window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })")
        page.wait_for_timeout(1500)
        press(page, '.ps-foot [data-paper="b"]', mobile)
        log['foot_a_to_b_fps'] = watch(page, 1600, pre + '_foot_ab', (600,))
        page.wait_for_timeout(1800)
        press(page, '.ps-foot [data-paper="a"]', mobile)
        log['foot_b_to_a_fps'] = watch(page, 1600)
        page.wait_for_timeout(1200)
    else:
        for paper in ('a', 'b'):
            if paper == 'b':
                press(page, '.ps-foot [data-paper="b"]', mobile)
                page.wait_for_timeout(2200)
            else:
                page.evaluate("window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })")
                page.wait_for_timeout(1500)
            for link in ('Works', 'Client work', 'Top'):
                if link != 'Works':
                    page.evaluate("window.__lenis.scrollTo(document.body.scrollHeight, { immediate: true })")
                    page.wait_for_timeout(1200)
                t0 = page.evaluate('performance.now()')
                page.locator('.cf-list a', has_text=link).first.click()
                k = f'{paper}_{link}'
                log[k + '_fps'] = watch(page, 1300, f'{pre}_{paper}_{link.replace(" ", "")}', (200, 500, 800, 1100))
                page.wait_for_function('true')
                log[k + '_y'] = page.evaluate('scrollY')
                page.wait_for_timeout(1200)
    log['errors'] = errs
    vpath = page.video.path()
    ctx.close(); b.close()
    dst = f'{OUT}/{name}_{kind}.webm'
    shutil.move(vpath, dst)
    return log


with sync_playwright() as p:
    res = {}
    for name, (vw, vh, mobile) in SIZES.items():
        for kind in ('paper', 'nav'):
            res[f'{name}_{kind}'] = run(p, name, vw, vh, mobile, kind)
            print(name, kind, json.dumps(res[f'{name}_{kind}'], ensure_ascii=False))
    json.dump(res, open(f'{OUT}/log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
