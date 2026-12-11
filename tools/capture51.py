# 試作51（部屋に意味を持たせる：机の上のページ／物が About／時間で変わる部屋）の確認 → shots/proto51/
# 専用の一時プロファイルのヘッドレス Chromium。python -X utf8 tools/capture51.py [parts=times,desk,objs,trip,compare]
#  times  ：4 つの時間帯（?time=）の About 1 画面目と読む所（PC 1440・スマホ 390）
#  desk   ：トップ（紙A・紙B）から入った直後の、机の紙を見ている絵と、その拡大（PC 1440・スマホ 390）
#  objs   ：物に触れて章が開く動画（PC はホバーして押す、スマホはタップ）と開いた所のスクショ
#  trip   ：場面転換の動画（tools/capture45.py の trip と同じ道。PC 1440・スマホ 390 × 紙A・紙B）、fps
#  compare：試作50 との比較（About 1 画面目、PC 1440）
import sys, os, json
from playwright.sync_api import sync_playwright
from PIL import Image

PARTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['times', 'desk', 'objs', 'trip', 'compare']
BASE = 'http://127.0.0.1:5210/'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'shots', 'proto51')
os.makedirs(OUT, exist_ok=True)
ns = {'__file__': __file__}
src45 = open(os.path.join(HERE, 'capture45.py'), encoding='utf-8').read().split('with sync_playwright() as p:')[0]
exec(src45.replace("'proto45'", "'proto51'"), ns)
SIZES, log, ctx_for, FPS_JS = ns['SIZES'], ns['log'], ns['ctx_for'], ns['FPS_JS']
TIMES = ['morning', 'day', 'evening', 'night']


def times(p, name):
    vw, vh, mobile = SIZES[name]
    for t in TIMES:
        b, ctx, page, errs = ctx_for(p, vw, vh, mobile, dsf=1)
        page.goto(BASE + f'about/?debug&time={t}', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
        page.wait_for_function('window.__room && window.__room.hiLog', timeout=30000)
        page.wait_for_timeout(2500)
        page.screenshot(path=f'{OUT}/time_{t}_{name}_fv.png')
        page.evaluate('window.__lenis ? window.__lenis.scrollTo(innerHeight * 1.05, { immediate: true }) : scrollTo(0, innerHeight * 1.05)')
        page.wait_for_timeout(1800)
        page.screenshot(path=f'{OUT}/time_{t}_{name}_read.png')
        log[f'time_{t}_{name}'] = {'hi': page.evaluate('window.__room.hiLog'), 'errors': errs[:5]}
        ctx.close(); b.close()


def go_top_and_dive(page, paper, mobile):
    page.goto(BASE + f'?paper={paper}&debug&time=day', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.reveal', timeout=60000)
    page.wait_for_timeout(2500)
    page.evaluate('''() => { const a = document.querySelector('.intro-more'); const y = a.getBoundingClientRect().top + scrollY - innerHeight * 0.6;
      window.__lenis.scrollTo(y, { duration: 1.2 }); }''')
    page.wait_for_timeout(2000)
    bb = page.locator('.intro-more').bounding_box()
    if mobile:
        page.tap('.intro-more')
    else:
        page.mouse.move(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2, steps=6)
        page.wait_for_timeout(1200)   # 先に部屋（4K）を用意
        page.mouse.click(bb['x'] + bb['width'] * 0.4, bb['y'] + bb['height'] / 2)


def desk(p, name):
    vw, vh, mobile = SIZES[name]
    for paper in ('a', 'b'):
        b, ctx, page, errs = ctx_for(p, vw, vh, mobile, dsf=2)
        go_top_and_dive(page, paper, mobile)
        page.wait_for_url('**/about/**', timeout=20000)
        page.wait_for_function('window.__load && window.__load.room', timeout=20000)
        page.wait_for_timeout(150)
        path = f'{OUT}/desk_{paper}_{name}.png'
        page.screenshot(path=path)
        im = Image.open(path)
        W, H = im.size
        im.crop((int(W * 0.2), int(H * 0.25), int(W * 0.8), int(H * 0.75))).resize((int(W * 0.6), int(H * 0.5)), Image.LANCZOS).save(f'{OUT}/desk_{paper}_{name}_zoom.png')
        page.wait_for_timeout(3500)
        page.screenshot(path=f'{OUT}/desk_{paper}_{name}_after.png')
        log[f'desk_{paper}_{name}'] = {'tile': page.evaluate('window.__load.deskTile'), 'errors': errs[:5]}
        ctx.close(); b.close()


def objs(p, name):
    vw, vh, mobile = SIZES[name]
    vdir = f'{OUT}/_v'
    b, ctx, page, errs = ctx_for(p, vw, vh, mobile, video=vdir, dsf=1)
    page.goto(BASE + 'about/?debug&time=day', wait_until='commit')
    page.wait_for_function('window.__load && window.__load.ready', timeout=60000)
    page.wait_for_timeout(3500)
    shots = {}
    for sec in ['career', 'skills', 'strengths', 'growth']:
        sel = f'.ab-obj[data-sec="{sec}"]'
        bb = page.locator(sel).bounding_box()
        if mobile:
            page.tap(sel)
        else:
            page.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2, steps=12)
            page.wait_for_timeout(900)
            page.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2)
        page.wait_for_timeout(1400)
        page.screenshot(path=f'{OUT}/objs_{name}_{sec}.png')
        shots[sec] = page.evaluate(f'''() => ({{ open: document.querySelector('{sel}').getAttribute('aria-expanded'), h: document.getElementById('ab-pop-h').textContent, focus: document.activeElement.id }})''')
        page.keyboard.press('Escape')
        page.wait_for_timeout(700)
    # キーボードだけで：Tab で物へ、Enter で開く
    page.keyboard.press('Tab'); page.keyboard.press('Tab')
    page.wait_for_timeout(400)
    page.keyboard.press('Enter')
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/objs_{name}_keyboard.png')
    kb = page.evaluate("() => ({ open: document.querySelector('.ab-obj[aria-expanded=\"true\"]')?.dataset.sec, focus: document.activeElement.id })")
    f = page.evaluate(FPS_JS, 1500)
    log[f'objs_{name}'] = {'opened': shots, 'keyboard': kb, 'fps': f, 'errors': errs[:5]}
    vpath = page.video.path()
    ctx.close(); b.close()
    dst = f'{OUT}/objs_{name}.webm'
    if os.path.exists(dst): os.remove(dst)
    os.replace(vpath, dst)


def compare():
    a = Image.open(os.path.join(OUT, '..', 'proto50', 'about_pc1440_fv.png')).convert('RGB')
    bpath = f'{OUT}/time_day_pc1440_fv.png'
    if not os.path.exists(bpath): return
    b = Image.open(bpath).convert('RGB').resize(a.size)
    out = Image.new('RGB', (a.width * 2 + 16, a.height), 'white')
    out.paste(a, (0, 0)); out.paste(b, (a.width + 16, 0))
    out.save(f'{OUT}/compare_proto50_vs_51_day_pc1440.jpg', quality=88)


with sync_playwright() as p:
    for name in ['pc1440', 'sp390']:
        vw, vh, mobile = SIZES[name]
        if 'times' in PARTS: times(p, name)
        if 'desk' in PARTS: desk(p, name)
        if 'objs' in PARTS: objs(p, name)
        if 'trip' in PARTS:
            for paper in ('a', 'b'):
                ns['trip'](p, name, vw, vh, mobile, paper)
        print(name, json.dumps({k: v for k, v in log.items() if name in k}, ensure_ascii=False))
if 'compare' in PARTS: compare()
prev = {}
lp = f'{OUT}/log.json'
if os.path.exists(lp): prev = json.load(open(lp, encoding='utf-8'))
prev.update(log)
json.dump(prev, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
