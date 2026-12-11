# 試作57（About の文をみずさんの文案に差し替え）の確認 → shots/proto57/
# 専用の一時プロファイルのヘッドレス Chromium（みずさんの Chrome は使わない）。capture55.py の道具を使う。
# python -X utf8 tools/capture57.py [sizes=pc1440,sp390]
#  各章のモーダル（Career・Skills・Strengths・Growth）と、冒頭（ふだんの自分を含む）
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import types
c5 = types.ModuleType('c5')
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.index('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright

SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
URL = 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shots', 'proto57')
os.makedirs(OUT, exist_ok=True)
log = {}


def run(p, name):
    mobile = c5.SIZES[name][2]
    b, ctx, page, errs = c5.ctx_for(p, name)
    page.goto(URL + '?paper=a', wait_until='commit'); c5.top_ready(page); c5.to_more(page)
    c5.click(page, '.intro-more', mobile); c5.about_ready(page)
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/hero_{name}.png')
    st = []
    c5.click(page, '.ab-toc a[href="#career"]', mobile); page.wait_for_timeout(900)
    for i, sec in enumerate(['career', 'skills', 'strengths', 'growth']):
        if i: c5.click(page, '.ab-dlg-next', mobile); page.wait_for_timeout(900)
        page.screenshot(path=f'{OUT}/modal_{name}_{sec}.png')
        st.append(page.evaluate("({cur: __modal.cur, n: document.querySelector('.ab-dlg-n').textContent, sh: document.querySelector('.ab-dlg-body').scrollHeight, ch: document.querySelector('.ab-dlg-body').clientHeight})"))
    page.keyboard.press('Escape'); page.wait_for_timeout(900)
    page.evaluate("document.querySelector('.ab-intro').scrollIntoView({block: 'center'})"); page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/intro_{name}.png')
    log[name] = {'steps': st, 'errors': errs[:8]}
    ctx.close(); b.close()


with sync_playwright() as p:
    for name in SEL:
        run(p, name); print('done', name, flush=True)
json.dump(log, open(os.path.join(OUT, 'log.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(log, ensure_ascii=False))
